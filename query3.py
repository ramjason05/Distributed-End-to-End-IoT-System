"""Calculate the past-hour Pearson correlation matrix for IoT sensor readings."""
import argparse
import json
import math
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import psycopg
from psycopg import sql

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
PAYLOAD_PREVIEW_LIMIT = 5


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

def fetch_payload_records(
    connection, show_payloads: bool = False
) -> list[dict[str, object]]:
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

    if show_payloads:
        print(f"Object payloads in the past hour: {len(payload_rows)}")
        # Preview only the newest few payloads to keep diagnostic output bounded.
        for index, (timestamp, payload) in enumerate(
            payload_rows[:PAYLOAD_PREVIEW_LIMIT]
        ):
            display_payload = payload
            if isinstance(payload, str):
                display_payload = json.loads(payload)
            print(f"\nRecent payload {index + 1} at {timestamp}:")
            print(json.dumps(display_payload, indent=2, default=str))
            print("Normalized readings:")
            for record in extract_payload_records(timestamp, payload):
                print(f"  {record['key']}: {record['value']}")

    records = []
    for timestamp, payload in payload_rows:
        records.extend(extract_payload_records(timestamp, payload))
    return records

def plot_matrix(matrix: pd.DataFrame) -> None:
    plt.figure(figsize=(12, 10))
    # Color each cell by its correlation and print the value over the color.
    plt.imshow(matrix.to_numpy(dtype=float))
    plt.title("Combined Feature Correlation Matrix")
    plt.xticks(
        range(len(matrix.columns)), matrix.columns, rotation=45, ha="right"
    )
    plt.yticks(range(len(matrix.columns)), matrix.columns)

    for row_index in range(len(matrix.columns)):
        for column_index in range(len(matrix.columns)):
            value = matrix.iloc[row_index, column_index]
            label = "undefined" if pd.isna(value) else f"{value:.2f}"
            color = "white" if pd.notna(value) and value < 0 else "black"
            plt.text(
                column_index,
                row_index,
                label,
                ha="center",
                va="center",
                color=color,
            )

    plt.colorbar()
    plt.tight_layout()
    plt.show()


def get_correlation_result(
    show_payloads: bool = False,
) -> tuple[pd.DataFrame, int]:
    """Fetch and calculate the past-hour correlation matrix."""
    connection_url_path = Path(__file__).resolve().with_name("neondb.txt")
    try:
        connection_url = connection_url_path.read_text(encoding="utf-8").strip()
    except OSError as error:
        raise RuntimeError(
            f"Could not read connection URL from {connection_url_path}."
        ) from error
    if not connection_url:
        raise RuntimeError(f"Connection URL file is empty: {connection_url_path}.")

    try:
        with psycopg.connect(
            connection_url,
            connect_timeout=10,
            options="-c default_transaction_read_only=on -c timezone=UTC",
        ) as connection:
            connection.execute("SET statement_timeout = '15s'")
            records = fetch_payload_records(
                connection, show_payloads=show_payloads
            )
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--show-payloads",
        action="store_true",
        help=f"print up to {PAYLOAD_PREVIEW_LIMIT} recent payloads and normalized readings",
    )
    args = parser.parse_args()

    try:
        matrix, timestamp_count = get_correlation_result(
            show_payloads=args.show_payloads
        )
    except (RuntimeError, ValueError) as error:
        raise SystemExit(str(error)) from error

    print(format_correlation_result(matrix, timestamp_count))
    plot_matrix(matrix)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())