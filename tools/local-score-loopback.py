"""Byte-for-byte loopback TCP forwarding to the same official ADA server.
GoLogin accepts the hostname localhost while rejecting numeric IP URL hosts.
"""
import selectors,socket,socketserver
class Handler(socketserver.BaseRequestHandler):
 def handle(self):
  try:
   with socket.create_connection(('172.17.0.1',18280),timeout=10) as upstream,selectors.DefaultSelector() as selector:
    upstream.settimeout(10);self.request.settimeout(10)
    selector.register(self.request,selectors.EVENT_READ,upstream)
    selector.register(upstream,selectors.EVENT_READ,self.request)
    while True:
     events=selector.select(30)
     if not events:return
     for event,_ in events:
      data=event.fileobj.recv(65536)
      if not data:return
      event.data.sendall(data)
  except (OSError,TimeoutError):return
class Server(socketserver.ThreadingTCPServer):
 allow_reuse_address=True
 daemon_threads=True
if __name__=='__main__':
 with Server(('127.0.0.1',18280),Handler) as server:
  print('127.0.0.1:18280 forwards unchanged bytes to 172.17.0.1:18280',flush=True)
  server.serve_forever()
