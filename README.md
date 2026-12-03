# Distributed-End-to-End-IoT-System
# Local TCP client/server test

`client1.py` and `server1.py` use Python's standard-library TCP sockets; no
packages or broker credentials are needed for this test.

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
   The client should receive a confirmation from the server. Enter `n` when
   prompted to close the client; press `Ctrl+C` in the server terminal to stop
   it.

This confirms local TCP connectivity and request/response handling only. The
three IoT analytics queries are placeholders and are not implemented. The
separate `gateway.py` MQTT integration requires broker configuration and is
not exercised by this smoke test.