import os
import json
import time

from flask import Blueprint, jsonify, session
from db import get_db_connection
from google import genai


# =========================================================
# AI ROUTES
# =========================================================

ai_routes = Blueprint("ai_routes", __name__)


# =========================================================
# LOGIN CHECK
# =========================================================

def require_login():

    if "user_id" not in session:
        return jsonify({
            "success": False,
            "message": "Login required"
        }), 401

    return None


# =========================================================
# GEMINI CLIENT
# =========================================================

def get_gemini_client():

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise Exception("GEMINI_API_KEY is not configured")

    return genai.Client(api_key=api_key)


# =========================================================
# AI ANALYZE
# =========================================================

@ai_routes.route("/analyze/<int:api_id>", methods=["GET"])
def analyze_api(api_id):

    login_error = require_login()

    if login_error:
        return login_error

    user_id = session["user_id"]

    conn = None
    cursor = None

    try:

        # =================================================
        # DATABASE
        # =================================================

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)


        # =================================================
        # GET API
        # =================================================

        cursor.execute(
            """
            SELECT
                api_id,
                api_name,
                url,
                method,
                expected_status,
                interval_seconds,
                is_active,
                created_at
            FROM apis
            WHERE api_id = %s
            AND user_id = %s
            """,
            (api_id, user_id)
        )

        api = cursor.fetchone()

        if not api:

            return jsonify({
                "success": False,
                "message": "API not found"
            }), 404


        # =================================================
        # RECENT CHECKS
        # =================================================

        cursor.execute(
            """
            SELECT
                status,
                status_code,
                response_time,
                error_message,
                checked_at
            FROM api_checks
            WHERE api_id = %s
            ORDER BY checked_at DESC
            LIMIT 20
            """,
            (api_id,)
        )

        checks = cursor.fetchall()


        # =================================================
        # STATISTICS
        # =================================================

        cursor.execute(
            """
            SELECT
                COUNT(*) AS total_checks,

                SUM(
                    CASE
                        WHEN status = 'UP'
                        THEN 1
                        ELSE 0
                    END
                ) AS successful_checks,

                SUM(
                    CASE
                        WHEN status = 'DOWN'
                        THEN 1
                        ELSE 0
                    END
                ) AS failed_checks,

                AVG(response_time) AS average_response_time,

                MIN(response_time) AS minimum_response_time,

                MAX(response_time) AS maximum_response_time

            FROM api_checks
            WHERE api_id = %s
            """,
            (api_id,)
        )

        statistics = cursor.fetchone()


        # =================================================
        # ALERTS
        # =================================================

        cursor.execute(
            """
            SELECT
                alert_type,
                message,
                severity,
                is_resolved,
                created_at,
                resolved_at
            FROM alerts
            WHERE api_id = %s
            ORDER BY created_at DESC
            LIMIT 10
            """,
            (api_id,)
        )

        alerts = cursor.fetchall()


        # =================================================
        # SERIALIZE DATABASE VALUES
        # =================================================

        def serialize_value(value):

            if hasattr(value, "isoformat"):
                return value.isoformat()

            return value


        for key in api:
            api[key] = serialize_value(api[key])


        for check in checks:

            for key in check:
                check[key] = serialize_value(check[key])


        for alert in alerts:

            for key in alert:
                alert[key] = serialize_value(alert[key])


        # =================================================
        # MONITORING DATA
        # =================================================

        monitoring_data = {
            "api": api,
            "statistics": statistics,
            "recent_checks": checks,
            "recent_alerts": alerts
        }


        # =================================================
        # AI PROMPT
        # =================================================

        prompt = f"""
You are an API monitoring and reliability expert.

Analyze the following monitoring data from APIWatch.

Identify:

1. Overall API health
2. Reliability and uptime concerns
3. Response-time and performance concerns
4. Recent failures or patterns
5. Alert-related problems
6. Possible causes based ONLY on the supplied data
7. Practical recommendations

IMPORTANT:
- Do not invent information.
- Do not claim a cause as certain unless the data proves it.
- Clearly distinguish facts from possible causes.
- Keep the explanation understandable for a BSc Computer Science project.
- Do not expose API keys or credentials.
- Do not recommend changing the APIWatch monitoring system itself.

Use exactly these sections:

## Overall Health

## Key Findings

## Performance Analysis

## Reliability Analysis

## Alert Analysis

## Possible Causes

## Recommendations

APIWatch monitoring data:

{json.dumps(monitoring_data, indent=2, default=str)}
"""


        # =================================================
        # GEMINI CLIENT
        # =================================================

        client = get_gemini_client()


        # =================================================
        # MODEL FALLBACK SYSTEM
        # =================================================

        models = [
            "gemini-3.8-flash",
            "gemini-3.7-flash",
            "gemini-2.5-flash"
        ]

        response = None
        last_error = None


        # =================================================
        # TRY MODELS
        # =================================================

        for model_name in models:

            print(
                f"Trying Gemini model: {model_name}"
            )

            for attempt in range(1, 3):

                try:

                    print(
                        f"Attempt {attempt}/2 "
                        f"for {model_name}"
                    )

                    response = client.models.generate_content(
                        model=model_name,
                        contents=prompt
                    )

                    if response and response.text:

                        print(
                            f"Gemini analysis successful "
                            f"using {model_name}"
                        )

                        break

                except Exception as gemini_error:

                    last_error = str(gemini_error)

                    print(
                        f"{model_name} attempt "
                        f"{attempt} failed:"
                    )

                    print(last_error)

                    temporary_error = (
                        "503" in last_error
                        or "UNAVAILABLE" in last_error
                        or "429" in last_error
                        or "RESOURCE_EXHAUSTED" in last_error
                    )

                    if temporary_error and attempt < 2:

                        print(
                            "Temporary Gemini error. "
                            "Retrying in 3 seconds..."
                        )

                        time.sleep(3)

                    else:

                        break


            # Stop if a model successfully responded

            if response and response.text:
                break


        # =================================================
        # NO MODEL AVAILABLE
        # =================================================

        if not response or not response.text:

            return jsonify({
                "success": False,
                "message": "AI analysis is temporarily unavailable",
                "error": (
                    "All configured Gemini models "
                    "were unavailable. Please try again later."
                )
            }), 503


        # =================================================
        # SUCCESS
        # =================================================

        return jsonify({
            "success": True,
            "api_id": api_id,
            "api_name": api["api_name"],
            "analysis": response.text
        }), 200


    except Exception as e:

        print("AI ANALYSIS ERROR:", str(e))

        return jsonify({
            "success": False,
            "message": "AI analysis failed",
            "error": str(e)
        }), 500


    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()