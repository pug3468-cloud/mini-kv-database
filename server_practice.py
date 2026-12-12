# server.py
#
# A TCP server that sits between clients and the storage layer.
#
# Storage design:
#   - Every SET is appended to the end of data.log as one line: "key,value\n".
#   - An in-memory dict (index) maps each key to the byte offset where its
#     latest record starts in data.log. The index stores offsets, not values.
#   - On startup, the server scans data.log from the beginning to rebuild
#     the index, since memory is lost when the process exits.
#
# Request flow (example):
#   1. Client sends "set job student".
#   2. Server parses the command, appends "job,student\n" to data.log,
#      and records index["job"] = <offset of that line>.
#   3. Client later sends "get job".
#   4. Server looks up the offset in index, seeks to that position in
#      data.log, reads the line, and sends "student" back to the client.


# declare empty dict index for the functions accessing

index={}
cmd_list=("get", "set", "p", "index", "pr")

# functions
def db_set(key, value):
	f_set=open("data.log", "a")
	index[key]=f_set.tell()
	line=key+","+value+"\n"
	f_set.write(line)
	f_set.close()
	return "set success\n"

def db_get(key):
	f_get=open("data.log", "r")
	f_get.seek(index[key])
	line=f_get.readline()
	f_get.close()
	return line[len(key)+1:len(line)-1]

def rebuild_index():
	f=open("data.log", "a")
	f.close()
	f=open("data.log", "r+")
	while True:
		offset=f.tell()
		line=f.readline()
		if line=="":
			break
		if line[-1]!="\n":
			f.truncate(offset)
			break
		key=line[0:line.find(",")]
		index[key]=offset
	f.close()
def compact():
	f_old=open("data.log", "r")
	f_new=open("data.new", "w")
	for key in index:
		f_old.seek(index[key])
		line=f_old.readline()
		index[key]=f_new.tell()
		f_new.write(line)
	f_new.close()
	f_old.close() 
def print_data_clean():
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

def print_data_raw():
	f=open("data.log", "r")
	msg=""
	while True:
		line=f.readline()
		if line=="":
			break
		key=line[:line.find(",")]
		value=line[line.find(",")+1:line.find("\n")]
		msg=msg+key+' : '+value+"\n"
	f.close()
	return msg
def print_index():
	msg=""
	for key in index:
		msg=msg+key+" : "+str(index[key])+"\n"
	return msg

def reset_file():
	f=open("data.log", "w")
	f.close()

# server start up and internet set up

import socket
import os

rebuild_index()

s=socket.socket()
s.bind(("127.0.0.1", 9000))
s.listen()

while True:
	print("wait for new accept\n")
	conn, addr=s.accept()
	
	buffer=""
	line=""
	while True:
		conn.sendall(b"(My DB)>>")
		try:
			raw_data=conn.recv(1024)
		except (ConnectionResetError, ConnectionAbortedError):
			break
		raw_data=raw_data.decode()
		if raw_data=="":
			#go to s.accept
			break
		buffer=buffer+raw_data
		
		while buffer.find("\n")!=-1:
			line=buffer[:buffer.find("\n")]
			
			buffer=buffer[buffer.find("\n")+1:]
			line=line.strip()
			
			if line.lower()=="":
				continue

			if line.lower()=="reset":
				conn.sendall(b"This command will reset all data in the file\n")
				conn.sendall(b"are you sure? [Y/N]\n")
				while True:
					input=conn.recv(10)
					if input.decode().strip().lower()=="y":
						reset_file()
						index={}
						conn.sendall(b"file has been reset\n")
						break
					elif input.decode().strip().lower()=="n":
						break
					else:
						conn.sendall(b"Pls enter [Y/N] to determaine reset\n")
						continue
				continue
			if line.lower()=="key":
				conn.sendall(b"keys:\n{\n")
				msg=""
				for key in index:
					msg=msg+key+"\n"
				conn.sendall(msg.encode())
				conn.sendall(b"}\n")
				continue

			if line.lower()=="index":
				conn.sendall(b"index:\n{\n")
				conn.sendall(print_index().encode())
				conn.sendall(b"}\n")
				continue
		
			if line.lower()=="pr":
				conn.sendall(b"raw file:\n{\n")
				conn.sendall(print_data_raw().encode())
				conn.sendall(b"}\n")	
				continue

			if line.lower()=="p":
				conn.sendall(b"database:\n{\n")
				conn.sendall(print_data_clean().encode())
				conn.sendall(b"}\n")	
				continue

			if line.lower()=="comp":
				compact()
				os.replace("data.new", "data.log")
				conn.sendall(b"index:\n{\n")
				conn.sendall(print_index().encode())
				conn.sendall(b"}\n")
				conn.sendall(b"index offset have been reset\n")
				continue

		
			pos_space=line.find(" ")
			if pos_space==-1:
				if line.lower()=="get":
					msg="command "+'"get" '+'need one parameter for "key"\n'
					conn.sendall(msg.encode())
					continue
				if line.lower()=="set":
					msg="command "+'"set" '+'need two parameter for "key" and "value"\n'
					conn.sendall(msg.encode())
					continue
				msg="invalid command "+'"'+line+'"'+"\n"
				conn.sendall(msg.encode())
				continue
			cmd=line[:pos_space].lower()
		
			line=line[pos_space+1:]
			if cmd in cmd_list:
				if cmd=="get":
					key=line
					if key not in index:
						error_msg="no such key"+" "+'"'+key+'"'+"\n"
						conn.sendall(error_msg.encode())
						continue

					send_key=db_get(key)+"\n"
					conn.sendall(send_key.encode())
					continue

				elif cmd=="set":
					if line.find(" ")==-1:
						msg="command "+'"set" '+'need two parameter for "key" and "value"\n'
						conn.sendall(msg.encode())
						continue
					key=line[:line.find(" ")]
					value=line[line.find(" ")+1:]
					conn.sendall(db_set(key, value).encode())
					continue
				else:
					msg="invalid input "+'"'+line+'"'+"\n"
					conn.sendall(msg.encode())
			else:
				msg="no such command "+'"'+cmd+'"'+"\n"
				conn.sendall(msg.encode())
				continue

	print("client done connect end\n")
	conn.close()	


















