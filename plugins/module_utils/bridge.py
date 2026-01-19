### BEGIN: Imports
import typing as t
import socket, os, sys, msgpack, struct
from ansible.module_utils.common.text.converters import to_text
from rich.pretty import pprint
### END: Imports
### BEGIN: ImportManager
### END: ImportManager

class Bridge:
    __socket: str
    client: socket.socket
    
    def __init__(self, socket_path: str):
        if not os.path.exists(socket_path):
            raise FileNotFoundError(f"Socket not found: {socket_path} — is Ansible Bridge server running?")
        
        self.__socket = socket_path
        self.client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    

    def send(self, msg: t.Any) -> str:
        msg = msgpack.packb(msg)

        try:
            self.client.connect(self.__socket)
            
            len_msg = struct.pack('!I', len(msg))
            msg = len_msg + msg
            
            self.client.sendall(msg)
            
            len_resp = self.client.recv(4)
            if len(len_resp) != 4:
                raise ValueError("Incomplete length prefix received.")
            
            len_resp = struct.unpack('!I', len_resp)[0]
            resp = b""
            while len(resp) < len_resp:
                chunk = self.client.recv(len_resp - len(resp))
                if not chunk:
                    raise ValueError("Incomplete response received.")
                resp += chunk
            
            resp = msgpack.unpackb(resp, raw=False)
            return resp
        
        finally:
            self.client.close()

