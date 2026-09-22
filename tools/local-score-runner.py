"""Loopback-only official ADA runner adapter. The page submits its own results.
Never synthesize detector payloads or human sessions.
"""
import hmac,json,os,subprocess,threading,uuid
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from score_guard import browser_url
ROOT=Path(__file__).resolve().parents[1]
STATE=ROOT/'reports/private/local-score-runtime'
CONFIG=json.loads((STATE/'connection.json').read_text())
PRODUCTS={'ads-power-local':'adspower','dolphin-anty-local':'dolphin',
          'gologin-local':'gologin','multilogin-local':'multilogin','octo-local':'octo'}
jobs={};lock=threading.Lock();busy=False

def run_job(job,body):
    global busy
    product=PRODUCTS[body['driver_preset']]
    mode='headless' if body['headless'] else 'headed'
    label='official-'+product+'-'+mode+'-'+job[:8]
    jobs[job].update(label=label,product=product,mode=mode)
    env=dict(os.environ,ADA_CHALLENGE_URL=browser_url(product,body['url']),ADA_AB='0',
             ADA_SOURCE_SET='candidate',DISPLAY=':91',
             LD_LIBRARY_PATH='/home/administrator/.local/share/ada-browsers/runtime/usr/lib/x86_64-linux-gnu')
    if product=='gologin':
        cmd=['node','tools/gologin-check.mjs',mode,label,'1' if body['headless'] else '2']
    elif product=='dolphin':cmd=['python3','tools/dolphin-check.py',mode,label]
    else:
        cmd=['python3','tools/product-check.py',product,mode,label]
        if product=='adspower':env['ADA_ADSPOWER_SLOT']='1' if body['headless'] else 'existing'
    try:
        with (STATE/(label+'.log')).open('w') as log:
            result=subprocess.run(cmd,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=210)
        jobs[job].update(status='passed' if result.returncode==0 else 'failed',returncode=result.returncode)
    except Exception as error:
        jobs[job].update(status='error',error=type(error).__name__)
    finally:
        with lock:busy=False
        temporary=STATE/'runner-jobs.tmp'
        temporary.write_text(json.dumps(jobs,indent=2));temporary.replace(STATE/'runner-jobs.json')
        print(json.dumps(jobs[job]),flush=True)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,status,body):
        data=json.dumps(body).encode();self.send_response(status)
        self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)))
        self.end_headers();self.wfile.write(data)
    def authorized(self):
        return hmac.compare_digest(self.headers.get('Authorization',''),'Bearer '+CONFIG['runnerKey'])
    def do_GET(self):
        if not self.authorized():return self.reply(401,{'error':'unauthorized'})
        job=self.path.removeprefix('/api/runs/')
        if not self.path.startswith('/api/runs/') or job not in jobs:return self.reply(404,{'error':'unknown job'})
        self.reply(200,jobs[job])
    def do_POST(self):
        global busy
        if not self.authorized():return self.reply(401,{'error':'unauthorized'})
        if self.path!='/api/runs':return self.reply(404,{'error':'unknown path'})
        try:
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<8192:raise ValueError()
            body=json.loads(self.rfile.read(length));url=urlsplit(body['url']);query=parse_qs(url.query)
            if (body['driver_preset'] not in PRODUCTS or body['bot']!='ada-detect'
                or body['device_type']!='linux' or body['count']!=1 or type(body['headless']) is not bool
                or url.scheme!='http' or url.netloc!='172.17.0.1:18280' or url.path!='/_web'
                or 'session_id' not in query or 'order_number' not in query):raise ValueError()
        except (ValueError,KeyError,TypeError):return self.reply(400,{'error':'invalid run'})
        with lock:
            if busy:return self.reply(429,{'error':'busy'})
            busy=True
        job=uuid.uuid4().hex;jobs[job]={'status':'running'}
        threading.Thread(target=run_job,args=(job,body),daemon=True).start()
        self.reply(200,{'batch_id':job})

if __name__=='__main__':
    os.umask(0o077)
    print('Local ADA runner on 127.0.0.1:18281',flush=True)
    ThreadingHTTPServer(('127.0.0.1',18281),Handler).serve_forever()
