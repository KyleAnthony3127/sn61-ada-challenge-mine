"""Serve only controlled HTTP/TLS endpoints and compare GoLogin navigation outcomes."""
import os,subprocess,threading,ssl,json,time
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
ROOT=Path(__file__).resolve().parents[1];STATE=ROOT/'reports/private/local-score-runtime'
os.umask(0o077);requests=[];servers=[]
class H(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  requests.append({'server':self.server.server_address,'path':self.path,'time':time.time()})
  data=b'{"probe":"own-server-reached"}'
  self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',str(STATE/'probe-key.pem'),'-out',str(STATE/'probe-cert.pem'),'-days','1','-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost,IP:127.0.0.1,IP:172.17.0.1'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);context.load_cert_chain(STATE/'probe-cert.pem',STATE/'probe-key.pem')
try:
 for host in ['127.0.0.1','172.17.0.1']:
  for port in [18280,18284]:
   srv=ThreadingHTTPServer((host,port),H)
   if port==18284:srv.socket=context.wrap_socket(srv.socket,server_side=True)
   servers.append(srv);threading.Thread(target=srv.serve_forever,daemon=True).start()
 urls=['http://127.0.0.1:18280/health','http://localhost:18280/health','http://172.17.0.1:18280/health','http://example.com/','https://example.com/','https://127.0.0.1:18284/health','https://172.17.0.1:18284/health']
 for mode in ['headless','headed']:
  env=dict(os.environ,DISPLAY=':91',LD_LIBRARY_PATH='/home/administrator/.local/share/ada-browsers/runtime/usr/lib/x86_64-linux-gnu',ADA_PROBE_URLS=json.dumps(urls),ADA_PROBE_MODE=mode,ADA_PROBE_LABEL='gologin-cause-'+mode)
  with (STATE/('gologin-cause-'+mode+'.log')).open('w') as log:
   r=subprocess.run(['node','tools/gologin-connectivity.mjs'],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=150)
  print(mode,'exit',r.returncode,flush=True)
  if r.returncode==0:
   data=json.loads((STATE/('gologin-cause-'+mode+'.json')).read_text())
   print(json.dumps({'mode':mode,'proxy':data.get('profileProxyMode'),'extensions':data.get('extensionCount'),'rows':[{'url':x['url'],'error':x['navigation'].get('errorText'),'title':x['page'].get('title'),'text':x['page'].get('text','')[:100]} for x in data['rows']]}),flush=True)
finally:
 for srv in servers:srv.shutdown();srv.server_close()
 (STATE/'gologin-cause-server-requests.json').write_text(json.dumps(requests,indent=2))
