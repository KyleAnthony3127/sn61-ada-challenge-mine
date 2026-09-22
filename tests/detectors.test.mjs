import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFile} from 'node:fs/promises';
const root=new URL('../src/commit/',import.meta.url);
async function detector(name,globals={}) {
 const sandbox={window:{},Intl,Date,Set,setTimeout,clearTimeout,...globals};
 const other=['gologin','ads_power','dolphin_anty','multilogin','octo'];
 for(const product of other.filter(p=>p!==name)) Object.defineProperty(sandbox.window,'detect_'+product,{get(){throw Error('Cross-detector dependency');}});
 vm.runInNewContext(await readFile(new URL(name+'.js',root),'utf8'),sandbox);
 return sandbox.window['detect_'+name]();
}
test('normal Intl with explicit zones is negative',async()=>assert.equal(await detector('gologin'),false));
test('correct formatting with collapsed reporting detects the researched patch',async()=>{
 function Patched(...args){const f=new Intl.DateTimeFormat(...args);const options=f.resolvedOptions.bind(f);
   f.resolvedOptions=()=>({...options(),timeZone:'Europe/Paris'});return f;}
 assert.equal(await detector('gologin',{Intl:{DateTimeFormat:Patched}}),true);
});
test('bad formatting alone cannot label the product',async()=>{
 function Broken(){return {formatToParts:()=>[{type:'hour',value:'99'}],resolvedOptions:()=>({timeZone:'X',hourCycle:'h23'})};}
 assert.equal(await detector('gologin',{Intl:{DateTimeFormat:Broken}}),false);
});
for(const name of ['ads_power','dolphin_anty','multilogin','octo'])test(name+' absent API fails negative',async()=>{
 assert.equal(await detector(name),false);
});
test('ordinary caller-preserving RTC candidates are negative',async()=>{
 class Candidate{constructor(input){Object.assign(this,input);}toJSON(){return {...this};}}
 assert.equal(await detector('ads_power',{RTCIceCandidate:Candidate}),false);
});
function eventScope(change) {
 const scope={};
 class Mouse {
  get screenX(){return this._screenX;}
  set screenX(value){this._screenX=value;}
  constructor(type,options={}){
   Object.assign(this,{screenX:0,screenY:0,clientX:0,clientY:0,movementX:0,movementY:0,view:null,isTrusted:false},options);
   if(change(this))this.screenY=29;
  }
 }
 scope.MouseEvent=Mouse;scope.PointerEvent=Mouse;
 scope.document={createEvent(){return {initMouseEvent(type,bubble,cancel,view,detail,sx,sy,cx,cy){
   Object.assign(this,{screenX:sx,_screenX:sx,screenY:sy,clientX:cx,clientY:cy,movementX:0,movementY:0,isTrusted:false,view:null});}};}};
 return scope;
}
test('Octo requires the all-zero anomaly, not every zero-Y input',async()=>{
 for(const [change,expected] of [
   [()=>false,false],
   [e=>e.screenY===0,false],
   [e=>[e.screenX,e.screenY,e.clientX,e.clientY].every(v=>v===0),true],
 ]){
   const scope=eventScope(change);const child=eventScope(change);
   const document={body:{append(){}},createElement:()=>({hidden:false,contentWindow:child,remove(){}})};
   assert.equal(await detector('octo',{window:scope,document}),expected);
 }
});
test('Multilogin distinguishes costly target access from general slowness',async()=>{
 for(const [slowControl,expected] of [[false,true],[true,false]]){
   let time=0;const cost=()=>{time+=slowControl?1:0.001;return 1;};
   const navigator={get platform(){time+=1;return '';},get languages(){cost();return [];}};
   const screen={get width(){return cost();}};
   assert.equal(await detector('multilogin',{navigator,screen,performance:{now:()=>time},setTimeout}),expected);
 }
});
test('AdsPower rejects blanket RTC deletion while accepting selective host filtering and replacement',async()=>{
 for(const [mode,expected] of [['preserve',false],['erase-all',false],['host',true],['replace',true]]){
  class Candidate{
   constructor(input){Object.assign(this,input);
    if(input.candidate && !input.candidate.includes('.local')){
     if(mode==='erase-all'||mode==='host'&&input.candidate.endsWith('host'))this.candidate='';
     if(mode==='replace')this.candidate=input.candidate.replace(/(?:192\.0\.2\.31|198\.51\.100\.47)/,'203.0.113.9');
    }}
   toJSON(){return {...this};}
  }
  class IceEvent{constructor(type,{candidate}){this.candidate=candidate;this.isTrusted=false;}}
  assert.equal(await detector('ads_power',{RTCIceCandidate:Candidate,RTCPeerConnectionIceEvent:IceEvent}),expected,mode);
 }
});
test('Adaptive timing retains low-cost bridge evidence and rejects over-budget evidence',async()=>{
 for(const [cost,stall,expected] of [[.05,false,true],[1,false,true],[.001,false,false],[1,true,false]]){
  let t=0,reads=0;
  const navigator={get platform(){t+=stall&&++reads===65?5000:cost;return '';},get languages(){t+=.001;return [];}};
  const screen={get width(){t+=.001;return 1;}};
  assert.equal(await detector('multilogin',{navigator,screen,performance:{now:()=>t},setTimeout:fn=>fn()}),expected);
 }
});
function rtcCompletion(counts,completed=true){
 let index=0;const peers=[];
 class Peer{
  constructor(){this.count=counts[index++];this.iceGatheringState='new';peers.push(this);}
  createDataChannel(){}
  createOffer(){return Promise.resolve({});}
  setLocalDescription(){
   for(let i=0;i<this.count;i++)this.onicecandidate?.({candidate:{}});
   if(completed)this.iceGatheringState='complete';
   this.onicecandidate?.({candidate:null});return Promise.resolve();
  }
  close(){this.closed=true;}
 }
 return {Peer,peers};
}
test('Dolphin completion fallback requires repeated completed counts and closes all peers',async()=>{
 for(const [counts,complete,expected] of [[[4,4,1],true,true],[[4,6,8],true,false],[[4,1,2],true,false],[[4,4,4],false,false]]){
  const {Peer,peers}=rtcCompletion(counts,complete);
  assert.equal(await detector('dolphin_anty',{RTCPeerConnection:Peer}),expected);
  assert.equal(peers.length,3);assert.ok(peers.every(p=>p.closed));
 }
});
function phaseScope(kind,breakControl=false){
 const scope={};
 class Context{
  constructor(channels,length,rate){this.length=length;this.rate=rate;this.state='suspended';this.destination={};}
  createOscillator(){const frequencies=[];const source={type:'sine',detune:{value:0},frequency:{automationRate:'a-rate',setValueAtTime(v){frequencies.push(v);}},connect(){},disconnect(){},start(){}};this.source=source;this.frequencies=frequencies;return source;}
  createGain(){this.gain={gain:{value:1},connect(){},disconnect(){}};return this.gain;}
  async startRendering(){
   this.state='closed';const output=new Float32Array(this.length);
   const active=this.frequencies.some(f=>f!==0)&&this.gain.gain.value!==0;
   if(active)output[0]=1;
   if(active&&(kind==='both'||kind==='k-only'&&this.source.frequency.automationRate==='k-rate')||!active&&breakControl)output[300]=1;
   return {length:this.length,sampleRate:this.rate,numberOfChannels:1,getChannelData:()=>output};
  }
 }
 scope.OfflineAudioContext=Context;
 scope.document={body:{append(){}},createElement:()=>({contentWindow:scope,remove(){}})};
 return scope;
}
test('Phase controls distinguish both-rate and k-only patches and reject broken silence controls',async()=>{
 for(const [kind,broken,go,ads] of [['normal',false,false,false],['both',false,true,false],['k-only',false,false,true],['both',true,false,false]]){
  for(const [name,expected] of [['gologin',go],['ads_power',ads]]){
   const scope=phaseScope(kind,broken);
   assert.equal(await detector(name,{window:scope,document:scope.document}),expected,kind+'/'+name);
  }
 }
});
test('GoLogin rejects cardinality-only evidence that makes U15 label an ordinary Intl environment',async()=>{
 const original=await readFile(new URL('../../ada-private-submissions-505/submissions/U15/gologin.js',import.meta.url),'utf8');
 const {Peer}=rtcCompletion([2,2,2,2]);
 const context={window:{detect_ads_power:()=>false},Intl,Date,Set,setTimeout,clearTimeout,RTCPeerConnection:Peer};
 vm.runInNewContext(original,context);
 assert.equal(await context.window.detect_gologin(),true,'U15 cardinality-only counterexample');
 const fresh=rtcCompletion([2,2,2,2]);
 assert.equal(await detector('gologin',{RTCPeerConnection:fresh.Peer}),false);
});
test('GoLogin independent Intl evidence survives absent audio/ICE and inaccessible other detectors',async()=>{
 function Patched(...args){const f=new Intl.DateTimeFormat(...args);const base=f.resolvedOptions.bind(f);
  f.resolvedOptions=()=>({...base(),timeZone:'Etc/UTC'});return f;}
 const globals={Intl:{DateTimeFormat:Patched}};
 assert.equal(await detector('gologin',globals),true);
});
test('GoLogin ignores cancellation residuals but retains substantive phase violations',async()=>{
 for(const [residual,expected] of [[1e-9,false],[1e-8,false],[1e-3,true]]){
  const scope=phaseScope('both');
  const original=scope.OfflineAudioContext.prototype.startRendering;
  scope.OfflineAudioContext.prototype.startRendering=async function(){
   const buffer=await original.call(this);const samples=buffer.getChannelData();
   if(samples[300])samples[300]=residual;
   return buffer;
  };
  assert.equal(await detector('gologin',{window:scope,document:scope.document}),expected);
 }
});
test('Blocking print capability is rejected before a modal or permission request',async()=>{
 let calls=0;
 const window={};
 const document={createElement(name){calls++;assert.equal(name,'canvas');return {mozPrintCallback:null};}};
 await assert.rejects(detector('headless',{window,document}),/Mode probe unsupported/);
 assert.equal(calls,1);
 await assert.rejects(window.detect_headless(),/Mode probe unsupported/);
 assert.equal(calls,2,'error is not cached as a successful mode result');
});

test('Dolphin avoids overlapping gatherers that reproduce unstable candidate counts',async()=>{
 let active=0,maximum=0,closed=0;
 class Peer {
  constructor(){active++;maximum=Math.max(maximum,active);this.iceGatheringState='new';}
  createDataChannel(){}
  createOffer(){return Promise.resolve({});}
  async setLocalDescription(){
   await new Promise(resolve=>setTimeout(resolve,0));
   const count=active===1?4:6;
   for(let i=0;i<count;i++)this.onicecandidate({candidate:{}});
   this.iceGatheringState='complete';this.onicegatheringstatechange?.();
   this.onicecandidate?.({candidate:null});
  }
  close(){active--;closed++;}
 }
 assert.equal(await detector('dolphin_anty',{RTCPeerConnection:Peer}),true);
 assert.equal(maximum,1);assert.equal(closed,3);assert.equal(active,0);
});
