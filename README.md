# Distributed-End-to-End-IoT-System
# Local TCP client/server test

`client1.py` and `server1.py` use Python's standard-library TCP sockets.
Query `1` needs the PostgreSQL driver and a local `.env` file; query `3` uses
the database dependencies described below. Query `2` is not implemented yet.

1. Open a terminal in this project folder and start the server:

   ```powershell
   python server1.py
   ```

2. Enter an unused port, for example `5000`, and leave the server running.
3. Open a second terminal in the same folder and start the client:

   ```powershell
   python client1.py
   ```

4. Enter `127.0.0.1` and the same port, then choose query `1` or `3`. The
   server returns the query result to the client. Enter `n` when prompted to
   close the client; press `Ctrl+C` in the server terminal to stop it.

Install the query dependencies:

```powershell
python -m pip install psycopg2-binary python-dotenv "psycopg[binary]" matplotlib pandas
```

Create a private `.env` file beside the Python files and put each database URL
under its corresponding variable name. Do not commit or share this file:

```text
URL_1="your-query-1-postgresql-connection-url"
URL_2="your-query-3-postgresql-connection-url"
DEVICE_ID=your-device-id
```

Query `1` reads `URL_1` and uses `public."Sensor_Data"`; `DEVICE_ID` is
optional and has a default. Query `3` reads `URL_2`. The client receives its
matrix as text, without opening a plot. To run query `3` standalone and display
its heatmap:

```powershell
python query3.py
```

To inspect up to five recent payloads and their normalized readings, run:

```powershell
python query3.py --show-payloads
```

It reads `URL_2` from `.env` and opens a heatmap of the Pearson correlations
for light, humidity, and temperature.
For each payload in the past hour, it averages the available temperature
sensors, uses zero when a feature is missing, and averages duplicate readings
with the same timestamp and feature. At least two distinct timestamps are
required. The separate `gateway.py` MQTT integration requires broker
configuration and is not exercised by this smoke test.