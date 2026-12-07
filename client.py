import socket
import time

s=socket.socket()
s.connect(("127.0.0.1", 9000))

s.sendall(b"set na")
s.sendall(b"me jack \n")

data=s.recv(1024)

print(data.decode())
s.close()
print("client end")