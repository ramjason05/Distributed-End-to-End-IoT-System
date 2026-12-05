# Distributed-End-to-End-IoT-System
# Local TCP client/server test

`client1.py` and `server1.py` use Python's standard-library TCP sockets.
Queries `1` and `2` need no extra packages or broker credentials; query `3`
uses the database dependencies described below.

1. Open a terminal in this project folder and start the server:

   ```powershell
   python server1.py
   ```

2. Enter an unused port, for example `5000`, and leave the server running.
3. Open a second terminal in the same folder and start the client:

   ```powershell
   python client1.py
   ```

4. Enter `127.0.0.1` and the same port, then choose query `3`. The server
   returns the past-hour Pearson correlation matrix to the client. Query `1`
   and `2` still return placeholders. Enter `n` when prompted to close the
   client; press `Ctrl+C` in the server terminal to stop it.

Query `3` requires the query dependencies and a valid Neon connection URL in
`neondb.txt` beside `query3.py`. Install the dependencies before starting the
server:

```powershell
python -m pip install "psycopg[binary]" matplotlib pandas
```

The client returns the matrix as text without opening a plot. To run the
standalone query 3 analysis and display its heatmap:

```powershell
python query3.py
```

To inspect up to five recent payloads and their normalized readings, run:

```powershell
python query3.py --show-payloads
```

It reads the Neon connection URL from `neondb.txt` beside `query3.py` and opens
a heatmap of the Pearson correlations for light, humidity, and temperature.
For each payload in the past hour, it averages the available temperature
sensors, uses zero when a feature is missing, and averages duplicate readings
with the same timestamp and feature. At least two distinct timestamps are
required. The separate `gateway.py` MQTT integration requires broker
configuration and is not exercised by this smoke test.