"""Validate and package source artifacts; never build, push, or submit remotely."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import tarfile
import zipfile
ROOT = Path(__file__).resolve().parents[1]
subprocess.run([sys.executable, str(ROOT/'tools/validate.py')], check=True)
subprocess.run([sys.executable, str(ROOT/'tools/summarize-v02.py')], check=True)
files = sorted((ROOT/'src/commit').glob('*.js'))
manifest = {'version':'0.2','status':'experimental-not-officially-scored','releaseQualified':False,
            'files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
            'officialSimilarity':None,'officialScore':None}
container_path=ROOT/'reports/container-verification.json'
if container_path.exists():
    container=json.loads(container_path.read_text())
    if container.get('passed') and container.get('sourceFiles')==manifest['files']:
        assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in container['buildInputs'].items()), 'Stale container inputs'
        manifest['status']='container-verified-not-officially-scored'
        manifest['container']={'tag':container['tag'],'imageId':container['imageId'],'platform':container['platform'],'verified':True}
local_path=ROOT/'reports/local-score-result.json'
if local_path.exists():
    local=json.loads(local_path.read_text())
    if local.get('submissionHashes')==manifest['files'] and local.get('scoringCycleCompleted') and local.get('scoreValid', local.get('complete',False)):
        manifest['localScoring']={'score':local['scoreResponse'],'challengeCommit':local['challengeCommit'],
            'completeCoverage':local['complete'],'humanOperated':local['humanOperated'],
            'coverage':local['coverage'],'report':'reports/local-score-result.json'}
serial_path=ROOT/'reports/dolphin-serial-validation.json'
if serial_path.exists() and json.loads(serial_path.read_text()).get('sourceFiles')==manifest['files']:
    manifest['latestValidationReport']='reports/dolphin-serial-validation.json'
normal_path=ROOT/'reports/normal-browser-after-fix.json'
if normal_path.exists():
    normal=json.loads(normal_path.read_text())
    normal_hashes={name+'.js':sha for name,sha in normal.get('hashes',{}).items()}
    if normal_hashes==manifest['files']:
        manifest['normalBrowserChecks']={'report':'reports/normal-browser-after-fix.json',
            'platform':normal['platform'],'humanOperated':normal['humanOperated'],
            'runs':[{'browser':r['browser'],'version':r['version'],'mode':r['mode'],
                'repeat':r['repeat'],'productFalsePositives':r['productFalsePositives'],
                'modeStatus':r['modeStatus'],'modeCorrect':r['modeCorrect'],
                'allChecksPassed':r['allChecksPassed']} for r in normal['runs']]}
        manifest['knownLimitations']=['Firefox mode classification is unsupported; the official page converts its error to false. Firefox headless is not supported.', 'The historical 0.9 Dolphin miss had no internal trace. A same-kind 4/6/6 concurrency miss was reproduced and fixed with serial gathering; see reports/dolphin-serial-fix-ko.md. Broad reliability is not guaranteed.']
(ROOT/'candidate.json').write_text(json.dumps(manifest,indent=2)+'\n')
with zipfile.ZipFile(ROOT/'submission.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
    for p in files:z.write(p,p.name)
with zipfile.ZipFile(ROOT/'submission.zip') as z:
    assert sorted(z.namelist()) == sorted(manifest['files'])
    for name, sha in manifest['files'].items():assert hashlib.sha256(z.read(name)).hexdigest()==sha
with tarfile.open(ROOT/'candidate-source.tar.gz','w:gz') as tar:
    paths=[ROOT/'README.md',ROOT/'Dockerfile',ROOT/'requirements.txt',ROOT/'requirements.lock',ROOT/'.dockerignore',ROOT/'candidate.json',
           ROOT/'src/app.py',*files,ROOT/'reports/verification.json',ROOT/'reports/source-overlap.json',ROOT/'reports/paired-v02.json',
           ROOT/'reports/upgrade-v02-ko.md']
    paths += [ROOT/'reports'/n for n in ['container-verification.json','container-review-ko.md','image-artifact.json','local-score-result.json','local-score-review-ko.md','local-scoring-feasibility-ko.md','local-score-initial-result.json','local-score-initial-review-ko.md','gologin-root-cause-ko.md','gologin-root-cause.json','recurrence-prevention-ko.md','guard-live-failure.json','local-score-last-valid.json','normal-browser-before-fix.json','normal-browser-after-fix.json','normal-browser-check.json','normal-browser-diagnostic.json','firefox-fix-ko.md','firefox-fix-first-score-0.9.json','firefox-fix-validation.json','dolphin-serial-fix-ko.md','dolphin-origin-research.json','dolphin-fixed-origin-research.json','dolphin-concurrent-research.json','dolphin-serial-research.json','dolphin-event-order-research.json','dolphin-stagger-research.json','dolphin-serial-validation.json','firefox-picker-research.jsonl','firefox-print-callback-research.jsonl','firefox-dialog-research.jsonl','dolphin-serial-score-1.json','dolphin-serial-score-2.json'] if (ROOT/'reports'/n).exists()]
    paths += sorted((ROOT/'tools').glob('*.py')) + sorted((ROOT/'tools').glob('*.mjs'))
    paths += sorted((ROOT/'tests').glob('*.py')) + sorted((ROOT/'tests').glob('*.mjs'))
    for p in paths:tar.add(p,arcname=str(p.relative_to(ROOT)))
print('Created submission.zip (six JS) and candidate-source.tar.gz (server sources and evidence).')
