/* Diagnostic overlap, not the validator's undisclosed similarity algorithm. */
import {readFile, readdir, writeFile} from 'node:fs/promises';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {parse, tokenize} from '../../ada-detection-challenge/dev/ada-gates/node_modules/espree/espree.js';
const root=resolve(fileURLToPath(new URL('..',import.meta.url)));
const names=await readdir(root+'/src/commit');
const reference=root+'/../ada-private-submissions-505/submissions';
const candidates=await readdir(reference);
function shingles(text){
 const tokens=tokenize(text,{ecmaVersion:'latest'}).map(t=>t.type==='Identifier'?'ID':
   ['String','Numeric','Template','RegularExpression'].includes(t.type)?t.type:t.value);
 return new Set(tokens.slice(0,-6).map((_,i)=>tokens.slice(i,i+7).join(' ')));
}
const rows=[];let bad=[];
for(const name of names){
 const text=await readFile(root+'/src/commit/'+name,'utf8');
 const ast=parse(text,{ecmaVersion:'latest'});
 const expected='detect_'+name.replace('.js','');
 const visit=node=>{if(!node||typeof node!=='object')return;
  if(node.type==='MemberExpression'&&node.property?.type==='Identifier'
    && node.property.name.startsWith('detect_')&&node.property.name!==expected)bad.push(name+': '+node.property.name);
  for(const value of Object.values(node)){if(Array.isArray(value))value.forEach(visit);else if(value&&typeof value==='object')visit(value);}};
 visit(ast);
 const own=shingles(text);const matches=[];
 for(const candidate of candidates){
  const other=await readFile(reference+'/'+candidate+'/'+name,'utf8');const theirs=shingles(other);
  const intersection=[...own].filter(t=>theirs.has(t)).length;
  matches.push({candidate,identical:text===other,jaccard:intersection/(own.size+theirs.size-intersection),
    candidateContainment:intersection/own.size});
 }
 matches.sort((a,b)=>b.jaccard-a.jaccard);rows.push({file:name,nearest:matches[0]});
}
const report={scope:'Local normalized token 7-gram overlap; NOT official similarity or plagiarism clearance.',
 crossDetectorReferences:bad,rows,semanticOverlap:['RTC input rewriting','fractional DOM geometry',
 'accessor timing','synthetic event coordinates','print lifecycle',
 'controlled offline phase return','invalid/lost graphics context API preconditions'],
 independentAlternative:'GoLogin adds explicit Intl consistency and independently separates phase contracts; ICE counts require corroboration. No cross-detector calls.'};
await writeFile(root+'/reports/source-overlap.json',JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify(report,null,2));if(bad.length)process.exitCode=1;
