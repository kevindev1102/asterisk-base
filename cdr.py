import pymysql
from config import DB_HOST, DB_USER, DB_PASS, DB_NAME


def _get_connection():
    """Crea una conexion a la base de datos asteriskcdrdb."""
    return pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASS,
        database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor,
    )


def minutes_by_extension(start_date: str) -> list:
    """Minutos agrupados por extension desde una fecha."""
    conn = _get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    src AS extension,
                    cnam AS name,
                    COUNT(*) AS calls,
                    ROUND(SUM(billsec) / 60, 2) AS minutes,
                    SUM(CASE WHEN disposition = 'ANSWERED' THEN 1 ELSE 0 END) AS answered,
                    SUM(CASE WHEN disposition != 'ANSWERED' THEN 1 ELSE 0 END) AS not_answered
                FROM cdr
                WHERE calldate >= %s AND src != ''
                GROUP BY src, cnam
                ORDER BY minutes DESC
                """,
                (start_date,),
            )
            return cursor.fetchall()
    finally:
        conn.close()


def calls_by_extension(extension: str, start_date: str, end_date: str) -> list:
    """Detalle de llamadas de una extension en un rango de fechas."""
    conn = _get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    calldate,
                    clid,
                    src,
                    dst,
                    disposition,
                    duration,
                    billsec,
                    did,
                    recordingfile,
                    cnam,
                    outbound_cnum,
                    dst_cnam
                FROM cdr
                WHERE (src = %s OR cnum = %s)
                  AND calldate BETWEEN %s AND %s
                ORDER BY calldate DESC
                """,
                (extension, extension, start_date, end_date),
            )
            return cursor.fetchall()
    finally:
        conn.close()


def summary_by_date(start_date: str, end_date: str) -> list:
    """Resumen de llamadas agrupado por dia."""
    conn = _get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    DATE(calldate) AS date,
                    COUNT(*) AS total_calls,
                    SUM(CASE WHEN disposition = 'ANSWERED' THEN 1 ELSE 0 END) AS answered,
                    SUM(CASE WHEN disposition = 'NO ANSWER' THEN 1 ELSE 0 END) AS no_answer,
                    SUM(CASE WHEN disposition = 'BUSY' THEN 1 ELSE 0 END) AS busy,
                    SUM(CASE WHEN disposition = 'FAILED' THEN 1 ELSE 0 END) AS failed,
                    ROUND(SUM(billsec) / 60, 2) AS total_minutes,
                    ROUND(AVG(billsec), 0) AS avg_duration_sec
                FROM cdr
                WHERE calldate BETWEEN %s AND %s
                GROUP BY DATE(calldate)
                ORDER BY date DESC
                """,
                (start_date, end_date),
            )
            return cursor.fetchall()
    finally:
        conn.close()


def recent_calls(limit: int = 50) -> list:
    """Ultimas llamadas registradas."""
    conn = _get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT
                    calldate,
                    src,
                    cnam,
                    dst,
                    dst_cnam,
                    disposition,
                    duration,
                    billsec,
                    did,
                    recordingfile
                FROM cdr
                ORDER BY calldate DESC
                LIMIT %s
                """,
                (limit,),
            )
            return cursor.fetchall()
    finally:
        conn.close()
