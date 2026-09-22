"""Visit scheduled human slots in ordinary headed Chrome without CDP.
These are agent-launched controls, never represented as human-operated sessions.
"""
import json,os,re,subprocess,tempfile,time,urllib.request,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];STATE=ROOT/'reports/private/local-score-runtime'
keys=json.loads((STATE/'connection.json').read_text());rows=[];seen=set()
versions=['150.0.7871.47','152.0.7977.43','153']
try:
 for version in versions:
  deadline=time.monotonic()+900;url=None
  while time.monotonic()<deadline:
   log=(STATE/'challenge.log').read_text()
   for match in re.findall(r'Please visit endpoint (http://\S+) to complete human',log):
    if match not in seen:url=match;break
   if url:break
   time.sleep(1)
  if not url:raise RuntimeError('No next scheduled Chrome control slot')
  seen.add(url);order=int(re.search(r'order_number=(\d+)',url).group(1))
  profile=tempfile.mkdtemp(prefix='ada-normal-chrome-')
  executable=Path('/home/administrator/.local/share/ada-browsers')/('stock-chrome-'+version)/'chrome-linux64/chrome'
  row={'version':version,'scheduledSlot':order,'humanOperated':False,'CDP':False,
       'headed':True,'freshProfile':True,'result':None}
  try:
   process=subprocess.Popen([str(executable),'--no-sandbox','--no-first-run',
      '--no-default-browser-check','--user-data-dir='+profile,url],
      stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
      env=dict(os.environ,DISPLAY=':91',LD_LIBRARY_PATH='/home/administrator/.local/share/ada-browsers/runtime/usr/lib/x86_64-linux-gnu'))
   for _ in range(90):
    req=urllib.request.Request('http://172.17.0.1:18280/results',headers={'X-API-Key':keys['challengeKey']})
    with urllib.request.urlopen(req,timeout=5) as res:d=json.load(res)
    if str(order) in d:row['result']=d[str(order)];break
    if process.poll() is not None:raise RuntimeError('Chrome exited before result')
    time.sleep(1)
   if row['result'] is None:raise RuntimeError('No real Chrome page result')
  finally:
   if 'process' in locals() and process.poll() is None:
    process.terminate()
    try:process.wait(timeout=5)
    except subprocess.TimeoutExpired:process.kill();process.wait()
   shutil.rmtree(profile,ignore_errors=True)
   rows.append(row)
   (STATE/'chrome-controls.json').write_text(json.dumps(rows,indent=2))
  print(json.dumps(row),flush=True)
except Exception as error:
 print('Chrome controls incomplete:',type(error).__name__,str(error),flush=True)
 raise
