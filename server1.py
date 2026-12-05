import socket
import threading

import psycopg2

import query1


def _wait_for_quit(stop_requested: threading.Event) -> None:
    try:
        import msvcrt
    except ImportError:
        msvcrt = None

    if msvcrt is not None:
        while not stop_requested.is_set():
            if msvcrt.kbhit() and msvcrt.getwch().lower() == "q":
                stop_requested.set()
                return
            stop_requested.wait(0.1)
        return

    while not stop_requested.is_set():
        try:
            command = input()
        except EOFError:
            stop_requested.set()
            return
        if command.strip().lower() == "q":
            stop_requested.set()
            return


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
            s.bind(("0.0.0.0", port))
            s.listen(5)
            s.settimeout(0.5)
            print(f"Listening on 0.0.0.0:{port}")
            print("Press q in this terminal to stop the server.")
            stop_requested = threading.Event()
            threading.Thread(
                target=_wait_for_quit,
                args=(stop_requested,),
                daemon=True,
            ).start()
            while not stop_requested.is_set():
                # Accept one client, then handle its requests until it disconnects.
                try:
                    con, addr = s.accept()
                except socket.timeout:
                    continue
                with con:
                    con.settimeout(0.5)
                    print(f"Connected by: {addr}")
                    while not stop_requested.is_set():
                        try:
                            data = con.recv(1024)
                        except socket.timeout:
                            continue
                        if not data:
                            break
                        # The client sends each menu choice as a small text message.
                        query = data.decode().strip()
                        print(f"Received from client: {query}")
                        if query == "1":
                            try:
                                response = query1.answer()
                            except RuntimeError as error:
                                response = f"Query 1 failed: {error}"
                            except psycopg2.Error as error:
                                error_type = type(error).__name__
                                sqlstate = error.pgcode or "unavailable"
                                print(
                                    "[server] Query 1 database error: "
                                    f"{error_type}; SQLSTATE {sqlstate}"
                                )
                                response = (
                                    f"Query 1 database error ({error_type}; "
                                    f"SQLSTATE {sqlstate}). Check that "
                                    "JASON_DATABASE_URL points to a database "
                                    "with public.\"Sensor_Data\" and SELECT access."
                                )
                        elif query == "2":
                            try:
                                from query2 import answer

                                response = answer()
                            except (RuntimeError, ValueError) as error:
                                response = f"Query 2 failed: {error}"
                            except ModuleNotFoundError as error:
                                response = (
                                    "Query 2 is unavailable because a required "
                                    f"dependency is missing: {error.name}."
                                )
                        elif query == "3":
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
                        else:
                            response = "Unsupported query; choose 1, 2, or 3."
                        # Send the response so the client can verify the round trip.
                        if stop_requested.is_set():
                            break
                        con.sendall(response.encode())
            print("Server stopped.")
    except OSError as e:
        print(f"Socket error: {e}")
        

if __name__ == "__main__":
    main()


