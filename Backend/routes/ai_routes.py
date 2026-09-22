import os
import json
import time
import requests

from flask import Blueprint, jsonify, session, request
from db import get_db_connection
from google import genai
from google.genai import types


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
        raise Exception(
            "GEMINI_API_KEY is not configured"
        )

    return genai.Client(
        api_key=api_key,
        http_options={
            "api_version": "v1",
            "timeout": 10000,
            "retry_options": types.HttpRetryOptions(attempts=1)
        }
    )


# =========================================================
# BUILD MONITORING DATA
# =========================================================

def get_monitoring_data(api_id, user_id):

    conn = None
    cursor = None

    try:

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
            return None, None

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

        if statistics:

            for key in statistics:
                statistics[key] = serialize_value(
                    statistics[key]
                )

        monitoring_data = {
            "api": api,
            "statistics": statistics,
            "recent_checks": checks,
            "recent_alerts": alerts
        }

        return api, monitoring_data

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()


# =========================================================
# BUILD AI PROMPT
# =========================================================

def build_prompt(monitoring_data):

    return f"""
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

{json.dumps(
    monitoring_data,
    indent=2,
    default=str
)}
"""


# =========================================================
# START BACKGROUND AI ANALYSIS
# =========================================================

@ai_routes.route("/analyze/<int:api_id>", methods=["GET"])
def analyze_api(api_id):

    login_error = require_login()

    if login_error:
        return login_error

    user_id = session["user_id"]

    try:

        # =================================================
        # GET MONITORING DATA
        # =================================================

        api, monitoring_data = get_monitoring_data(
            api_id,
            user_id
        )

        if not api:

            return jsonify({
                "success": False,
                "message": "API not found"
            }), 404

        # =================================================
        # BUILD PROMPT
        # =================================================

        prompt = build_prompt(monitoring_data)

        # =================================================
        # GEMINI CLIENT
        # =================================================

        client = get_gemini_client()

        print(
            "Starting Gemini background analysis "
            "for API:",
            api_id
        )

        # =================================================
        # BACKGROUND INTERACTION
        # =================================================

        interaction = client.interactions.create(
            model="gemini-3.8-flash",
            input=prompt,
            background=True
        )

        interaction_id = getattr(
            interaction,
            "id",
            None
        )

        if not interaction_id:

            print(
                "Gemini did not return an interaction ID."
            )

            return jsonify({
                "success": False,
                "message": (
                    "AI analysis could not be started"
                ),
                "error": (
                    "Gemini did not return an interaction ID."
                )
            }), 503

        print(
            "Gemini background interaction started:",
            interaction_id
        )

        # =================================================
        # RETURN IMMEDIATELY
        # =================================================

        return jsonify({
            "success": True,
            "status": "processing",
            "interaction_id": interaction_id,
            "api_id": api_id,
            "api_name": api["api_name"]
        }), 202

    except Exception as e:

        print(
            "AI ANALYSIS START ERROR:",
            str(e)
        )

        return jsonify({
            "success": False,
            "message": (
                "AI analysis is temporarily unavailable"
            ),
            "error": str(e)
        }), 503


# =========================================================
# CHECK BACKGROUND AI STATUS
# =========================================================

@ai_routes.route("/analyze/status/<interaction_id>", methods=["GET"])
def analyze_status(interaction_id):

    login_error = require_login()

    if login_error:
        return login_error

    try:

        print(
            "Checking Gemini interaction:",
            interaction_id
        )

        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:

            return jsonify({
                "success": False,
                "status": "failed",
                "message": (
                    "GEMINI_API_KEY is not configured"
                )
            }), 503

        # =================================================
        # DIRECT GEMINI STATUS REQUEST
        # =================================================

        try:

            response = requests.get(
                f"https://generativelanguage.googleapis.com/v1beta/interactions/{interaction_id}",
                headers={
                    "x-goog-api-key": api_key,
                    "Api-Revision": "2026-05-20"
                },
                timeout=5
            )

            print(
                "Gemini status HTTP response:",
                response.status_code
            )

            # =================================================
            # GEMINI TEMPORARILY UNAVAILABLE
            # =================================================

            if response.status_code != 200:

                print(
                    "Gemini status HTTP error:",
                    response.status_code,
                    response.text
                )

                return jsonify({
                    "success": True,
                    "status": "processing",
                    "message": (
                        "Gemini is temporarily unavailable. "
                        "The analysis will be checked again."
                    )
                }), 200

            interaction = response.json()

        except Exception as e:

            print("=" * 60)
            print("GEMINI STATUS REQUEST ERROR")
            print("Interaction ID:", interaction_id)
            print("Error type:", type(e).__name__)
            print("Error:", str(e))
            print("=" * 60)

            return jsonify({
                "success": True,
                "status": "processing",
                "message": (
                    "Gemini is temporarily unavailable. "
                    "The analysis will be checked again."
                )
            }), 200

        # =================================================
        # GET STATUS
        # =================================================

        status = interaction.get(
            "status",
            None
        )

        print(
            "Gemini interaction status:",
            status
        )

        # =================================================
        # COMPLETED
        # =================================================

        if status == "completed":
            print("Gemini completed response:", interaction)

            analysis = interaction.get(
                "output_text",
                None
            )

            if not analysis:

                return jsonify({
                    "success": False,
                    "status": "failed",
                    "message": (
                        "Gemini returned an empty response."
                    )
                }), 503

            print(
                "Gemini analysis completed successfully."
            )

            return jsonify({
                "success": True,
                "status": "completed",
                "analysis": analysis
            }), 200

        # =================================================
        # FAILED
        # =================================================

        if status == "failed":

            print(
                "Gemini background interaction failed."
            )

            return jsonify({
                "success": False,
                "status": "failed",
                "message": (
                    "AI analysis is temporarily unavailable"
                ),
                "error": (
                    "Gemini could not complete "
                    "the analysis."
                )
            }), 503

        # =================================================
        # STILL PROCESSING
        # =================================================

        return jsonify({
            "success": True,
            "status": status or "processing"
        }), 200

    except Exception as e:

        print("=" * 60)
        print("AI STATUS ERROR")
        print("Interaction ID:", interaction_id)
        print("Error type:", type(e).__name__)
        print("Error:", str(e))
        print("=" * 60)

        return jsonify({
            "success": False,
            "status": "failed",
            "message": str(e),
            "error": str(e)
        }), 503