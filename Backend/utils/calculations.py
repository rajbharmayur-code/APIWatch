from db import get_db_connection


def get_api_statistics(api_id):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            COUNT(*) AS total_checks,
            SUM(CASE WHEN status = 'UP' THEN 1 ELSE 0 END) AS successful_checks,
            SUM(CASE WHEN status = 'DOWN' THEN 1 ELSE 0 END) AS failed_checks,
            AVG(response_time) AS average_response_time,
            MIN(response_time) AS minimum_response_time,
            MAX(response_time) AS maximum_response_time
        FROM api_checks
        WHERE api_id = %s
    """

    cursor.execute(query, (api_id,))
    result = cursor.fetchone()

    cursor.close()
    connection.close()

    total_checks = result["total_checks"] or 0
    successful_checks = result["successful_checks"] or 0
    failed_checks = result["failed_checks"] or 0

    if total_checks > 0:
        uptime_percentage = (successful_checks / total_checks) * 100
        downtime_percentage = (failed_checks / total_checks) * 100
    else:
        uptime_percentage = 0
        downtime_percentage = 0

    return {
        "api_id": api_id,
        "total_checks": total_checks,
        "successful_checks": successful_checks,
        "failed_checks": failed_checks,
        "uptime_percentage": round(uptime_percentage, 2),
        "downtime_percentage": round(downtime_percentage, 2),
        "average_response_time": round(result["average_response_time"] or 0, 2),
        "minimum_response_time": round(result["minimum_response_time"] or 0, 2),
        "maximum_response_time": round(result["maximum_response_time"] or 0, 2)
    }