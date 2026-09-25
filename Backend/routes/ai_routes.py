import os
import uuid
import json
import threading

from flask import Blueprint, jsonify, session
from db import get_db_connection
from google import genai
from google.genai import types


# =========================================================
# AI ROUTES
# =========================================================

ai_routes = Blueprint("ai_routes", __name__)

# In-memory storage for background AI analysis jobs
ai_jobs = {}
ai_jobs_lock = threading.Lock()
# =========================================================
# BACKGROUND AI WORKER
# =========================================================

def run_ai_analysis(job_id, prompt):

    try:

        print(
            "Starting Gemini background worker:",
            job_id
        )

        client = get_gemini_client()

        models = (
            "gemini-3.6-flash",
            "gemini-3.8-flash"
        )
        analysis = None
        last_error = None

        for model_index, model in enumerate(models):
            try:
                print("Trying Gemini model:", model)

                response = client.models.generate_content(
                    model=model,
                    contents=prompt
                )

                analysis = getattr(
                    response,
                    "text",
                    None
                )

                if analysis:
                    break

                last_error = RuntimeError(
                    "Gemini returned an empty response."
                )

            except Exception as e:
                last_error = e
                error_text = str(e).upper()
                retryable_error = any(
                    marker in error_text
                    for marker in (
                        "503",
                        "504",
                        "UNAVAILABLE",
                        "DEADLINE_EXCEEDED"
                    )
                )

                is_last_model = model_index == len(models) - 1
                if not retryable_error or is_last_model:
                    raise

                print(
                    "Gemini model temporarily unavailable; "
                    "trying fallback model."
                )

        if not analysis and last_error:
            raise last_error

        if not analysis:

            with ai_jobs_lock:
                ai_jobs[job_id] = {
                    "status": "failed",
                    "message": (
                        "Gemini returned an empty response."
                    )
                }

            return

        with ai_jobs_lock:
            ai_jobs[job_id] = {
                "status": "completed",
                "analysis": analysis
            }

        print(
            "Gemini background analysis completed:",
            job_id
        )


    except Exception as e:

        print(
            "GEMINI BACKGROUND WORKER ERROR:",
            str(e)
        )

        with ai_jobs_lock:
            ai_jobs[job_id] = {
                "status": "failed",
                "message": (
                    "AI analysis is temporarily unavailable"
                ),
                "error": str(e)
            }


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
            "timeout": 60000,
            "retry_options": types.HttpRetryOptions(
                attempts=1
            )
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
        # START LOCAL BACKGROUND JOB
        # =================================================

        job_id = str(uuid.uuid4())

        with ai_jobs_lock:
            ai_jobs[job_id] = {
                "status": "processing"
            }

        worker = threading.Thread(
            target=run_ai_analysis,
            args=(job_id, prompt),
            daemon=True
        )

        worker.start()

        print(
            "Gemini background job started:",
            job_id
        )

        # =================================================
        # RETURN IMMEDIATELY
        # =================================================

        return jsonify({
            "success": True,
            "status": "processing",
            "interaction_id": job_id,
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
            "Checking local Gemini job:",
            interaction_id
        )

        with ai_jobs_lock:
            job = ai_jobs.get(interaction_id)

        if job is None:
            return jsonify({
                "success": False,
                "status": "failed",
                "message": "AI analysis job not found."
            }), 404

        status = job.get("status", "processing")

        print(
            "Local Gemini job status:",
            status
        )

        if status == "completed":
            analysis = job.get("analysis")

            if not analysis:
                return jsonify({
                    "success": False,
                    "status": "failed",
                    "message": "Gemini returned an empty response."
                }), 503

            print("Gemini analysis completed successfully.")
            return jsonify({
                "success": True,
                "status": "completed",
                "analysis": analysis
            }), 200

        if status == "failed":
            return jsonify({
                "success": False,
                "status": "failed",
                "message": job.get(
                    "message",
                    "AI analysis is temporarily unavailable"
                ),
                "error": job.get("error")
            }), 503

        return jsonify({
            "success": True,
            "status": status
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
