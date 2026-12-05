"""Compare physical and virtual sensor readings over the past hour."""
import json
import math
import os
from datetime import datetime
from pathlib import Path

import psycopg
import psycopg2
from dotenv import load_dotenv
from psycopg import sql

from query1 import DEFAULT_DEVICE_ID
from query3 import FEATURE_KEYS, SCHEMA, TABLE

FEATURES = ("Humidity", "Light", "Temperature")
PHYSICAL_FEATURE_KEYS = {
    "Humidity": ("humidity",),
    "Light": ("light",),
    "Temperature": ("temperature",),
}
MATCH_TOLERANCE_MINUTES = 5


def _number(value: object) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _normalize_payload(
    payload: object, feature_keys: dict[str, tuple[str, ...]]
) -> dict[str, float | None]:
    if isinstance(payload, str):
        payload = json.loads(payload)
    if not isinstance(payload, dict):
        return {feature: None for feature in FEATURES}

    normalized = {}
    for feature in FEATURES:
        values = [
            number
            for key in feature_keys[feature]
            if (number := _number(payload.get(key))) is not None
        ]
        normalized[feature] = sum(values) / len(values) if values else None
    return normalized


def _fetch_latest_physical_timestamp(
    connection_url: str, device_id: str
) -> datetime | None:
    connection = None
    try:
        connection = psycopg2.connect(connection_url, connect_timeout=10)
        connection.set_session(readonly=True)
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT (payload::jsonb ->> 'timestamp')::timestamptz
                FROM public."Sensor_Data"
                WHERE jsonb_typeof(payload::jsonb) = 'object'
                  AND payload::jsonb ->> 'device_id' = %s
                  AND payload::jsonb ->> 'timestamp' IS NOT NULL
                ORDER BY 1 DESC
                LIMIT 1
                """,
                (device_id,),
            )
            row = cursor.fetchone()
            return row[0] if row else None
    except psycopg2.Error as error:
        raise RuntimeError(
            f"Finding the latest physical payload failed "
            f"({type(error).__name__}); check JASON_DATABASE_URL and access "
            "to public.\"Sensor_Data\"."
        ) from error
    finally:
        if connection is not None:
            connection.close()


def _find_nearest_virtual_timestamp(
    connection_url: str, physical_timestamp: datetime
) -> datetime | None:
    try:
        with psycopg.connect(
            connection_url,
            connect_timeout=10,
            options="-c default_transaction_read_only=on -c timezone=UTC",
        ) as connection:
            connection.execute("SET statement_timeout = '15s'")
            with connection.cursor() as cursor:
                cursor.execute(
                    sql.SQL("""
                        SELECT time::timestamptz
                        FROM {}
                        WHERE time::timestamptz >=
                              %s::timestamptz - (%s * INTERVAL '1 minute')
                          AND time::timestamptz <=
                              %s::timestamptz + (%s * INTERVAL '1 minute')
                          AND jsonb_typeof(payload::jsonb) = 'object'
                        ORDER BY ABS(EXTRACT(EPOCH FROM (
                            time::timestamptz - %s::timestamptz
                        ))), time DESC
                        LIMIT 1
                    """).format(sql.Identifier(SCHEMA, TABLE)),
                    (
                        physical_timestamp,
                        MATCH_TOLERANCE_MINUTES,
                        physical_timestamp,
                        MATCH_TOLERANCE_MINUTES,
                        physical_timestamp,
                    ),
                )
                row = cursor.fetchone()
                return row[0] if row else None
    except psycopg.Error as error:
        raise RuntimeError(
            f"Finding a matching virtual payload failed "
            f"({type(error).__name__}); check MIN_DATABASE_URL and access "
            "to the virtual data table."
        ) from error


def _fetch_physical_payloads(
    connection_url: str, device_id: str, anchor_timestamp: datetime
) -> list[object]:
    connection = None
    try:
        connection = psycopg2.connect(connection_url, connect_timeout=10)
        connection.set_session(readonly=True)
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT payload
                FROM public."Sensor_Data"
                WHERE jsonb_typeof(payload::jsonb) = 'object'
                  AND payload::jsonb ->> 'device_id' = %s
                  AND (payload::jsonb ->> 'timestamp')::timestamptz
                      >= %s - INTERVAL '1 hour'
                  AND (payload::jsonb ->> 'timestamp')::timestamptz
                      <= %s
                """,
                (device_id, anchor_timestamp, anchor_timestamp),
            )
            return [row[0] for row in cursor.fetchall()]
    except psycopg2.Error as error:
        raise RuntimeError(
            f"Fetching physical readings failed ({type(error).__name__}); "
            "check JASON_DATABASE_URL and access to public.\"Sensor_Data\"."
        ) from error
    finally:
        if connection is not None:
            connection.close()


def _fetch_virtual_payloads(
    connection_url: str, anchor_timestamp: datetime
) -> list[object]:
    try:
        with psycopg.connect(
            connection_url,
            connect_timeout=10,
            options="-c default_transaction_read_only=on -c timezone=UTC",
        ) as connection:
            connection.execute("SET statement_timeout = '15s'")
            with connection.cursor() as cursor:
                cursor.execute(
                    sql.SQL("""
                        SELECT payload
                        FROM {}
                        WHERE time::timestamptz >=
                              %s::timestamptz - INTERVAL '1 hour'
                          AND time::timestamptz <= %s::timestamptz
                          AND jsonb_typeof(payload::jsonb) = 'object'
                    """).format(sql.Identifier(SCHEMA, TABLE)),
                    (anchor_timestamp, anchor_timestamp),
                )
                return [row[0] for row in cursor.fetchall()]
    except psycopg.Error as error:
        raise RuntimeError(
            f"Fetching virtual readings failed ({type(error).__name__}); "
            "check MIN_DATABASE_URL and access to the virtual data table."
        ) from error


def _average_payloads(
    payloads: list[object], feature_keys: dict[str, tuple[str, ...]]
) -> dict[str, float | None]:
    readings: dict[str, list[float]] = {feature: [] for feature in FEATURES}
    for payload in payloads:
        normalized = _normalize_payload(payload, feature_keys)
        for feature, value in normalized.items():
            if value is not None:
                readings[feature].append(value)

    return {
        feature: sum(values) / len(values) if values else None
        for feature, values in readings.items()
    }


def _format_average(value: float | None) -> str:
    return "unavailable" if value is None else f"{value:.2f}"


def compare_averages(
    physical: dict[str, float | None],
    virtual: dict[str, float | None],
    physical_timestamp: datetime,
    anchor_timestamp: datetime,
) -> str:
    """Report each virtual mean's percent change from the physical mean."""
    lines = [
        f"Query 2 comparison (one hour ending at {anchor_timestamp.isoformat()})",
        f"Latest physical payload: {physical_timestamp.isoformat()}",
        f"Matched virtual payload within {MATCH_TOLERANCE_MINUTES} minutes: "
        f"{anchor_timestamp.isoformat()}",
        "Percent change = (virtual mean - physical mean) / physical mean * 100",
    ]
    for feature in FEATURES:
        physical_mean = physical[feature]
        virtual_mean = virtual[feature]
        if physical_mean is None or virtual_mean is None:
            change = "unavailable (missing readings)"
        elif physical_mean == 0:
            change = "undefined (physical mean is zero)"
        else:
            percent_change = (virtual_mean - physical_mean) / physical_mean * 100
            change = f"{percent_change:+.2f}%"
        lines.append(
            f"{feature}: physical={_format_average(physical_mean)}, "
            f"virtual={_format_average(virtual_mean)}, change={change}"
        )
    return "\n".join(lines)


def answer() -> str:
    load_dotenv(Path(__file__).resolve().with_name(".env"))
    physical_url = os.getenv("JASON_DATABASE_URL")
    virtual_url = os.getenv("MIN_DATABASE_URL")
    if not physical_url:
        raise RuntimeError("JASON_DATABASE_URL is not set in the .env file.")
    if not virtual_url:
        raise RuntimeError("MIN_DATABASE_URL is not set in the .env file.")

    device_id = os.getenv("DEVICE_ID") or DEFAULT_DEVICE_ID
    physical_timestamp = _fetch_latest_physical_timestamp(
        physical_url, device_id
    )
    if physical_timestamp is None:
        raise RuntimeError("No physical payload was found for this device.")

    anchor_timestamp = _find_nearest_virtual_timestamp(
        virtual_url, physical_timestamp
    )
    if anchor_timestamp is None:
        raise RuntimeError(
            f"No virtual payload was found within "
            f"{MATCH_TOLERANCE_MINUTES} minutes of the latest physical payload."
        )

    physical_payloads = _fetch_physical_payloads(
        physical_url, device_id, anchor_timestamp
    )
    virtual_payloads = _fetch_virtual_payloads(virtual_url, anchor_timestamp)
    physical = _average_payloads(physical_payloads, PHYSICAL_FEATURE_KEYS)
    virtual = _average_payloads(virtual_payloads, FEATURE_KEYS)
    return compare_averages(
        physical, virtual, physical_timestamp, anchor_timestamp
    )


if __name__ == "__main__":
    print(answer())