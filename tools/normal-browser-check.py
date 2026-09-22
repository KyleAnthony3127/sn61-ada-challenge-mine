"""Non-CDP ordinary-browser control test; no claim of human interaction or official score."""
import hashlib,json,os,signal,subprocess,tempfile,threading,time
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
BASE=Path('/home/administrator/.local/share/ada-browsers')
NAMES=['gologin','dolphin_anty','ads_power','multilogin','octo','headless']
SOURCES={n:(ROOT/'src/commit'/f'{n}.js').read_bytes() for n in NAMES}
PRELUDE=(ROOT.parent/'ada-detection-challenge/src/ada_challenge/challenge/templates/static/js/user-agent-spoof.js').read_bytes()
received={}
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  path=self.path.split('?')[0]
  if path=='/':
   run='''(async()=>{ const post=async row=>{await fetch('/result',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(row)})};
   await post({event:'loaded',secure:isSecureContext});
   for(const name of NAMES){await post({event:'start',name}); const started=performance.now();
   try {const value=await window['detect_'+name]();await post({event:'result',name,value,type:typeof value,ms:Math.round(performance.now()-started)});}
   catch(e){await post({event:'result',name,type:'error',error:String(e),ms:Math.round(performance.now()-started)});}}
   await post({event:'done'});document.title='Done';})().catch(e=>{document.title='Failed';});'''.replace('NAMES',json.dumps(NAMES))
   body=('<!doctype html><html><head><title>Browser control</title></head><body><script src="/prelude.js"></script>'+''.join(f'<script src="/{n}.js"></script>' for n in NAMES)+'<script>'+run+'</script></body></html>').encode()
   ctype='text/html'
  elif path=='/prelude.js':body=PRELUDE;ctype='text/javascript'
  elif path[1:-3] in SOURCES and path.endswith('.js'):body=SOURCES[path[1:-3]];ctype='text/javascript'
  else:self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type',ctype);self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
 def do_POST(self):
  try:
   row=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
   received.setdefault('events',[]).append(row)
   self.send_response(200);self.end_headers();self.wfile.write(b'OK')
  except Exception:self.send_error(400)
def main():
 browsers={'edge':BASE/'stock-edge-153/extracted/opt/microsoft/msedge/msedge','firefox':BASE/'stock-firefox/firefox/firefox'}
 env=dict(os.environ,DISPLAY=':91',LD_LIBRARY_PATH=str(BASE/'runtime/usr/lib/x86_64-linux-gnu'))
 versions={name:subprocess.run([str(exe),'--version'],env=env,capture_output=True,text=True,timeout=15).stdout.strip() for name,exe in browsers.items()}
 report={'checkedAt':datetime.now(timezone.utc).isoformat(),'platform':'Linux','headedDisplay':'Xvfb :91','humanOperated':False,'remoteDebugging':False,'perRunDeadlineSeconds':45,'repetitionsPerCombination':3,'officialScore':None,'fixture':'loopback HTTP, unmodified official user-agent prelude, unmodified candidate JS; products then mode','hashes':{n:hashlib.sha256(src).hexdigest() for n,src in SOURCES.items()},'runs':[]}
 output=ROOT/'reports/normal-browser-check.json'
 for name,exe in browsers.items():
  for mode in ['headed','headless']:
   for repeat in range(1,4):
    received.clear();server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    with tempfile.TemporaryDirectory(prefix='ada-normal-'+name+'-') as profile:
     url=f'http://127.0.0.1:{server.server_port}/'
     if name=='edge':args=[str(exe),'--no-sandbox','--no-first-run','--no-default-browser-check','--user-data-dir='+profile]+(['--headless=new'] if mode=='headless' else [])+[url]
     else:args=[str(exe),'--no-remote','--profile',profile]+(['--headless'] if mode=='headless' else [])+[url]
     log=ROOT/'reports/private'/f'normal-{name}-{mode}-{repeat}.log';log.parent.mkdir(exist_ok=True)
     with log.open('w') as out:
      process=subprocess.Popen(args,stdout=out,stderr=out,env=env,start_new_session=True)
      deadline=time.monotonic()+45
      try:
       while time.monotonic()<deadline and process.poll() is None:
        if any(x.get('event')=='done' for x in received.get('events',[])):break
        time.sleep(.2)
       events=list(received.get('events',[]));rows={e['name']:e for e in events if e.get('event')=='result'}
       record={'browser':name,'version':versions[name],'mode':mode,'repeat':repeat,'completed':any(e.get('event')=='done' for e in events),'rows':rows,'events':events,'exitCodeBeforeCleanup':process.poll()}
       record['incompleteReason']=None if record['completed'] else ('browser exited' if record['exitCodeBeforeCleanup'] is not None else '45-second observation deadline exceeded')
       record['productFalsePositives']=[n for n in NAMES[:-1] if rows.get(n,{}).get('value') is True]
       record['allProductsNegative']=all(rows.get(n,{}).get('value') is False for n in NAMES[:-1])
       record['modeCorrect']=rows.get('headless',{}).get('value') is (mode=='headless') if rows.get('headless',{}).get('type')=='boolean' else None
       record['modeStatus']='classified' if record['modeCorrect'] is not None else 'unsupported' if 'unsupported' in rows.get('headless',{}).get('error','') else 'incomplete'
       record['allChecksPassed']=record['allProductsNegative'] and record['modeCorrect'] is True
       record['detectorsSucceeded']=len(rows)==6 and all(x.get('type')=='boolean' for x in rows.values())
       report['runs'].append(record);output.write_text(json.dumps(report,indent=2))
       print(json.dumps({k:v for k,v in record.items() if k!='events'}),flush=True)
      finally:
       try:os.killpg(process.pid,signal.SIGTERM)
       except ProcessLookupError:pass
       try:process.wait(timeout=4)
       except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait()
       server.shutdown();server.server_close()
 if {n:hashlib.sha256((ROOT/'src/commit'/f'{n}.js').read_bytes()).hexdigest() for n in NAMES}!=report['hashes']:raise RuntimeError('Candidate changed during test')
if __name__=='__main__':main()
