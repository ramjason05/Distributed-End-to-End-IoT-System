"""Calculate the past-hour Pearson correlation matrix for IoT sensor readings."""
import json
import math
import os
from pathlib import Path

import pandas as pd
import psycopg
from psycopg import sql
from dotenv import load_dotenv

SCHEMA = "public"
TABLE = "assignment7table_virtual"
# Map the sensor names stored in payloads to the features shown in the matrix.
FEATURE_KEYS = {
    "Light": ("Photoresistor",),
    "Humidity": ("DHT11 - Humidity Sensor",),
    "Temperature": (
        "mlx90614 - temp_sensor",
        "mlx90614 - temp_sensor 1 7a083444-f199-4997-bdce-4cd80d41093c",
        "mlx90614 - temp_sensor 1 84a9522b-6948-4725-a212-ca22d28e32dd",
    ),
}
FEATURE_NAMES = tuple(FEATURE_KEYS)


def _number(value: object) -> float | None:
    # Booleans are numeric in Python, but are not valid sensor measurements.
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def extract_payload_records(timestamp: object, payload: object) -> list[dict[str, object]]:
    """Convert one payload into time/key/value records, using zero for missing data."""
    if isinstance(payload, str):
        payload = json.loads(payload)
    if not isinstance(payload, dict):
        payload = {}

    # Average available sensors for each feature; missing or invalid readings become 0.
    records = []
    for key, source_keys in FEATURE_KEYS.items():
        values = [
            number
            for source_key in source_keys
            if (number := _number(payload.get(source_key))) is not None
        ]
        value = sum(values) / len(values) if values else 0.0
        records.append({"time": timestamp, "key": key, "value": value})
    return records


def calculate_correlation_matrix(
    records: list[dict[str, object]],
) -> pd.DataFrame:
    """Average duplicate time/key readings, pivot, then calculate Pearson correlations."""
    if not records:
        raise ValueError(
            "No payload records were found in the past hour."
        )

    data = pd.DataFrame(records, columns=("time", "key", "value"))
    # Combine repeated measurements before pivoting to one row per timestamp.
    averaged = data.groupby(["time", "key"], as_index=False)["value"].mean()
    observations = (
        averaged.pivot(index="time", columns="key", values="value")
        .reindex(columns=FEATURE_NAMES)
        .fillna(0.0)
    )
    observations.columns.name = None
    if len(observations) < 2:
        raise ValueError(
            "At least two distinct timestamps from the past hour are required."
        )
    return observations.corr()

def fetch_payload_records(connection) -> list[dict[str, object]]:
    qualified_table = sql.Identifier(SCHEMA, TABLE)
    with connection.cursor() as cursor:
        # Restrict the read to recent JSON objects at the database.
        cursor.execute(
            sql.SQL("""
                SELECT time, payload
                FROM {}
                WHERE time >= CURRENT_TIMESTAMP - INTERVAL '1 hour'
                  AND jsonb_typeof(payload::jsonb) = 'object'
                ORDER BY time DESC
            """).format(qualified_table)
        )
        payload_rows = cursor.fetchall()

    records = []
    for timestamp, payload in payload_rows:
        records.extend(extract_payload_records(timestamp, payload))
    return records

def get_correlation_result() -> tuple[pd.DataFrame, int]:
    """Fetch and calculate the past-hour correlation matrix."""
    load_dotenv(Path(__file__).resolve().with_name(".env"))
    connection_url = os.getenv("MIN_DATABASE_URL")
    if not connection_url:
        raise RuntimeError("MIN_DATABASE_URL is not set. Add it to the .env file beside query3.py.")

    try:
        with psycopg.connect(
            connection_url,
            connect_timeout=10,
            options="-c default_transaction_read_only=on -c timezone=UTC",
        ) as connection:
            connection.execute("SET statement_timeout = '15s'")
            records = fetch_payload_records(connection)
    except psycopg.Error as error:
        raise RuntimeError(
            f"Correlation query failed ({type(error).__name__}). "
            "Check the connection URL, database access, and table format."
        ) from error

    matrix = calculate_correlation_matrix(records)
    timestamp_count = len({record["time"] for record in records})
    return matrix, timestamp_count


def format_correlation_result(
    matrix: pd.DataFrame, timestamp_count: int
) -> str:
    """Format the query output for a command-line or TCP client."""
    return (
        f"Distinct timestamps in the past hour: {timestamp_count}\n"
        "Pearson correlation matrix:\n"
        f"{matrix.to_string(float_format=lambda value: f'{value:.3f}')}"
    )


def main() -> int:
    try:
        matrix, timestamp_count = get_correlation_result()
    except (RuntimeError, ValueError) as error:
        raise SystemExit(str(error)) from error

    print(format_correlation_result(matrix, timestamp_count))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())