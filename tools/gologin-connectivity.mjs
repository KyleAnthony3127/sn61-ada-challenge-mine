import {GoLogin} from '/home/administrator/.local/share/ada-browsers/sdk/node_modules/gologin/src/gologin.js';
import WebSocket from '/home/administrator/.local/share/ada-browsers/sdk/node_modules/ws/index.js';
import {readFile,writeFile} from 'node:fs/promises';
import {join} from 'node:path';
const cfg=Object.fromEntries((await readFile(new URL('../../ada-detection-challenge/.env',import.meta.url),'utf8')).split('\n').filter(l=>l.includes('=')&&!l.startsWith('#')).map(l=>{let i=l.indexOf('=');return[l.slice(0,i),l.slice(i+1)];}));
const profiles=JSON.parse(await readFile('/home/administrator/.local/share/ada-browsers/state/gologin-profiles.json','utf8')).filter(p=>p.os==='lin');
const gl=new GoLogin({token:cfg.GOLOGIN_API_TOKEN,profile_id:profiles[0].id,extra_params:['--no-sandbox',...(process.env.ADA_PROBE_MODE==='headed'?[]:['--headless=new']),'--enable-logging=stderr'],uploadCookiesToServer:false,writeCookiesFromServer:false});
const report={checkedAt:new Date().toISOString(),rows:[],licenseMessages:[]};
let ws,target,next=0,started=false;const pending=new Map();
const pause=ms=>new Promise(r=>setTimeout(r,ms));
function send(method,params={},sessionId){return new Promise((resolve,reject)=>{const id=++next;let timer=setTimeout(()=>{pending.delete(id);reject(Error('CDP timeout'));},10000);pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params,sessionId}));});}
try{
 const p=await gl.getProfile();report.securedOrbitaVersion=p.securedOrbitaVersion;report.mode=process.env.ADA_PROBE_MODE||'headless';report.profileProxyMode=p.proxy?.mode;report.extensionCount=(p.chromeExtensions||[]).length+(p.userChromeExtensions||[]).length;
 await gl.createStartup();
 const before=JSON.parse(await readFile(join(gl.tmpdir,'gologin_profile_'+profiles[0].id,'orbita.config'),'utf8'));
 report.orbitaConfig={profileTokenPresent:!!before.gologin?.profile_token,apiDomain:before.gologin?.api_domain};
 const s=await gl.spawnBrowser();started=true;gl.setActive(true);
 gl.processSpawned.stderr.on('data',raw=>{for(let line of raw.toString().split('\n'))if(/License|license|GOLOGIN|secure_auth|jwt_validator/.test(line))report.licenseMessages.push(line.replace(/[A-Za-z0-9_-]{35,}/g,'[redacted]'));});
 ws=new WebSocket(s.wsUrl);ws.on('message',raw=>{let m=JSON.parse(raw),p=pending.get(m.id);if(p){clearTimeout(p.timer);pending.delete(m.id);m.error?p.reject(Error(m.error.message)):p.resolve(m.result);}});
 await new Promise((r,j)=>{ws.once('open',r);ws.once('error',j);});
 target=(await send('Target.createTarget',{url:'about:blank'})).targetId;
 const session=(await send('Target.attachToTarget',{targetId:target,flatten:true})).sessionId;
 await send('Page.enable',{},session);
 for(let url of (process.env.ADA_PROBE_URLS?JSON.parse(process.env.ADA_PROBE_URLS):['http://172.17.0.1:18280/health','https://example.com/','http://172.17.0.1:18280/health'])){
  const nav=await send('Page.navigate',{url},session);await pause(2500);
  const r=await send('Runtime.evaluate',{expression:'({title:document.title,text:document.body?.innerText?.slice(0,500)})',returnByValue:true},session);
  report.rows.push({url,navigation:nav,page:r.result.value});
 }
 console.log(JSON.stringify(report));
}finally{
 await writeFile(new URL('../reports/private/local-score-runtime/'+(process.env.ADA_PROBE_LABEL||'gologin-connectivity')+'.json',import.meta.url),JSON.stringify(report,null,2),{mode:0o600});
 if(target&&ws?.readyState===WebSocket.OPEN)await send('Target.closeTarget',{targetId:target}).catch(()=>{});
 ws?.close();gl.killBrowser();if(started)await gl.stopLocal({posting:false});
}
