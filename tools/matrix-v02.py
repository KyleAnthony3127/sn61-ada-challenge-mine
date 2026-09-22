"""Paired native tests, serial to avoid timing contamination. Preserves complete private logs."""
import os,subprocess,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE=Path('/home/administrator/.local/share/ada-browsers')
os.umask(0o077)
env=dict(os.environ,LD_LIBRARY_PATH=str(BASE/'runtime/usr/lib/x86_64-linux-gnu'),ADA_AB='1')
cases=[]
for product in ['adspower','multilogin','octo']:
 for mode in ['headed','headless']:
  extra={}
  if product=='multilogin':extra['ADA_LAB_ORIGIN']='172.17.0.1'
  if product=='adspower':extra['ADA_ADSPOWER_SLOT']='1' if mode=='headless' else 'existing'
  label=f'v02f-{product}-{mode}'
  cases.append((label,['python3','tools/product-check.py',product,mode,label],extra))
for slot in ['1','2']:
 label='v02f-adspower-slot'+slot+'-headed'
 cases.append((label,['python3','tools/product-check.py','adspower','headed',label],{'ADA_ADSPOWER_SLOT':slot}))
for mode,slot in [('headed','2'),('headless','1')]:
 label='v02f-gologin-'+mode
 cases.append((label,['node','tools/gologin-check.mjs',mode,label,slot],{'ADA_DATA_PAGE':'1'}))
for mode in ['headed','headless']:
 label='v02f-dolphin-'+mode
 cases.append((label,['python3','tools/dolphin-check.py',mode,label],{}))
for version in ['150.0.7871.47','152.0.7977.43','153']:
 for mode in ['headed','headless']:
  for source in ['u15','candidate']:
   label='v02f-chrome'+version.split('.')[0]+'-'+mode+'-'+source
   cases.append((label,['node','tools/browser-check.mjs','stock',str(BASE/('stock-chrome-'+version)/'chrome-linux64/chrome'),label,mode],{'ADA_SOURCE_SET':source}))
results=[]
for label,cmd,extra in cases:
 print('START',label,flush=True)
 try:
  result=subprocess.run(cmd,cwd=ROOT,env=dict(env,**extra),capture_output=True,text=True,timeout=220)
  (ROOT/'reports/private'/('matrix-'+label+'.log')).write_text(result.stdout+'\n'+result.stderr)
  rows=[]
  for line in result.stdout.splitlines():
   try:record=json.loads(line)
   except (json.JSONDecodeError,TypeError):continue
   if isinstance(record,dict) and 'rows' in record:
    summary={'label':record['label'],'mode':record['mode'],'positive':[k for k,v in record['rows'].items() if v.get('value') is True],
     'errors':[k for k,v in record['rows'].items() if v.get('type')=='error'],'cleanup':record['cleanup']}
    rows.append(summary);print(json.dumps(summary),flush=True)
  results.append({'case':label,'returncode':result.returncode,'rows':rows})
  if result.returncode:print('FAILED',label,'see private log',flush=True)
 except subprocess.TimeoutExpired:
  results.append({'case':label,'returncode':'timeout','rows':[]});print('TIMEOUT',label,flush=True)
 (ROOT/'reports/matrix-v02.json').write_text(json.dumps(results,indent=2)+'\n')
print('FINISHED',len(results),'cases;',sum(r['returncode']!=0 for r in results),'runner failures',flush=True)
