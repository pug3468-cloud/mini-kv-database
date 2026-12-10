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
cmd_list=("get", "set", "p", "index", "pr", "q")

# functions
def db_set(key, value):
	msg="(debug)set "+key+" "+value+"\n"
	return msg
def db_get(key):
	msg="(debug)get "+key+"\n"
	return msg
def rebuild_index():
	return "(debug)test rebuild index\n"
def compact():
	return "(debug)test compact\n"
def print_data_clean():
	return "(debug)test p\n"
def print_data_raw():
	return "(debug)test pr\n"
def print_index():
	return "(debug)test index\n"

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
	print("\nnew client connencted\n")
	
	while True:
		raw_data=conn.recv(1024)
		raw_data=raw_data.decode()
		raw_data=raw_data.strip()
		data=raw_data.lower()
		if data=="q":
			break
		if data=="":
			continue	

		if data=="index":
			conn.sendall(print_index().encode())
			continue
		
		if data=="pr":
			conn.sendall(print_data_raw().encode())
			continue

		if data=="p":
			conn.sendall(print_data_clean().encode())
			continue

		if data=="comp:
			conn.sendall(compact().encode())
			continue
		
		pos_space=data.find(" ")
		if pos_space==-1:
			if data=="get":
				msg="command "+'"get" '+'need one parameter for "key"\n'
				conn.sendall(msg.encode())
				continue
			if data=="set":
				msg="command "+'"set" '+'need two parameter for "key" and "value"\n'
				conn.sendall(msg.encode())
				continue
			msg="invalid command "+'"'+data+'"'+"\n"
			conn.sendall(msg.encode())
			continue
		cmd=data[:pos_space]
		
		line=data[pos_space+1:]
		if cmd in cmd_list:
			if cmd=="get":
				key=line
				conn.sendall(db_get(key).encode())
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
				msg="invalid input "+'"'+raw_data+'"'+"\n"
				conn.sendall(msg.encode())
		else:
			msg="no such command "+'"'+cmd+'"'+"\n"
			conn.sendall(msg.encode())
			continue
	print("client done connect end\n")
	conn.close()	


















