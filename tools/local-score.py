"""Run an unchanged official ADA API with the existing miner image and real runner.
Optional --chrome-controls uses explicitly labeled agent-launched ordinary Chrome.
No external submission or similarity check.
"""
import hashlib,json,os,re,secrets,shlex,subprocess,sys,threading,time,urllib.request,fcntl,shutil
from score_guard import require_free_ports, score_validity
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];STATE=ROOT/'reports/private/local-score-runtime'
ORIGIN='http://172.17.0.1:18280';os.umask(0o077)
run_lock=(STATE/'run.lock').open('a')
try:fcntl.flock(run_lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:raise SystemExit('Another local scoring run is active')
containers=[];runner=None;controls=None;loopback=None
report={'startedAt':datetime.now(timezone.utc).isoformat(),'officialSubmission':False,
 'officialSimilarity':None,'challengeCommit':json.loads((STATE/'source-manifest.json').read_text())['commit'],
 'configuration':{'platform':'Linux','headedPerProduct':1,'headlessPerProduct':1,'humanCount':3,
 'humanTimeoutSec':900,'shuffleRuns':False,'env':'LOCAL'},'complete':False}
def docker(*args,timeout=120):
 r=subprocess.run(['sg','docker','-c',shlex.join(['docker',*args])],capture_output=True,text=True,timeout=timeout)
 if r.returncode:raise RuntimeError('Docker '+args[0]+' failed: '+r.stderr[-1000:])
 return r.stdout.strip()
def request(origin,path,body=None,key=None,timeout=10):
 headers={'Content-Type':'application/json'}
 if key:headers['X-API-Key']=key
 req=urllib.request.Request(origin+path,data=None if body is None else json.dumps(body).encode(),headers=headers)
 with urllib.request.urlopen(req,timeout=timeout) as r:return json.load(r)
def ready(origin):
 for _ in range(100):
  try:request(origin,'/health');return
  except Exception:time.sleep(.3)
 raise RuntimeError('HTTP health did not become ready')
def save():
 (ROOT/'reports/local-score-result.json').write_text(json.dumps(report,indent=2)+'\n')
try:
 history=STATE/'history'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
 history.mkdir(parents=True)
 for name in ['local-score-result.json']:
  path=ROOT/'reports'/name
  if path.exists():shutil.copy2(path,history/name)
 for name in ['challenge.log','runner-jobs.json','chrome-controls.json']:
  path=STATE/name
  if path.exists():shutil.copy2(path,history/name)
 require_free_ports()
 (STATE/'runner-jobs.json').write_text('{}')
 (STATE/'challenge.log').write_text('')
 keys={'challengeKey':secrets.token_hex(24),'runnerKey':secrets.token_hex(24)}
 (STATE/'connection.json').write_text(json.dumps(keys))
 frameworks=[{'name':n,'preset':p,'weight':1.0} for n,p in [
 ('gologin','gologin-local'),('dolphin_anty','dolphin-anty-local'),('ads_power','ads-power-local'),
 ('multilogin','multilogin-local'),('octo','octo-local')]]
 settings={'ENV':'LOCAL','ADA_CHALLENGE_API_KEY':keys['challengeKey'],
 'ADA_CHALLENGE_BOT_RUNNER_API_KEY':keys['runnerKey'],
 'ADA_CHALLENGE_BOT_RUNNER_SERVERS':json.dumps([{'url':'http://127.0.0.1:18281','device_type':'linux'}]),
 'ADA_CHALLENGE_BOT_RUNNER_PUBLIC_BASE_URL':ORIGIN,'ADA_CHALLENGE_BOT_RUNNER_BOT':'ada-detect',
 'ADA_CHALLENGE_BOT_RUNNER_SHUFFLE_RUNS':'false','ADA_CHALLENGE_BOT_RUNNER_RUN_POLL_INTERVAL_SEC':'1',
 'ADA_CHALLENGE_FRAMEWORK_IMAGES':json.dumps(frameworks),'ADA_CHALLENGE_HUMAN_COUNT':'3',
 'ADA_CHALLENGE_HUMAN_TIMEOUT':'900','ADA_API_PORT':'18280','ADA_API_LOGS_DIR':'/tmp/ada-score-logs'}
 envfile=STATE/'challenge.env';envfile.write_text(''.join(k+'='+v+'\n' for k,v in settings.items()))
 log=(STATE/'runner.log').open('w')
 runner=subprocess.Popen(['python3','tools/local-score-runner.py'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
 time.sleep(.4)
 if runner.poll() is not None:raise RuntimeError('Runner failed to start')
 challenge=docker('run','-d','--network=host','--cap-drop=ALL','--security-opt=no-new-privileges',
  '--memory=2g','--cpus=2','--env-file',str(envfile),'--label=ada.local-score.review=true',
  'ada-local-challenge:3.0.4-review');containers.append(challenge)
 (STATE/'challenge-container.txt').write_text(challenge)
 ready(ORIGIN)
 loopback=subprocess.Popen(['python3','tools/local-score-loopback.py'],cwd=ROOT,stdout=(STATE/'loopback.log').open('w'),stderr=subprocess.STDOUT)
 ready('http://localhost:18280')
 if loopback.poll() is not None:raise RuntimeError('Loopback forwarder did not start')
 # The random API key proves that localhost reaches this run's server.
 assert request('http://localhost:18280','/results',key=keys['challengeKey'])==request(ORIGIN,'/results',key=keys['challengeKey'])
 report['browserPreflight']=[]
 for mode,slot in [('headed','2'),('headless','1')]:
  label='preflight-'+mode
  env=dict(os.environ,DISPLAY=':91',LD_LIBRARY_PATH='/home/administrator/.local/share/ada-browsers/runtime/usr/lib/x86_64-linux-gnu',ADA_CHALLENGE_URL='http://localhost:18280/_web?order_number=0&session_id=REPLACE_WITH_LOCAL_SESSION',ADA_PREFLIGHT_ONLY='1',ADA_AB='0',ADA_SOURCE_SET='candidate')
  with (STATE/(label+'.log')).open('w') as log:
   checked=subprocess.run(['node','tools/gologin-check.mjs',mode,label,slot],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=210)
  if checked.returncode:raise RuntimeError('GoLogin '+mode+' browser connectivity preflight failed; scoring not started')
  proof=json.loads((STATE/(label+'-candidate.json')).read_text())
  assert proof['preflight']['passed'] and proof['preflightOnly']
  report['browserPreflight'].append({'mode':mode,**proof['preflight']})
  print('BROWSER PREFLIGHT PASSED '+mode,flush=True)
 report['gologinPageOrigin']='http://localhost:18280'
 report['routingChange']='Loopback TCP forwarder, official HTTP bytes unmodified'
 print('Official challenge healthy; starting miner container',flush=True)
 miner=docker('run','-d','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges',
  '--memory=256m','--cpus=1','--publish=127.0.0.1::10002','--label=ada.local-score.review=true',
  'ada-challenge-mine:0.2');containers.append(miner)
 minerOrigin='http://'+docker('port',miner,'10002/tcp');ready(minerOrigin)
 task=request(ORIGIN,'/task');output=request(minerOrigin,'/solve',task)
 hashes={f['file_name']:hashlib.sha256(f['content'].encode()).hexdigest() for f in output['commit_files']}
 assert hashes==json.loads((ROOT/'candidate.json').read_text())['files']
 report['submissionHashes']=hashes
 report['minerImageId']=json.loads(docker('image','inspect','ada-challenge-mine:0.2'))[0]['Id']
 report['challengeImageId']=json.loads(docker('image','inspect','ada-local-challenge:3.0.4-review'))[0]['Id']
 (STATE/'submitted-output.json').write_text(json.dumps(output))
 # Assert actual loaded settings rather than assuming the environment overrides worked.
 code='from api.config import config; import json; c=config.challenge; print(json.dumps({"humanCount":c.human_count,"humanTimeout":c.human_timeout,"shuffle":c.bot_runner.shuffle_runs,"counts":c.bot_runner.run_counts.model_dump(),"frameworks":[f.name for f in c.framework_images]}))'
 effective=json.loads(docker('exec',challenge,'python','-c',code).splitlines()[-1])
 assert effective['humanCount']==3 and effective['humanTimeout']==900 and not effective['shuffle']
 report['effectiveConfiguration']=effective
 print('Submission hashes matched. Scoring '+str(effective),flush=True);save()
 def score():
  try:report['scoreResponse']=request(ORIGIN,'/score',output,keys['challengeKey'],timeout=3600)
  except Exception as e:report['scoreError']=type(e).__name__+': '+str(e)
 scoring=threading.Thread(target=score,daemon=True);scoring.start();last=None;humans=set()
 if '--chrome-controls' in sys.argv:
  controls=subprocess.Popen(['python3','tools/local-score-chrome-controls.py'],cwd=ROOT,stdout=(STATE/'chrome-controls.log').open('w'),stderr=subprocess.STDOUT)
 while scoring.is_alive():
  if runner.poll() is not None or loopback.poll() is not None:
   report['infrastructureError']='Runner or loopback forwarder stopped during scoring'
   break
  jobs=json.loads((STATE/'runner-jobs.json').read_text())
  if any(j.get('status') in ['failed','error'] for j in jobs.values()):
   report['infrastructureError']='Browser launch, navigation, payload delivery, or cleanup failed; score invalid'
   break
  try:
   results=request(ORIGIN,'/results',key=keys['challengeKey']);report['results']=results
   compact=json.dumps(results,sort_keys=True)
   if compact!=last:
    print('RESULTS '+compact,flush=True);last=compact;save()
   logs=docker('logs',challenge)
   (STATE/'challenge.log').write_text(logs)
   for url in re.findall(r'Please visit endpoint (http://\S+) to complete human',logs):
    if url not in humans:
     humans.add(url)
     print('HUMAN_URL '+url.replace('172.17.0.1','localhost'),flush=True)
  except Exception as error:print('Monitor:',type(error).__name__,flush=True)
  scoring.join(timeout=3)
 report['results']=request(ORIGIN,'/results',key=keys['challengeKey'])
 report['telemetry']=request(ORIGIN,'/telemetry')
 report['scoringCycleCompleted']='scoreResponse' in report
 report['complete']=all(str(i) in report['results'] for i in range(13)) and 'scoreResponse' in report
 report['coverage']={'scheduledDriverRuns':10,'observedDriverRuns':sum(v.get('expected_framework')!='human' for v in report['results'].values() if isinstance(v,dict)), 'scheduledChromeControls':3,'observedChromeControls':sum(v.get('expected_framework')=='human' for v in report['results'].values() if isinstance(v,dict))}
 report['humanOperated']=False if controls else None
 report['scoreValid']=score_validity(report,json.loads((STATE/'runner-jobs.json').read_text()))
 report['usableScore']=report.get('scoreResponse') if report['scoreValid'] else None
 print('SCORE_RESPONSE '+json.dumps(report.get('scoreResponse')),flush=True)
 print('FINAL_RESULTS '+json.dumps(report['results']),flush=True)
 save()
except Exception as error:
 report['error']=str(error);print('FAILED '+str(error),flush=True)
finally:
 if containers:
  try:(STATE/'challenge.log').write_text(docker('logs',containers[0]))
  except Exception:pass
 for c in reversed(containers):
  try:docker('rm','--force',c)
  except Exception:pass
 if controls and controls.poll() is None:
  controls.terminate()
  try:controls.wait(timeout=10)
  except subprocess.TimeoutExpired:controls.kill();controls.wait()
 if loopback:
  loopback.terminate()
  try:loopback.wait(timeout=10)
  except subprocess.TimeoutExpired:loopback.kill();loopback.wait()
 if runner:
  runner.terminate()
  try:runner.wait(timeout=10)
  except subprocess.TimeoutExpired:runner.kill();runner.wait()
 report.setdefault('scoreValid',False)
 report.setdefault('usableScore',None)
 report['finishedAt']=datetime.now(timezone.utc).isoformat()
 report['testContainersRemoved']=True;save()
 if report.get('scoreValid'):
  (ROOT/'reports/local-score-last-valid.json').write_text(json.dumps(report,indent=2)+'\n')

if not report.get('scoreValid'):raise SystemExit(1)
