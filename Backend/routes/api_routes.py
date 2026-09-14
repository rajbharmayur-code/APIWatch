from flask import Blueprint, request, jsonify, session
from db import get_db_connection
from routes.health_check import perform_health_check
from utils.calculations import get_api_statistics
from scheduler import add_api_job, remove_api_job

api_routes = Blueprint("api_routes", __name__)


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
# ADD API
# =========================================================

@api_routes.route("/add", methods=["POST"])
def add_api():

    login_error = require_login()

    if login_error:
        return login_error

    data = request.get_json() or {}

    user_id = session["user_id"]

    api_name = data.get("api_name")
    url = data.get("url")
    method = data.get("method", "GET")
    expected_status = data.get("expected_status", 200)
    interval_seconds = data.get("interval_seconds", 300)
    is_active = data.get("is_active", 1)

    if not api_name or not url:

        return jsonify({
            "success": False,
            "message": "API name and URL are required"
        }), 400

    try:

        conn = get_db_connection()
        cursor = conn.cursor()

        query = """
        INSERT INTO apis
        (
            user_id,
            api_name,
            url,
            method,
            expected_status,
            interval_seconds,
            is_active
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """

        cursor.execute(
            query,
            (
                user_id,
                api_name,
                url,
                method,
                expected_status,
                interval_seconds,
                is_active
            )
        )

        conn.commit()

        api_id = cursor.lastrowid

        cursor.close()
        conn.close()

        if int(is_active) == 1:

            add_api_job(
                api_id,
                int(interval_seconds)
            )

        return jsonify({
            "success": True,
            "message": "API added successfully",
            "api_id": api_id
        }), 201

    except Exception as e:

        return jsonify({
            "success": False,
            "message": str(e)
        }), 500


# =========================================================
# GET ALL APIs
# =========================================================

@api_routes.route("", methods=["GET"])
def get_apis():

    login_error = require_login()

    if login_error:
        return login_error

    user_id = session["user_id"]

    try:

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
        SELECT
            a.api_id,
            a.user_id,
            a.api_name,
            a.url,
            a.method,
            a.expected_status,
            a.interval_seconds,
            a.is_active,
            a.created_at,

            latest.status AS health_status,
            latest.status_code AS last_status_code,
            latest.checked_at AS last_checked_at

        FROM apis a

        LEFT JOIN api_checks latest
        ON latest.check_id = (
            SELECT ac.check_id
            FROM api_checks ac
            WHERE ac.api_id = a.api_id
            ORDER BY ac.checked_at DESC, ac.check_id DESC
            LIMIT 1
        )

        WHERE a.user_id = %s
        ORDER BY a.created_at DESC
        """

        cursor.execute(query, (user_id,))

        apis = cursor.fetchall()

        cursor.close()
        conn.close()

        return jsonify({
            "success": True,
            "count": len(apis),
            "apis": apis
        }), 200

    except Exception as e:

        return jsonify({
            "success": False,
            "message": str(e)
        }), 500


# =========================================================
# API HEALTH CHECK
# =========================================================

@api_routes.route("/check/<int:api_id>", methods=["GET"])
def check_api(api_id):

    login_error = require_login()

    if login_error:
        return login_error

    try:

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT api_id
            FROM apis
            WHERE api_id = %s AND user_id = %s
            """,
            (api_id, session["user_id"])
        )

        api = cursor.fetchone()

        cursor.close()
        conn.close()

        if not api:

            return jsonify({
                "success": False,
                "message": "API not found"
            }), 404

        result = perform_health_check(api_id)

        if not result.get("success"):
            return jsonify(result), 500

        return jsonify(result), 200

    except Exception as e:

        return jsonify({
            "success": False,
            "message": str(e)
        }), 500


# =========================================================
# GET API CHECK HISTORY
# =========================================================

@api_routes.route("/check-history/<int:api_id>", methods=["GET"])
def get_check_history(api_id):

    login_error = require_login()

    if login_error:
        return login_error

    try:

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT api_id
            FROM apis
            WHERE api_id = %s AND user_id = %s
            """,
            (api_id, session["user_id"])
        )

        api = cursor.fetchone()

        if not api:

            cursor.close()
            conn.close()

            return jsonify({
                "success": False,
                "message": "API not found"
            }), 404

        # Optional limit
        limit = request.args.get("limit", type=int)

        if limit is not None:

            # Keep limit within a safe range
            limit = max(1, min(limit, 100))

            query = f"""
            SELECT
                check_id,
                api_id,
                status,
                status_code,
                response_time,
                error_message,
                checked_at
            FROM api_checks
            WHERE api_id = %s
            ORDER BY checked_at DESC, check_id DESC
            LIMIT {limit}
            """

        else:

            # Full history when no limit is provided
            query = """
            SELECT
                check_id,
                api_id,
                status,
                status_code,
                response_time,
                error_message,
                checked_at
            FROM api_checks
            WHERE api_id = %s
            ORDER BY checked_at DESC, check_id DESC
            """

        cursor.execute(query, (api_id,))

        checks = cursor.fetchall()

        cursor.close()
        conn.close()

        return jsonify({
            "success": True,
            "api_id": api_id,
            "count": len(checks),
            "checks": checks
        }), 200

    except Exception as e:

        return jsonify({
            "success": False,
            "message": str(e)
        }), 500


# =========================================================
# GET API STATISTICS
# =========================================================

@api_routes.route("/statistics/<int:api_id>", methods=["GET"])
def get_statistics(api_id):

    login_error = require_login()

    if login_error:
        return login_error

    try:

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT api_id
            FROM apis
            WHERE api_id = %s AND user_id = %s
            """,
            (api_id, session["user_id"])
        )

        api = cursor.fetchone()

        cursor.close()
        conn.close()

        if not api:

            return jsonify({
                "success": False,
                "message": "API not found"
            }), 404

        result = get_api_statistics(api_id)

        return jsonify({
            "success": True,
            "statistics": result
        }), 200

    except Exception as e:

        return jsonify({
            "success": False,
            "message": str(e)
        }), 500


# =========================================================
# ACTIVE ALERTS
# =========================================================

@api_routes.route("/alerts", methods=["GET"])
def get_active_alerts():

    login_error = require_login()

    if login_error:
        return login_error

    user_id = session["user_id"]

    try:

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                a.alert_id,
                a.api_id,
                api.api_name,
                a.alert_type,
                a.message,
                a.severity,
                a.is_resolved,
                a.created_at,
                a.resolved_at
            FROM alerts a
            JOIN apis api
                ON a.api_id = api.api_id
            WHERE api.user_id = %s
            AND a.is_resolved = 0
            ORDER BY a.created_at DESC
            """,
            (user_id,)
        )

        alerts = cursor.fetchall()

        cursor.close()
        connection.close()

        return jsonify({
            "success": True,
            "active_alerts": len(alerts),
            "alerts": alerts
        }), 200

    except Exception as e:

        return jsonify({
            "success": False,
            "message": str(e)
        }), 500


# =========================================================
# ALERT HISTORY
# =========================================================

@api_routes.route("/alerts/history", methods=["GET"])
def get_alert_history():

    login_error = require_login()

    if login_error:
        return login_error

    user_id = session["user_id"]

    try:

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                a.alert_id,
                a.api_id,
                api.api_name,
                a.alert_type,
                a.message,
                a.severity,
                a.is_resolved,
                a.created_at,
                a.resolved_at
            FROM alerts a
            JOIN apis api
                ON a.api_id = api.api_id
            WHERE api.user_id = %s
            AND a.is_resolved = 1
            ORDER BY a.resolved_at DESC, a.created_at DESC
            """,
            (user_id,)
        )

        alerts = cursor.fetchall()

        cursor.close()
        connection.close()

        return jsonify({
            "success": True,
            "count": len(alerts),
            "alerts": alerts
        }), 200

    except Exception as e:

        return jsonify({
            "success": False,
            "message": str(e)
        }), 500


# =========================================================
# UPDATE API
# =========================================================

@api_routes.route("/update/<int:api_id>", methods=["PUT"])
def update_api(api_id):

    login_error = require_login()

    if login_error:
        return login_error

    data = request.get_json() or {}

    user_id = session["user_id"]

    api_name = data.get("api_name")
    url = data.get("url")
    method = data.get("method", "GET")
    expected_status = data.get("expected_status", 200)
    interval_seconds = data.get("interval_seconds", 300)
    is_active = data.get("is_active", 1)

    if not api_name or not url:

        return jsonify({
            "success": False,
            "message": "API name and URL are required"
        }), 400

    try:

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT api_id
            FROM apis
            WHERE api_id = %s AND user_id = %s
            """,
            (api_id, user_id)
        )

        api = cursor.fetchone()

        if not api:

            cursor.close()
            conn.close()

            return jsonify({
                "success": False,
                "message": "API not found"
            }), 404

        query = """
        UPDATE apis
        SET
            api_name = %s,
            url = %s,
            method = %s,
            expected_status = %s,
            interval_seconds = %s,
            is_active = %s
        WHERE api_id = %s
        """

        cursor.execute(
            query,
            (
                api_name,
                url,
                method,
                expected_status,
                interval_seconds,
                is_active,
                api_id
            )
        )

        conn.commit()

        cursor.close()
        conn.close()

        if int(is_active) == 1:

            add_api_job(
                api_id,
                int(interval_seconds)
            )

        else:

            remove_api_job(api_id)

        return jsonify({
            "success": True,
            "message": "API updated successfully"
        }), 200

    except Exception as e:

        return jsonify({
            "success": False,
            "message": str(e)
        }), 500


# =========================================================
# DELETE API
# =========================================================

@api_routes.route("/delete/<int:api_id>", methods=["DELETE"])
def delete_api(api_id):

    login_error = require_login()

    if login_error:
        return login_error

    user_id = session["user_id"]

    try:

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT api_id
            FROM apis
            WHERE api_id = %s AND user_id = %s
            """,
            (api_id, user_id)
        )

        api = cursor.fetchone()

        if not api:

            cursor.close()
            conn.close()

            return jsonify({
                "success": False,
                "message": "API not found"
            }), 404

        remove_api_job(api_id)

        cursor.execute(
            """
            DELETE FROM alerts
            WHERE api_id = %s
            """,
            (api_id,)
        )

        cursor.execute(
            """
            DELETE FROM api_checks
            WHERE api_id = %s
            """,
            (api_id,)
        )

        cursor.execute(
            """
            DELETE FROM apis
            WHERE api_id = %s
            """,
            (api_id,)
        )

        conn.commit()

        cursor.close()
        conn.close()

        return jsonify({
            "success": True,
            "message": "API deleted successfully"
        }), 200

    except Exception as e:

        return jsonify({
            "success": False,
            "message": str(e)
        }), 500


# =========================================================
# MONITORING ON/OFF
# =========================================================

@api_routes.route("/toggle-monitoring/<int:api_id>", methods=["PUT"])
def toggle_monitoring(api_id):

    login_error = require_login()

    if login_error:
        return login_error

    data = request.get_json() or {}

    is_active = data.get("is_active")

    if is_active not in [0, 1]:

        return jsonify({
            "success": False,
            "message": "is_active must be 0 or 1"
        }), 400

    user_id = session["user_id"]

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute(
            """
            SELECT
                api_id,
                interval_seconds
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

        cursor.execute(
            """
            UPDATE apis
            SET is_active = %s
            WHERE api_id = %s
            AND user_id = %s
            """,
            (is_active, api_id, user_id)
        )

        conn.commit()

        if is_active == 1:

            add_api_job(
                api_id,
                api["interval_seconds"]
            )

            message = "API monitoring enabled"

        else:

            remove_api_job(api_id)

            message = "API monitoring disabled"

        return jsonify({
            "success": True,
            "message": message,
            "api_id": api_id,
            "is_active": is_active
        }), 200

    except Exception as e:

        conn.rollback()

        return jsonify({
            "success": False,
            "message": str(e)
        }), 500

    finally:

        cursor.close()
        conn.close()


# =========================================================
# RESOLVE ALERT
# =========================================================
@api_routes.route("/alerts/resolve/<int:alert_id>", methods=["PUT"])
def resolve_alert(alert_id):

    if "user_id" not in session:
        return jsonify({
            "success": False,
            "message": "Login required"
        }), 401

    user_id = session["user_id"]

    conn = None
    cursor = None

    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Get alert and verify that it belongs to the logged-in user
        cursor.execute("""
            SELECT
                a.alert_id,
                a.api_id,
                a.is_resolved
            FROM alerts a
            JOIN apis api ON a.api_id = api.api_id
            WHERE a.alert_id = %s
              AND api.user_id = %s
        """, (alert_id, user_id))

        alert = cursor.fetchone()

        if not alert:
            return jsonify({
                "success": False,
                "message": "Alert not found"
            }), 404

        if alert["is_resolved"] == 1:
            return jsonify({
                "success": False,
                "message": "Alert is already resolved"
            }), 400

        # Get the latest health check for this API
        cursor.execute("""
            SELECT status
            FROM api_checks
            WHERE api_id = %s
            ORDER BY checked_at DESC, check_id DESC
            LIMIT 1
        """, (alert["api_id"],))

        latest_check = cursor.fetchone()

        # Do not allow manual resolution while API is DOWN
        if not latest_check:
            return jsonify({
                "success": False,
                "message": "Cannot resolve this alert because the current API health status is unavailable."
            }), 409

        if latest_check["status"] != "UP":
            return jsonify({
                "success": False,
                "message": "Cannot resolve this alert because the API is still DOWN. The alert will be resolved automatically when the API recovers."
            }), 409

        # API is UP, so the alert can be resolved
        cursor.execute("""
            UPDATE alerts
            SET
                is_resolved = 1,
                resolved_at = CURRENT_TIMESTAMP
            WHERE alert_id = %s
        """, (alert_id,))

        conn.commit()

        return jsonify({
            "success": True,
            "message": "Alert resolved successfully"
        }), 200

    except Exception as e:

        if conn:
            conn.rollback()

        print("Resolve alert error:", e)

        return jsonify({
            "success": False,
            "message": "Failed to resolve alert"
        }), 500

    finally:

        if cursor:
            cursor.close()

        if conn:
            conn.close()