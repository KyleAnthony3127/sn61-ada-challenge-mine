import {GoLogin} from '/home/administrator/.local/share/ada-browsers/sdk/node_modules/gologin/src/gologin.js';
import {readFile} from 'node:fs/promises';
import {spawn} from 'node:child_process';
import {fileURLToPath} from 'node:url';
process.env.DISPLAY ||= ':91';
const [mode,label,slot='1']=process.argv.slice(2);
if(!['headed','headless'].includes(mode))throw Error('Invalid mode');
if(process.env.ADA_CHALLENGE_URL && new URL(process.env.ADA_CHALLENGE_URL).origin!=='http://localhost:18280')throw Error('GoLogin scoring requires localhost; numeric IP URLs are forbidden');
const cfg=Object.fromEntries((await readFile(new URL('../../ada-detection-challenge/.env',import.meta.url),'utf8'))
 .split('\n').filter(l=>l.includes('=')&&!l.startsWith('#')).map(l=>{const i=l.indexOf('=');return [l.slice(0,i),l.slice(i+1)];}));
const profiles=JSON.parse(await readFile('/home/administrator/.local/share/ada-browsers/state/gologin-profiles.json','utf8')).filter(p=>p.os==='lin');
const profile=profiles[Number(slot)-1];if(!profile)throw Error('Invalid slot');
const gl=new GoLogin({token:cfg.GOLOGIN_API_TOKEN,profile_id:profile.id,
 extra_params:['--no-sandbox',...(mode==='headless'?['--headless=new']:[])],
 uploadCookiesToServer:false,writeCookiesFromServer:false});
let started=false;
try{
 const start=await gl.start();started=true;
 for(const sourceSet of process.env.ADA_AB==='1'?['u15','candidate']:[process.env.ADA_SOURCE_SET||'candidate']) {
 const child=spawn('node',[fileURLToPath(new URL('./browser-check.mjs',import.meta.url)),'cdp',start.wsUrl,label+'-'+sourceSet,mode],{stdio:'inherit',env:{...process.env,ADA_SOURCE_SET:sourceSet}});
 const status=await new Promise(r=>child.once('exit',r));if(status!==0)throw Error('Page test failed');
 }

}finally{gl.killBrowser();if(started)await gl.stopLocal({posting:false});}
