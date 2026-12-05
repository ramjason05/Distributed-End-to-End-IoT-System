"""

Echo client that communicates to server using TCP sockets

AF_INET: Ipv4 = Pair: (host, port)
    host: string of hostnane ot IP address
    port: int

"""



import socket 
import ipaddress # validation and manipulation


def main():
    try:
        hostname = input("Enter the IP address of the server (use 127.0.0.1 locally):\n")
        ipaddress.ip_address(hostname) # validates the IP address
        port = int(input("Enter the port number of the server: "))
    except ValueError as e:
        print(f"Invalid Input: {e}")
        return 
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s: # AF_INET: Ipv4, SOCK_STREAM: TCP, socket type
            s.connect((hostname, port)) #connect to the server using hostmame and port
            while True:
                    print("\nPlease choose from the following options: \n"
                                   "\t1. What is Jason's average IoT device readings in the past minute, hour, and day?\n"
                                   "\t2. What the difference between a physical device and a virtual device readings in humidity, light and temperature?\n"
                                   "\t3. What is the correlations  between Light usage, moisture levels, and temperature levels in the past hour?\n")
                    try:
                        message = int(input("What question would you like to ask?: "))
                    except ValueError as e:
                         print(f"Sorry that query of {e} cannot be processed, please try a supported query.")
                         continue
                    if message not in (1, 2, 3):
                         print(f"{message} is an invalid query choice. Please choose query 1, 2, or 3.\n")
                         continue
                    s.sendall(str(message).encode())
                    data = s.recv(1024) # receives the data from server in 1024 bytes
                    if not data:
                         print("The server closed the connection.")
                         break
                    print(f"Received from server:\n\n{data.decode()}")
                    while True:
                        again = input(
                            "\nDo you want to send another message? (y/n)"
                        ).strip().lower()
                        if again in ("y", "n"):
                            break
                        print("Please enter 'y' or 'n'.")
                    if again == "n":
                        break
    except OSError as e:
        print(f"Could not connect to {hostname}: {port}  = {e}")


if __name__ == "__main__":
    main()
