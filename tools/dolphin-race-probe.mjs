import { readFile, writeFile, mkdir, mkdtemp, rm } from 'node:fs/promises';
import { createServer } from 'node:http';
import { spawn } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';
import WebSocket from '/home/administrator/.local/share/ada-browsers/sdk/node_modules/ws/index.js';
// Reuse launch transport with the unmodified official scoring page.
if (process.env.ADA_CHALLENGE_URL) {
  await import('./challenge-visit.mjs');
  process.exit(0);
}
const root = resolve(fileURLToPath(new URL('..', import.meta.url)));
const [kind, endpoint, label, mode = 'headed'] = process.argv.slice(2);
if (!['stock', 'cdp'].includes(kind) || !/^[a-zA-Z0-9_-]+$/.test(label || '')
    || !['headed', 'headless'].includes(mode)) throw Error('Invalid test arguments');
const names = ['headless', 'gologin', 'dolphin_anty', 'ads_power', 'multilogin', 'octo'];
const runNames = ['dolphin_anty'];
const sourceSet = process.env.ADA_SOURCE_SET || 'candidate';
const sourceRoot = {candidate:join(root,'src/commit'),v01:join(root,'versions/v0.1/src/commit'),u15:join(root,'../ada-private-submissions-505/submissions/U15')}[sourceSet];
if (!sourceRoot) throw Error('Invalid source set');
const sources = Object.fromEntries(await Promise.all(names.map(async name =>
  [name, await readFile(join(sourceRoot, `${name}.js`), 'utf8')])));
sources.dolphin_anty=sources.dolphin_anty
 .replace('let count = 0;', 'let count = 0; const events=[];')
 .replace('try { peer?.close(); } catch { /* No remote peer is connected. */ }\n        resolve(complete ? count : null);', `const atFinish=count; setTimeout(()=>{window.__dolphinTrace.push({complete,atFinish,afterGrace:count,events});try{peer?.close();}catch{} resolve(complete?atFinish:null);},200);`)
 .replace('if (event.candidate) count += 1; else finish();', 'events.push({kind:event.candidate?"candidate":"terminal",count,state:peer.iceGatheringState}); if (event.candidate) count += 1; else finish();')
 .replace('if (peer.iceGatheringState === "complete") finish();', 'events.push({kind:"state",count,state:peer.iceGatheringState}); if (peer.iceGatheringState === "complete") finish();')
 .replace('if (await geometricEvidence()) return true;', 'window.__dolphinTrace=[]; const geometry=await geometricEvidence(); window.__dolphinTrace.push({geometry}); if(geometry)return true;');
const hashes = Object.fromEntries(names.map(name =>
  [name, createHash('sha256').update(sources[name]).digest('hex')]));
const prelude = await readFile(join(root, '../ada-detection-challenge/src/ada_challenge/challenge/templates/static/js/user-agent-spoof.js'), 'utf8');
const diagnostics='window.__trials';
const run = `window.__localResults = null; window.__trials=[]; window.__localProgress = {}; (async () => {
 const rows = {}; const initial = {url:location.href,frames:document.querySelectorAll('iframe').length};
 for (const name of ${JSON.stringify(runNames)}) {
  window.__localProgress.active = name; window.__localProgress.active=name; const start=performance.now();
  try { let value; for(let i=0;i<15;i++){value=await window['detect_'+name]();window.__trials.push({trial:i,value,trace:window.__dolphinTrace});}
    rows[name]={type:typeof value,value,ms:Math.round(performance.now()-start)};
  } catch(error) { rows[name]={type:'error',error:String(error.message),ms:Math.round(performance.now()-start)}; }
  window.__localProgress.rows=rows;
 }
 window.__localResults={rows,diagnostic:await (${diagnostics}),cleanup:{url:location.href===initial.url,frames:document.querySelectorAll('iframe').length===initial.frames}};
})();`;
const html = '<!doctype html><html><head><title>Local ADA candidate check</title></head><body>'
  + '<script src="/prelude.js"></script>'
  + names.map(n => `<script src="/${n}.js"></script>`).join('')
  + '<script src="/run.js"></script></body></html>';
const server = createServer((req,res) => {
  const name = req.url.slice(1).replace(/\.js$/, '');
  const content = req.url === '/' ? html : name === 'prelude' ? prelude : name === 'run' ? run : sources[name];
  res.writeHead(content ? 200 : 404, {'Content-Type':req.url==='/'?'text/html':'text/javascript','Cache-Control':'no-store'});
  res.end(content || '');
});
await new Promise(r => server.listen(0, process.env.ADA_LAB_ORIGIN === '172.17.0.1' ? '0.0.0.0' : '127.0.0.1', r));
let processHandle, temporary, ws, target;
let next = 0;
const requests = new Map();
function send(method, params = {}, sessionId) {
  return new Promise((resolve,reject) => {
    const id = ++next;
    const timer=setTimeout(() => {requests.delete(id);reject(Error('CDP timeout: '+method));},10000);
    requests.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params,sessionId}));
  });
}
const pause = ms => new Promise(r=>setTimeout(r,ms));
try {
  let base = endpoint;
  if (kind === 'stock') {
    temporary = await mkdtemp(join(tmpdir(), 'ada-mine-control-'));
    processHandle = spawn(endpoint, ['--no-sandbox','--no-first-run','--remote-debugging-port=0',
      '--disable-field-trial-config',`--user-data-dir=${temporary}`,
      ...(mode==='headless'?['--headless=new']:[]),'about:blank'],
      {stdio:'ignore',env:{...process.env,DISPLAY:':91'}});
    processHandle.on('error',()=>{});
    let port;
    for(let i=0;i<100;i++) {
      try {port=(await readFile(join(temporary,'DevToolsActivePort'),'utf8')).split('\n')[0];break;} catch{}
      if(processHandle.exitCode!==null)throw Error('Browser startup failed');
      await pause(100);
    }
    if(!port)throw Error('Browser CDP unavailable');
    base='http://127.0.0.1:'+port;
  }
  let version;
  if (base.startsWith('ws')) version={webSocketDebuggerUrl:base,Browser:'product'};
  else version=await (await fetch(base+'/json/version',{signal:AbortSignal.timeout(10000)})).json();
  ws=new WebSocket(version.webSocketDebuggerUrl);
  ws.on('message', raw=>{const m=JSON.parse(raw);const pending=requests.get(m.id);if(!pending)return;
    clearTimeout(pending.timer);requests.delete(m.id);
    m.error?pending.reject(Error(m.error.message)):pending.resolve(m.result);});
  await new Promise((r,j)=>{ws.once('open',r);ws.once('error',j);});
  const actual=await send('Browser.getVersion');
  target=(await send('Target.createTarget',{url:'about:blank'})).targetId;
  const session=(await send('Target.attachToTarget',{targetId:target,flatten:true})).sessionId;
  await send('Page.enable',{},session);
  const url=process.env.ADA_DATA_PAGE==='1'
    ? 'data:text/html;charset=utf-8,'+encodeURIComponent('<!doctype html><body><script>'
       +[prelude,...Object.values(sources),run].join('\n').replaceAll('</script','<\\/script')+'</script>')
    : `http://${process.env.ADA_LAB_ORIGIN || "127.0.0.1"}:${server.address().port}/`;
  await send('Page.navigate',{url},session);
  let result;
  for(let i=0;i<180;i++) {
    const response=await send('Runtime.evaluate',{expression:'window.__localResults',returnByValue:true},session);
    if(response.result.value){result=response.result.value;break;}
    await pause(200);
  }
  if(!result) {
    const diagnostic=await send('Runtime.evaluate',{expression:'({ready:document.readyState,progress:window.__localProgress,title:document.title})',returnByValue:true},session);
    console.log(JSON.stringify({label,incomplete:diagnostic.result.value}));
    throw Error('No completed detector observations');
  }
  const record={instrumentedCopy:true,label,sourceSet,mode,modeVerifiedByLaunch:kind==='stock',browser:actual.product,
    checkedAt:new Date().toISOString(),fixture:process.env.ADA_DATA_PAGE==='1'?'data page scripts with official prelude':(process.env.ADA_LAB_ORIGIN||'127.0.0.1')+' HTTP page scripts with official prelude',
    humanVerified:false,hashes,...result};
  await mkdir(join(root,'reports/private'),{recursive:true});
  await writeFile(join(root,'reports/private',label+'.json'),JSON.stringify(record,null,2),{mode:0o600});
  console.log(JSON.stringify({label,sourceSet,mode,browser:actual.product,...result}));
} finally {
  if(target && ws?.readyState===WebSocket.OPEN)await send('Target.closeTarget',{targetId:target}).catch(()=>{});
  ws?.close();for(const p of requests.values()){clearTimeout(p.timer);p.reject(Error('Disconnected'));}
  await new Promise(r=>server.close(r));
  if(processHandle && processHandle.exitCode===null){processHandle.kill('SIGTERM');
    await Promise.race([new Promise(r=>processHandle.once('exit',r)),pause(1500)]);
    if(processHandle.exitCode===null){processHandle.kill('SIGKILL');await new Promise(r=>processHandle.once('exit',r));}}
  if(temporary)await rm(temporary,{recursive:true,force:true});
}
