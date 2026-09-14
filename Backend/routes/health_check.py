import requests
import time

from db import get_db_connection


def perform_health_check(api_id):
    """
    Performs a health check for the given API,
    saves the result in api_checks,
    and manages alerts.
    """

    api = None

    try:

        # =========================================================
        # GET API DETAILS
        # =========================================================

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT *
            FROM apis
            WHERE api_id = %s
            """,
            (api_id,)
        )

        api = cursor.fetchone()

        cursor.close()
        conn.close()

        if not api:

            return {
                "success": False,
                "message": "API not found"
            }


        # =========================================================
        # SEND REQUEST
        # =========================================================

        start_time = time.time()

        response = requests.request(
            method=api["method"],
            url=api["url"],
            timeout=10
        )

        response_time = round(
            (time.time() - start_time) * 1000,
            2
        )


        # =========================================================
        # CHECK STATUS
        # =========================================================

        if response.status_code == api["expected_status"]:

            status = "UP"

        else:

            status = "DOWN"


        # =========================================================
        # SAVE CHECK RESULT + ALERT MANAGEMENT
        # =========================================================

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            INSERT INTO api_checks
            (
                api_id,
                status,
                status_code,
                response_time,
                error_message
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                api_id,
                status,
                response.status_code,
                response_time,
                None
            )
        )


        # =========================================================
        # API IS DOWN
        # =========================================================

        if status == "DOWN":

            alert_type = "STATUS_CODE"

            alert_message = (
                f"API returned status code "
                f"{response.status_code}. "
                f"Expected {api['expected_status']}."
            )


            # -----------------------------------------------------
            # Check for an ACTIVE alert of the same type
            # -----------------------------------------------------

            cursor.execute(
                """
                SELECT alert_id
                FROM alerts
                WHERE api_id = %s
                AND alert_type = %s
                AND is_resolved = 0
                LIMIT 1
                """,
                (
                    api_id,
                    alert_type
                )
            )

            existing_alert = cursor.fetchone()


            # -----------------------------------------------------
            # Create alert if none is currently active
            #
            # This intentionally does NOT depend on the previous
            # health-check status.
            #
            # Therefore, if somebody manually resolves an alert
            # while the API is still DOWN, the next failed check
            # will create a new active alert.
            # -----------------------------------------------------

            if not existing_alert:

                cursor.execute(
                    """
                    INSERT INTO alerts
                    (
                        api_id,
                        alert_type,
                        message,
                        severity
                    )
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        api_id,
                        alert_type,
                        alert_message,
                        "CRITICAL"
                    )
                )


        # =========================================================
        # API IS UP
        # =========================================================

        elif status == "UP":

            # -----------------------------------------------------
            # The API has recovered.
            #
            # Resolve all currently active alerts belonging to
            # this API.
            # -----------------------------------------------------

            cursor.execute(
                """
                UPDATE alerts
                SET
                    is_resolved = 1,
                    resolved_at = CURRENT_TIMESTAMP
                WHERE api_id = %s
                AND is_resolved = 0
                """,
                (api_id,)
            )


        conn.commit()

        cursor.close()
        conn.close()


        return {
            "success": True,
            "api_id": api_id,
            "api_name": api["api_name"],
            "status": status,
            "status_code": response.status_code,
            "response_time_ms": response_time
        }


    # =========================================================
    # REQUEST ERROR
    # =========================================================

    except requests.exceptions.RequestException as e:

        error_message = str(e)

        try:

            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)


            # -----------------------------------------------------
            # SAVE FAILED REQUEST
            # -----------------------------------------------------

            cursor.execute(
                """
                INSERT INTO api_checks
                (
                    api_id,
                    status,
                    status_code,
                    response_time,
                    error_message
                )
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    api_id,
                    "DOWN",
                    None,
                    None,
                    error_message
                )
            )


            # -----------------------------------------------------
            # CONNECTION ERROR ALERT
            # -----------------------------------------------------

            alert_type = "CONNECTION_ERROR"


            # -----------------------------------------------------
            # Check for an ACTIVE connection-error alert
            # -----------------------------------------------------

            cursor.execute(
                """
                SELECT alert_id
                FROM alerts
                WHERE api_id = %s
                AND alert_type = %s
                AND is_resolved = 0
                LIMIT 1
                """,
                (
                    api_id,
                    alert_type
                )
            )

            existing_alert = cursor.fetchone()


            # -----------------------------------------------------
            # Create alert if none is currently active
            #
            # If a previously resolved alert exists, that does NOT
            # prevent a new alert from being created.
            # -----------------------------------------------------

            if not existing_alert:

                cursor.execute(
                    """
                    INSERT INTO alerts
                    (
                        api_id,
                        alert_type,
                        message,
                        severity
                    )
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        api_id,
                        alert_type,
                        error_message,
                        "CRITICAL"
                    )
                )


            conn.commit()

            cursor.close()
            conn.close()


        except Exception:

            pass


        return {
            "success": False,
            "api_id": api_id,
            "status": "DOWN",
            "message": error_message
        }


    # =========================================================
    # OTHER ERROR
    # =========================================================

    except Exception as e:

        return {
            "success": False,
            "api_id": api_id,
            "message": str(e)
        }