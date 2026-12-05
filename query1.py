"""
Query 1: "What is Jason's average IoT device readings in the past minute, hour, and day?"

Uses only Jason's physical sensor (by device_id) from NeonDB:
table public."Sensor_Data", JSON column "payload".

The physical sensor is not always online, so the windows are measured back
from the sensor's MOST RECENT reading, not from the real current time:
    past minute = (latest - 1 minute, latest]
    past hour   = (latest - 1 hour,   latest]
    past day    = (latest - 1 day,    latest]

Import into server.py to implement Query 1:

    import query1
    ...
    if query == "1":
        try:
            response = query1.answer()
        except Exception as e:
            print(f"Query 1 error: {e!r}")
            response = f"Query 1 failed: {e}"
"""

import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import psycopg2  # PostgreSQL connecting library
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))  # .env next to this file

PST = ZoneInfo("America/Los_Angeles")
DEFAULT_DEVICE_ID = "y8w-981-n2k-7of"

sql = """
WITH device_readings AS (
        -- every reading from Jason's physical board, unpacked from JSON
        SELECT
            (payload::jsonb ->> 'timestamp')::timestamptz AS ts,
            (payload::jsonb ->> 'temperature')::float     AS temperature,
            (payload::jsonb ->> 'humidity')::float        AS humidity,
            (payload::jsonb ->> 'light')::float           AS light
        FROM public."Sensor_Data"
        WHERE payload::jsonb ->> 'device_id' = %(device_id)s
),
latest AS (
        -- the most recent reading becomes our "current time"
        SELECT MAX(ts) AS anchor FROM device_readings
)
SELECT
    w.label,
    COUNT(r.ts),
    AVG(r.temperature),
    AVG(r.humidity),
    AVG(r.light),
    l.anchor
FROM (VALUES
        ('Past minute', interval '1 minute'),
        ('Past hour',   interval '1 hour'),
        ('Past day',    interval '1 day')
     ) AS w(label, span)
CROSS JOIN latest l
LEFT JOIN device_readings r
       ON r.ts >  l.anchor - w.span
      AND r.ts <= l.anchor
GROUP BY w.label, w.span, l.anchor
ORDER BY w.span;
"""


def celsius_to_f(c):
    return c * 9 / 5 + 32


def _fmt(value, unit="", digits=1):
    return "n/a" if value is None else f"{value:.{digits}f}{unit}"


def answer():
    device_id = os.getenv("DEVICE_ID") or "y8w-981-n2k-7of"
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError(
            "DATABASE_URL is not set. Add it to the .env file beside server1.py."
        )
    con = psycopg2.connect(database_url, connect_timeout=10)
    try: 
        with con.cursor() as cur: #Opens cursor to talk and hold SQL queries on the connection
            cur.execute(sql, {"device_id": device_id})
            rows = cur.fetchall()  # list of tuples, one per time window
    finally:
        con.close()

    anchor = rows[0][5] if rows else None
    if anchor is None:
        return f"No readings found for device {device_id}."

    latest_pst = anchor.astimezone(PST).strftime("%b %d, %Y %I:%M %p %Z")
    lines = [f"Physical IoT sensor averages, measured back from the latest reading ({latest_pst})"]
    for label, count, temp_c, humidity, light, _ in rows:
        if count == 0:
            lines.append(f"{label}: no readings")
            continue
        lines.append(
            f"{label} ({count} readings): "
            f"temp {_fmt(celsius_to_f(temp_c), ' °F')} | "
            f"humidity {_fmt(humidity, '%')} | "
            f"light {_fmt(light, digits=0)}"
        )
    return "\n".join(lines)


if __name__ == "__main__":
    print(answer())
