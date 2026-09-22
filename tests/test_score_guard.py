"""Regression and injected network failures for local scoring safeguards."""
import importlib.util,json,os,socket,subprocess,sys,threading,unittest,urllib.request
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from score_guard import browser_url,require_free_ports,score_validity
spec=importlib.util.spec_from_file_location('loopback',ROOT/'tools/local-score-loopback.py')
loopback=importlib.util.module_from_spec(spec);spec.loader.exec_module(loopback)
class Guards(unittest.TestCase):
 def test_gologin_hostname_and_session_preserved(self):
  url='http://172.17.0.1:18280/_web?order_number=3&session_id=a_b-123'
  self.assertEqual(browser_url('gologin',url),'http://localhost:18280/_web?order_number=3&session_id=a_b-123')
  self.assertEqual(browser_url('octo',url),url)
 def test_unsafe_route_rejected(self):
  for url in ['http://172.17.0.1:18280.evil/_web','http://user@172.17.0.1:18280/_web','https://172.17.0.1:18280/_web','http://172.17.0.1:18280/else','http://172.17.0.1:18280/_web#fragment']:
   with self.subTest(url=url),self.assertRaises(ValueError):browser_url('gologin',url)
 def test_direct_gologin_numeric_url_refused(self):
  r=subprocess.run(['node','tools/gologin-check.mjs','headed','rejected-route'],cwd=ROOT,
   env=dict(os.environ,ADA_CHALLENGE_URL='http://172.17.0.1:18280/_web?session_id=test'),capture_output=True,text=True,timeout=15)
  self.assertNotEqual(r.returncode,0);self.assertIn('GoLogin scoring requires localhost',r.stderr)
 def fixture(self):
  report={'scoreResponse':1.0,'results':{str(i):{'expected_framework':'human' if i>=10 else 'product','detected':True} for i in range(13)}}
  jobs={str(i):{'status':'passed'} for i in range(10)}
  return report,jobs
 def test_complete_score_accepted(self):
  r,j=self.fixture();self.assertTrue(score_validity(r,j))
 def test_failed_transport_never_accepted_as_score(self):
  r,j=self.fixture();j['0']['status']='failed';r['scoreResponse']=.8
  self.assertFalse(score_validity(r,j))
 def test_missing_control_rejects_apparent_perfect_score(self):
  r,j=self.fixture();del r['results']['12'];self.assertFalse(score_validity(r,j))
 def test_dead_forwarder_invalidates_score(self):
  r,j=self.fixture();r['infrastructureError']='forwarder died';self.assertFalse(score_validity(r,j))
 def test_real_detector_gate_failure_retains_zero_score(self):
  r={'scoreResponse':0.0,'results':{'0':{'expected_framework':'gologin','headless_failed':True}}}
  self.assertTrue(score_validity(r,{'job':{'status':'passed'}}))
 def test_port_conflict_fails_closed(self):
  with socket.socket() as s:
   s.bind(('127.0.0.1',18281));s.listen()
   with self.assertRaisesRegex(RuntimeError,'port occupied'):require_free_ports()
 def test_tcp_forwarding_and_upstream_failure(self):
  class H(BaseHTTPRequestHandler):
   def log_message(self,*args):pass
   def do_POST(self):
    body=self.rfile.read(int(self.headers['Content-Length']))
    self.send_response(200);self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
  upstream=ThreadingHTTPServer(('172.17.0.1',18280),H)
  proxy=loopback.Server(('127.0.0.1',0),loopback.Handler)
  threading.Thread(target=upstream.serve_forever,daemon=True).start();threading.Thread(target=proxy.serve_forever,daemon=True).start()
  url='http://127.0.0.1:'+str(proxy.server_address[1])+'/payload'
  body=b'{"proof":"unchanged bytes", "unicode":"\xe2\x9c\x93"}'
  try:
   with urllib.request.urlopen(urllib.request.Request(url,data=body),timeout=3) as res:self.assertEqual(res.read(),body)
   upstream.shutdown();upstream.server_close()
   with self.assertRaises(Exception):urllib.request.urlopen(urllib.request.Request(url,data=body),timeout=3)
  finally:
   upstream.server_close();proxy.shutdown();proxy.server_close()
if __name__=='__main__':unittest.main(verbosity=2)
