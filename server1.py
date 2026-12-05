import socket # for DNS and socket operations
import query1 # take the answer() function from query1

#the host name trying to be resolved
""""
activate venv = .\.venv\Scripts\Activate.ps1
hostName = "jason.dcs.qmul.ac.us" 
try: 
    ip = socket.gethostbyname(hostName)
    print(f"{hostName} has the IP : { ip}")
except socket.gaierror as e:
    print(f"Error occured during lookup: {e}")
"""

def main():
    # Read the local TCP port that the client will connect to.
    try:
        port = int(input("Enter the port number to listen on: \n"))
    except ValueError as e:
        print(f"Invalid port: {e}")
        return

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            # Bind to loopback so this test server accepts local connections only.
            s.bind(("0.0.0.0", port))
            s.listen(5)
            print(f"Listening on 0.0.0.0:{port}")
            while True:
                # Accept one client, then handle its requests until it disconnects.
                con, addr = s.accept()
                with con:
                    print(f"Connected by: {addr}")
                    while True:
                        data = con.recv(1024)
                        if not data:
                            break
                        # The client sends each menu choice as a small text message.
                        query = data.decode().strip()
                        print(f"Received from client: {query}")
                        if query == "3":
                            try:
                                from query3 import (
                                    format_correlation_result,
                                    get_correlation_result,
                                )

                                matrix, timestamp_count = get_correlation_result()
                                response = format_correlation_result(
                                    matrix, timestamp_count
                                )
                            except (RuntimeError, ValueError) as error:
                                response = f"Query 3 failed: {error}"
                            except ModuleNotFoundError as error:
                                response = (
                                    "Query 3 is unavailable because a required "
                                    f"dependency is missing: {error.name}."
                                )
                        elif query in ("1", "2"):
                            response = (
                                f"Query {query} received; analytics are not "
                                "implemented yet."
                            )
                        else:
                            response = "Unsupported query; choose 1, 2, or 3."
                        # Reply with a confirmation; the IoT analytics are placeholders.
                        if query == "1":
                            try:
                                response = query1.answer()
                            except Exception as e:
                                response = f"Query 1 failed: {e}"
                        elif query in ("2", "3"):
                            response = f"Query {query} received; analytics are not implemented yet."
                        # Send the response so the client can verify the round trip.
                        con.sendall(response.encode())
    except OSError as e:
        print(f"Socket error: {e}")
        

if __name__ == "__main__":
    main()


