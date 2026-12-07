import socket
import os

index={}
cmd_list=["get", "set"]

def db_set(key, value):
	f_set=open("data.log", "a")
	index[key]=f_set.tell()
	line=key+","+value+"\n"
	f_set.write(line)
	f_set.close()

def db_get(key):
	f_get=open("data.log", "r")
	f_get.seek(index[key])
	line=f_get.readline()
	f_get.close()
	return line[len(key)+1:len(line)-1]

def rebuild_index():
	f=open("data.log", "r")
	while True:
		offset=f.tell()
		line=f.readline()
		if line=="":
			break
		key=line[0:line.find(",")]
		index[key]=offset

def print_data():
	f=open("data.log", "r")
	msg=""
	for key in index:
		f.seek(index[key])
		line=f.readline()
		key=line[:line.find(",")]
		value=line[line.find(",")+1:line.find("\n")]
		msg=msg+key+" : "+value+"\n"
		
	f.close()
	return msg
	
def reset_data():
	f=open("data.log", "w")
	f.close()


def compact():
	#open "data.log" move necessary line into  "data.new" from scratch ("data.new" offset=0)
	#after that, replace "data.log" with "data.vew" this ensure that the new "data.log" is cleaned
	#also we can use "data.new" for the next time compaction
	f_old=open("data.log", "r")
	f_new=open("data.new", "w")
	for key in index:
		f_old.seek(index[key])
		line=f_old.readline()
		index[key]=f_new.tell()
		f_new.write(line)
	f_new.close()
	f_old.close() 
	
def show_index():
	msg=""
	for key in index:
		msg=msg+key+" : "+str(index[key])+"\n"
	return msg

s=socket.socket()
s.bind(("127.0.0.1", 9000))
s.listen()


rebuild_index()
print(print_data())

while True:
	conn, addr=s.accept()

	buffer=b""
	while True:
		try:
			data=conn.recv(1024)
		except (ConnectionResetError, ConnectionAbortedError):
			break
		if data==b"":
			break
		buffer=buffer+data
		while True:
			pos=buffer.find(b"\n")
			if pos==-1:
				break
				
			line=buffer[:pos+1]
			buffer=buffer[pos+1:]
			line=line.decode()
			line=line.strip()
			
			if line.lower()=="index":
				conn.sendall(b"index:\n{\n")
				conn.sendall(show_index().encode())
				conn.sendall(b"}\n")
				continue
			if line.lower()=="comp":
				compact()
				os.replace("data.new", "data.log")
				conn.sendall(b"index:\n{\n")
				conn.sendall(show_index().encode())
				conn.sendall(b"}\n")
				conn.sendall(b"index offset have been reset\n")
				continue

			if line.lower()=="p":
				conn.sendall(b"database:\n{\n")
				conn.sendall(print_data().encode())
				conn.sendall(b"}\n")	
				continue
			if line.lower()=="reset":
				reset_data()
				index={}
				conn.sendall(b"database and index table have been reset\n")
				continue
			if line.lower()=="key":
				conn.sendall(b"keys:\n{\n")
				msg=""
				for key in index:
					msg=msg+key+"\n"
				conn.sendall(msg.encode())
				conn.sendall(b"}\n")
				continue
			p_space=line.find(" ")
			if p_space==-1:
				error_msg="invalid command\n"
				conn.sendall(error_msg.encode())
				continue
			cmd=line[:p_space]
			line=line[p_space+1:]

			cmd=cmd.lower()
			if cmd not in cmd_list:
				error_msg="no such command"+'"'+cmd+'"'+"\n"
				conn.sendall(error_msg.encode())
				continue
						
			elif cmd=="get":
				key=line
				if key not in index:
					error_msg="no such key"+" "+'"'+key+'"'+"\n"
					conn.sendall(error_msg.encode())
					continue

				send_key=db_get(key)+"\n"
				conn.sendall(send_key.encode())
				continue

			elif cmd=="set":
				pos=line.find(" ")
				if pos==-1:
					error_msg="set command doesn't allow empty value\n"
					conn.sendall(error_msg.encode())
					continue
				key=line[:pos]
				value=line[pos+1:]
			
				db_set(key, value)
				msg=key+' "'+value+'" '+"has been set\n"
				conn.sendall(msg.encode())
			
			
		
	conn.close()
	

