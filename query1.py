"""
Import into server.py to implement Query1: 
        from dotenv import load_dotenv
import query1
load_dotenv()
...
if query == "1":
    try:
        response = query1.answer()
    except Exception as e:
        response = f"Query 1 failed: {e}"
elif query in ("2", "3"):
    response = f"Query {query} received; analytics are not implemented yet."
"""

import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import psycopg2
from dotenv import load_dotenv

PST = ZoneInfo("America/Los_Angeles")

sql = """
WITH readings AS (
        SELECT 
            (payload::jsonb ->> 'timestamp')::timestamptz AS ts,
            (payload::jsonb ->> 'temperature')::float AS temperature,
            (payload::jsonb ->> 'humidity')::float AS humidity,
            (payload::jsonb ->> 'light')::float AS light
        FROM public."Sensor_Data"
        WHERE payload::jsonb ->> 'device_id' = %(device_id)s
            AND (payload::jsonb ->>'timestamp')::timestamptz >= now() - interval '1 day'
)
SELECT
    w.label,
    COUNT(r.ts),
    AVG(r.temperature),
    AVG(r.humidity),
    AVG(r.light)
FROM (VALUES
        ('Past minute', interval '1 minute'),
        ('Past hour',   interval '1 hour'),
        ('Past day',    interval '1 day')
     ) AS w(label, span)
LEFT JOIN readings r ON r.ts >= now() - w.span
GROUP BY w.label, w.span
ORDER BY w.span;
"""

def celsius_to_f(c):
    return c * 9 / 5 + 32

def _fmt(value, unit="", digits=1):
    return "n/a" if value is None else f"{value:.{digits}f} {unit}"

def answer():
    load_dotenv(Path(__file__).resolve().with_name(".env"))
    device_id = os.getenv("DEVICE_ID") or "y8w-981-n2k-7of"
    database_url = os.getenv("JASON_DATABASE_URL")
    if not database_url:
        raise RuntimeError(
            "JASON_DATABASE_URL is not set. Add it to the .env file beside query1.py."
        )
    con = psycopg2.connect(database_url, connect_timeout=10)
    try: 
        with con.cursor() as cur: #Opens cursor to talk and hold SQL queries on the connection
            cur.execute(sql, {"device_id": device_id})
            rows = cur.fetchall() #returns all results cursor is hold as list of tuples
    finally:
        con.close()
    now_pst = datetime.now(PST).strftime("%b %d, %Y %I:%M %p %Z")
    lines = [f"Physical IoT sensor averages as of {now_pst}"]
    for label, count, temp_c, humidity, light in rows:
        if count ==0:
            lines.append(f"{label}: no readings")
            continue
        lines.append(
            f"{label} {count} readings: "
            f"temp{_fmt(celsius_to_f(temp_c), 'F')} | "
            f"humidity {_fmt(humidity, '%')} | "
            f"light {_fmt(light, digits=0)}"
        )
    return "\n".join(lines)
if __name__ == "__main__":
    print(answer())
