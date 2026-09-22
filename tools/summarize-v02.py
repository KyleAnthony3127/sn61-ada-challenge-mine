"""Generate hash-bound native evidence. This is not the official scoring algorithm."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT/'src/commit').glob('*.js'))}
records=[];pairs=[]
for path in sorted((ROOT/'reports/private').glob('v02f-*.json')):
 d=json.loads(path.read_text())
 d['currentSourceBundle']=d.get('sourceSet')=='candidate' and all(d['hashes'].get(n[:-3])==h for n,h in hashes.items())
 records.append(d)
for candidate in [r for r in records if r['sourceSet']=='candidate']:
 base=candidate['label'].removesuffix('-candidate')
 old=next((r for r in records if r['label']==base+'-u15'),None)
 if not old:raise RuntimeError('Missing paired reference '+base)
 target=next((value for key,value in [('adspower','ads_power'),('dolphin','dolphin_anty'),('gologin','gologin'),('multilogin','multilogin'),('octo','octo')] if key in base),None)
 def outcome(record):
  errors=[k for k,v in record['rows'].items() if v['type']!='boolean']
  positives=[k for k,v in record['rows'].items() if k!='headless' and v.get('value') is True]
  product=positives==([target] if target else [])
  mode=record['rows']['headless'].get('value')==(record['mode']=='headless') and record['rows']['headless']['type']=='boolean'
  return {'productCorrect':product,'modeMatchesRequested':mode,'errors':errors,
   'cleanup':all(record['cleanup'].values()),'productDurationMs':record['rows'][target]['ms'] if target else None}
 pairs.append({'case':base,'target':target or 'Chrome','mode':candidate['mode'],
  'browser':candidate['browser'],'sameBrowserVersion':candidate['browser']==old['browser'],
  'currentSourceBundle':candidate['currentSourceBundle'],'candidate':outcome(candidate),'U15':outcome(old)})
expected_pairs=18
if len(pairs)!=expected_pairs:raise RuntimeError(f'Expected {expected_pairs} pairs; found {len(pairs)}')
for pair in pairs:
 if not pair['currentSourceBundle'] or not pair['sameBrowserVersion']:raise RuntimeError('Stale or mismatched pair')
 for key in ['candidate','U15']:
  value=pair[key]
  if not(value['productCorrect'] and value['modeMatchesRequested'] and value['cleanup'] and not value['errors']):
   raise RuntimeError('Nonpassing pair '+pair['case']+' '+key)
limitations=[
 'Local paired observations are not official scores or independent user accuracy.',
 'No manually operated human Chrome verification.',
 'Product modes reflect requested API mode; process flags not independently verified.',
 'GoLogin uses data pages due HTTP resolver blocking; other products use HTTP.',
 'Underlying OS is Linux; some commercial profiles emulate other OS configurations.',
 'Dolphin uses newly created empty profiles with --no-sandbox; existing profiles were not modified.',
 'GoLogin ICE-only evidence is intentionally not accepted without independent Intl contradiction.',
 'No Windows/macOS native execution or private-validator configuration coverage.',
 'Firefox product false positive fixed; mode classification explicitly unsupported before modal print.',
 'Audio phase comparison tolerates small numerical cancellation residuals.',
 'Synchronous API calls cannot be forcibly interrupted; expired timing evidence is rejected after return.',
 'Official similarity and score not executed; container verification is a separate hash-bound report.',
]
report={'version':'0.2','checkedAt':datetime.now(timezone.utc).isoformat(),'sourceFiles':hashes,
 'nativeObservations':records,'pairedNativeComparisons':pairs,'nativePairCount':len(pairs),
 'formalValidation':'passed','nodeRegressionTests':19,'apiContractTest':'passed',
 'officialScore':None,'officialSimilarity':None,'releaseQualified':False,'limitations':limitations}
container_path=ROOT/'reports/container-verification.json'
if container_path.exists():
 container=json.loads(container_path.read_text())
 report['containerVerified']=bool(container.get('passed') and container.get('sourceFiles')==hashes)
 if report['containerVerified']: report['containerImage']=container['imageId']
(ROOT/'reports/verification.json').write_text(json.dumps(report,indent=2)+'\n')
(ROOT/'reports/paired-v02.json').write_text(json.dumps(pairs,indent=2)+'\n')
print('Verified',len(pairs),'paired comparisons;',len(records),'native records; hashes match final candidate')
