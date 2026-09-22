// Observe the unmodified official page. Never inject detector results or replace APIs.
import WebSocket from '/home/administrator/.local/share/ada-browsers/sdk/node_modules/ws/index.js';
import {writeFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
const [kind,endpoint,label,mode]=process.argv.slice(2);
const url=new URL(process.env.ADA_CHALLENGE_URL);
if(kind!=='cdp'||!/^[-\w]+$/.test(label)||!['http://172.17.0.1:18280','http://localhost:18280'].includes(url.origin)
   ||url.pathname!=='/_web'||!url.searchParams.has('session_id'))throw Error('Invalid local scoring visit');
const destination=new URL('../reports/private/local-score-runtime/',import.meta.url);
const record={label,mode,origin:url.origin,startedAt:new Date().toISOString(),page:'official ADA 3.0.4',
  instrumentation:'CDP navigation and network observation; no script injection',requests:[],failures:[]};
let ws,target,next=0,payloadRequest,taskResponse;
const pending=new Map();
function call(method,params={},sessionId){return new Promise((resolve,reject)=>{
 const id=++next;const timer=setTimeout(()=>{pending.delete(id);reject(Error('CDP timeout '+method));},10000);
 pending.set(id,{resolve,reject,timer});ws.send(JSON.stringify({id,method,params,sessionId}));
});}
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
try{
 const endpointUrl=endpoint.startsWith('ws')?endpoint:
  (await(await fetch(endpoint+'/json/version',{signal:AbortSignal.timeout(10000)})).json()).webSocketDebuggerUrl;
 ws=new WebSocket(endpointUrl);
 ws.on('message',raw=>{
  const m=JSON.parse(raw);const p=pending.get(m.id);
  if(p){clearTimeout(p.timer);pending.delete(m.id);m.error?p.reject(Error(m.error.message)):p.resolve(m.result);return;}
  if(m.method==='Network.requestWillBeSent'){
   const r=m.params.request;const path=new URL(r.url).pathname;
   record.requests.push({path,method:r.method});
   if(path==='/_payload'&&r.method==='POST'){
    payloadRequest=m.params.requestId;
    if(r.postData){const {session_id,...body}=JSON.parse(r.postData);record.payload=body;}
   }
  }
  if(m.method==='Network.responseReceived'&&m.params.response.url===url.origin+'/task')
   taskResponse={id:m.params.requestId,status:m.params.response.status};
  if(m.method==='Network.responseReceived'&&m.params.requestId===payloadRequest)
   record.payloadHttpStatus=m.params.response.status;
  if(m.method==='Network.loadingFailed')record.failures.push({error:m.params.errorText,type:m.params.type});
 });
 await new Promise((r,j)=>{ws.once('open',r);ws.once('error',j);});
 record.browser=(await call('Browser.getVersion')).product;
 target=(await call('Target.createTarget',{url:'about:blank'})).targetId;
 const session=(await call('Target.attachToTarget',{targetId:target,flatten:true})).sessionId;
 await call('Page.enable',{},session);await call('Network.enable',{},session);
 const probe=await call('Page.navigate',{url:url.origin+'/task'},session);
 if(probe.errorText)throw Error('Browser preflight navigation failed: '+probe.errorText);
 let task;
 for(let i=0;i<100;i++){
  if(taskResponse?.status===200){
   try{const body=await call('Network.getResponseBody',{requestId:taskResponse.id},session);
    task=JSON.parse(body.base64Encoded?Buffer.from(body.body,'base64').toString():body.body);
    if(typeof task.random_val==='string')break;
   }catch{}
  }
  await sleep(100);
 }
 if(typeof task?.random_val!=='string')throw Error('Browser preflight did not receive official task JSON');
 record.preflight={passed:true,httpStatus:taskResponse.status,origin:url.origin};
 if(process.env.ADA_PREFLIGHT_ONLY==='1'){
  record.completed=true;record.preflightOnly=true;
  console.log(JSON.stringify({label,mode,preflight:record.preflight}));
 }else{
 record.navigation=await call('Page.navigate',{url:url.href},session);
 if(record.navigation.errorText)throw Error('Scoring navigation failed: '+record.navigation.errorText);
 for(let i=0;i<350&&!record.payloadHttpStatus;i++)await sleep(200);
 record.completed=record.payloadHttpStatus===200;
 if(!record.completed){
  const page=await call('Runtime.evaluate',{expression:'({title:document.title,text:document.body?.innerText?.slice(0,2500)})',returnByValue:true},session);
  record.pageDiagnostic=page.result.value;
  throw Error('Official page did not deliver HTTP 200 payload');
 }
 console.log(JSON.stringify({label,mode,browser:record.browser,payloadHttpStatus:record.payloadHttpStatus,
  detected:record.payload.results.filter(r=>r.detected).map(r=>r.framework_name),headless:record.payload.headless}));
 }
}catch(error){record.error=String(error.message);throw error;}
finally{
 record.finishedAt=new Date().toISOString();
 await writeFile(fileURLToPath(new URL(label+'.json',destination)),JSON.stringify(record,null,2),{mode:0o600});
 if(target&&ws?.readyState===WebSocket.OPEN)await call('Target.closeTarget',{targetId:target}).catch(()=>{});
 for(const p of pending.values()){clearTimeout(p.timer);p.reject(Error('Closing connection'));}
 ws?.close();
}
