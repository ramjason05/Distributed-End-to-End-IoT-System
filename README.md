# Distributed-End-to-End-IoT-System
# Local TCP client/server test

`client1.py` and `server1.py` use Python's standard-library TCP sockets.
Queries `1`, `2`, and `3` use the local `.env` file and their database
dependencies described below.

1. Open a terminal in this project folder and start the server:

   ```powershell
   python server1.py
   ```

2. Enter an unused port, for example `5000`, and leave the server running.
3. Open a second terminal in the same folder and start the client:

   ```powershell
   python client1.py
   ```

4. Enter `127.0.0.1` and the same port, then choose query `1`, `2`, or `3`.
   Query `2` finds the latest physical reading, matches the nearest virtual
   reading within five minutes, and compares averages from the hour ending at
   that matched timestamp. Enter `n` when prompted to close the client; press
   `Ctrl+C` in the server terminal to stop it.

From the project directory, install the Python dependencies with:

```powershell
python -m pip install -r requirements.txt
```

Create a private `.env` file beside the Python files and put each database URL
under its corresponding variable name. Do not commit or share this file:

```text
JASON_DATABASE_URL="your-query-1-postgresql-connection-url"
MIN_DATABASE_URL="your-query-3-postgresql-connection-url"
DEVICE_ID=your-device-id
```

Query `1` reads `JASON_DATABASE_URL` and uses `public."Sensor_Data"`;
`DEVICE_ID` is optional and has a default. Query `3` reads
`MIN_DATABASE_URL`. Query `2` connects to both URLs, anchors its one-hour
window at the matched virtual timestamp, normalizes humidity, light, and
temperature readings, and compares their means using the physical mean as the
percentage-change baseline. The client receives query `3`'s matrix as text,
without opening a plot. To run query `3` standalone and display its heatmap:

```powershell
python query3.py
```

To inspect up to five recent payloads and their normalized readings, run:

```powershell
python query3.py --show-payloads
```

It reads `MIN_DATABASE_URL` from `.env` and opens a heatmap of the Pearson
correlations for light, humidity, and temperature.
For each payload in the past hour, it averages the available temperature
sensors, uses zero when a feature is missing, and averages duplicate readings
with the same timestamp and feature. At least two distinct timestamps are
required. The separate `gateway.py` MQTT integration requires broker
configuration and is not exercised by this smoke test.