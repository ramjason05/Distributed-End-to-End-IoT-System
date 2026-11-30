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
        hostname = input("Enter the IP addreess of the serveer:  \n")
        ipaddress.ip_address(hostname) # validates the IP address
        port = int(input("Enter the port number of the server: \n"))
    except ValueError as e:
        print(f"Invalid Input: {e}")
        return 
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s: # AF_INET: Ipv4, SOCK_STREAM: TCP, socket type
            s.connect((hostname, port)) #connect to the server using hostmame and port
            while True:
                    message = str(input("Enter the message to send the server: \n"))
                    s.sendall(message.encode()) #sends the message to the server in bytes, b"
                    data = s.recv(1024) # receives the data from server in 1024 bytes
                    print(f"Received from server: {repr(data.decode())}") #decodes the message recieved
                    if input("Do you want to send another message? (y/n)") == 'n':
                            break
    except OSError as e:
        print(f"Could not connect to {hostname}: {port}  = {e}")


if __name__ == "__main__":
    main()
