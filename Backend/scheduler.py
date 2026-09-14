from apscheduler.schedulers.background import BackgroundScheduler

from db import get_db_connection
from routes.health_check import perform_health_check


scheduler = None


def check_api(api_id):
    """
    Perform a health check for one API.
    """
    result = perform_health_check(api_id)

    print(
        f"API {api_id} checked: "
        f"{result.get('status', 'ERROR')}"
    )


def add_api_job(api_id, interval_seconds):
    """
    Add or update monitoring job for an API.
    """

    global scheduler

    if scheduler is None:
        return False

    scheduler.add_job(
        check_api,
        "interval",
        seconds=interval_seconds,
        args=[api_id],
        id=f"api_{api_id}",
        replace_existing=True
    )

    print(
        f"API {api_id} monitoring ON - "
        f"every {interval_seconds} seconds"
    )

    return True


def remove_api_job(api_id):
    """
    Remove monitoring job for an API.
    """

    global scheduler

    if scheduler is None:
        return False

    job_id = f"api_{api_id}"

    try:
        scheduler.remove_job(job_id)

        print(
            f"API {api_id} monitoring OFF"
        )

        return True

    except Exception:
        # Job may already be removed
        return True


def start_scheduler():

    global scheduler

    scheduler = BackgroundScheduler()

    try:

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT api_id, interval_seconds
            FROM apis
            WHERE is_active = 1
        """)

        apis = cursor.fetchall()

        cursor.close()
        conn.close()

        for api in apis:

            add_api_job(
                api["api_id"],
                api["interval_seconds"]
            )

    except Exception as e:

        print(
            f"Scheduler setup error: {e}"
        )

    scheduler.start()

    print(
        "APIWatch Scheduler Started"
    )

    return scheduler

