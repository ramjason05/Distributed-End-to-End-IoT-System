import socket # for DNS and socket operations


#the host name trying to be resolved
""""
hostName = "jason.dcs.qmul.ac.us" 
try: 
    ip = socket.gethostbyname(hostName)
    print(f"{hostName} has the IP : { ip}")
except socket.gaierror as e:
    print(f"Error occured during lookup: {e}")
"""

def main():
    while True:
        port = int(input("Enter the port number to listen on: \n"))
        try: #if breaks, try getting rid of the try statement
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(("0.0.0.0", port)) #bind the socket to the address and port
                s.listen(5) #listen for incoming connections,
                print(f"Listening on port {port}")
                while True:
                    con, addr = s.accept() #accept the connection and returs the connection + IP address
                    with con:
                        print(f"connected by : {addr}")
                        while True:
                            data = con.recv(1024)
                            if not data: break
                            text = int(data.decode()) #decodes the message
                            if text == 1:
                                    pass
                            elif text == 2:
                                    pass
                            elif text ==3:
                                    pass
                            print(f"Received from client: {text}")
                            con.sendall(text.encode())
                
        except socket.error as e:
             print(f"Socket Error at: {e}")
        

if __name__ == "__main__":
    main()


