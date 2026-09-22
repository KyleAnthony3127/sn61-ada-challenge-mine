"""Trace in-memory copies only; this diagnostic is not an unmodified submission test."""
import importlib.util,json,os,signal,subprocess,tempfile,threading,time
from pathlib import Path
spec=importlib.util.spec_from_file_location('control',Path(__file__).with_name('normal-browser-check.py'))
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
c.NAMES=['gologin','headless']
trace="fetch('/result',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({event:'trace',point:POINT})}).catch(()=>{});"
g=c.SOURCES['gologin'].decode().replace('if (timeZoneContract()) return true;', 'const tz=timeZoneContract();'+trace.replace('POINT',"{timeZone:tz}")+'if(tz)return true;').replace('const phase = await phaseContract();','const phase = await phaseContract();'+trace.replace('POINT','{phase}'))
h=c.SOURCES['headless'].decode().replace('timeline.push(data);','timeline.push(data);'+trace.replace('POINT','{modeMessage:data}')).replace('try { print(); port.postMessage("return"); }','try { port.postMessage("before-call"); print(); port.postMessage("return"); }')
c.SOURCES={'gologin':g.encode(),'headless':h.encode()}
report={'instrumentedCopies':True,'candidateFilesModified':False,'runs':[]}
for browser,exe in [('firefox',c.BASE/'stock-firefox/firefox/firefox')]:
 for mode in ['headed','headless']:
  c.received.clear();s=c.ThreadingHTTPServer(('127.0.0.1',0),c.Handler);threading.Thread(target=s.serve_forever,daemon=True).start()
  with tempfile.TemporaryDirectory(prefix='ada-firefox-trace-') as profile:
   args=[str(exe),'--no-remote','--profile',profile]+(['--headless'] if mode=='headless' else [])+[f'http://127.0.0.1:{s.server_port}/']
   p=subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True,env=dict(os.environ,DISPLAY=':91',LD_LIBRARY_PATH=str(c.BASE/'runtime/usr/lib/x86_64-linux-gnu')))
   try:
    end=time.monotonic()+20
    while time.monotonic()<end and p.poll() is None:
     if any(e.get('event')=='done' for e in c.received.get('events',[])):break
     time.sleep(.2)
    row={'browser':browser,'mode':mode,'events':list(c.received.get('events',[]))};report['runs'].append(row);print(json.dumps(row),flush=True)
   finally:
    try:os.killpg(p.pid,signal.SIGTERM)
    except ProcessLookupError:pass
    try:p.wait(timeout=4)
    except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
    s.shutdown();s.server_close()
(c.ROOT/'reports/normal-browser-diagnostic.json').write_text(json.dumps(report,indent=2))
