"""Test only a new empty Dolphin profile; never alter existing profiles."""
import importlib.util,json,os,subprocess,sys,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('transport',ROOT.parent/'ada-detection-challenge/dev/ada-gates/run-headed-product.py')
transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
cfg=transport.read_config();os.umask(0o077)
mode,label=sys.argv[1:]
if mode not in ('headed','headless'):raise SystemExit('Invalid mode')
base='https://dolphin-anty-api.com'
headers={'Authorization':'Bearer '+cfg['DOLPHIN_API_TOKEN'],'Content-Type':'application/json'}
def call(url,body=None,method=None,local=False):
 req=urllib.request.Request(url,data=json.dumps(body).encode() if body is not None else None,
  headers={'Content-Type':'application/json'} if local else headers,method=method)
 try:
  with urllib.request.urlopen(req,timeout=60) as res:return res.status,json.load(res)
 except urllib.error.HTTPError as error:
  payload=json.load(error)
  raise RuntimeError('Dolphin API status '+str(error.code)+'; fields '+','.join(payload)) from None
profile=None;started=False
try:
 _,data=call(base+'/fingerprints/useragent?browser_type=anty&browser_version=153&platform=linux')
 ua=data.get('data') or data.get('value') or data.get('useragent')
 if isinstance(ua,dict):ua=ua.get('useragent') or ua.get('value')
 if not isinstance(ua,str):raise RuntimeError('Unsupported useragent response schema')
 payload={'name':'ADA disposable local conformance '+label,'platform':'linux','browserType':'anty',
  'mainWebsite':'','useragent':{'mode':'manual','value':ua},'webrtc':{'mode':'altered','ipAddress':None},
  'canvas':{'mode':'real'},'webgl':{'mode':'real'},'webglInfo':{'mode':'real'},
  'timezone':{'mode':'auto','value':None},'locale':{'mode':'auto','value':None},
  'cpu':{'mode':'real'},'memory':{'mode':'real'},'screen':{'mode':'real'},
  'args':['--no-sandbox'],'startupUrls':[]}
 _,created=call(base+'/browser_profiles',payload)
 profile=created.get('browserProfileId') or created.get('data',{}).get('id')
 if not profile:raise RuntimeError('No disposable profile ID')
 (ROOT/'reports/private/dolphin-disposable-active.json').write_text(json.dumps({'id':profile,'label':label}))
 _,auth=call('http://127.0.0.1:3001/v1.0/auth/login-with-token',{'token':cfg['DOLPHIN_API_TOKEN']},local=True)
 if not auth.get('success'):raise RuntimeError('Dolphin local authentication failed')
 _,data=call(f'http://127.0.0.1:3001/v1.0/browser_profiles/{profile}/start?automation=1&headless={int(mode=="headless")}',local=True)
 port=data.get('automation',{}).get('port')
 if not port:raise RuntimeError('Disposable profile did not return automation port')
 started=True
 for source_set in (['candidate'] if os.environ.get('ADA_CHALLENGE_URL') else ['u15','candidate']):
  res=subprocess.run(['node',str(ROOT/'tools/browser-check.mjs'),'cdp','http://127.0.0.1:'+str(port),
   label+'-'+source_set,mode],env=dict(os.environ,ADA_SOURCE_SET=source_set),timeout=90)
  if res.returncode:raise RuntimeError('Page test failed')
finally:
 if profile:
  if started:call(f'http://127.0.0.1:3001/v1.0/browser_profiles/{profile}/stop',local=True)
  status,_=call(base+'/browser_profiles/'+str(profile),method='DELETE')
  print('Dolphin disposable cleanup status',status)
  (ROOT/'reports/private/dolphin-disposable-active.json').unlink(missing_ok=True)
