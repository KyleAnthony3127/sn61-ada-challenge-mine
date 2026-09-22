"""Verify the real linux/amd64 image against the hash-bound submission contract."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
TAG = sys.argv[1] if len(sys.argv) > 1 else 'ada-challenge-mine:0.2'
manifest = json.loads((ROOT/'candidate.json').read_text())
checks = []
container = None
report = {'checkedAt': datetime.now(timezone.utc).isoformat(), 'tag': TAG,
          'sourceFiles': manifest['files'], 'checks': checks, 'passed': False,
          'buildInputs': {n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in
                         ['Dockerfile','.dockerignore','requirements.lock','src/app.py']}}

def docker(*args):
    command = shlex.join(['docker', *args])
    result = subprocess.run(['sg', 'docker', '-c', command], capture_output=True,
                            text=True, timeout=90)
    if result.returncode:
        raise RuntimeError('Docker command failed: '+args[0]+' '+result.stderr[:500])
    return (result.stdout+result.stderr if args[0]=='logs' else result.stdout).strip()

def passed(name, detail=None):
    row = {'check': name, 'passed': True}
    if detail is not None: row['detail'] = detail
    checks.append(row)
    print('PASS', name, flush=True)

def request(path, payload=None, method='GET', raw=None):
    data = raw if raw is not None else json.dumps(payload).encode() if method == 'POST' else None
    req = urllib.request.Request(origin+path, data=data, method=method,
                                 headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=8) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)

def solution(payload):
    status, body = request('/solve', payload, 'POST')
    assert status == 200, status
    assert set(body) == {'commit_files'}
    files = body['commit_files']
    assert len(files) == 6
    assert {item['file_name'] for item in files} == set(manifest['files'])
    for item in files:
        assert set(item) == {'file_name', 'content'}
        name = item['file_name']
        assert hashlib.sha256(item['content'].encode()).hexdigest() == manifest['files'][name]
        assert item['content'] == (ROOT/'src/commit'/name).read_text()
    return body

def ready():
    for _ in range(80):
        try:
            status, body = request('/health')
            if status == 200 and body == {'status':'ok'}: return
        except (OSError, ValueError): pass
        time.sleep(.25)
    raise RuntimeError('Service did not become healthy')

try:
    image = json.loads(docker('image', 'inspect', TAG))[0]
    report['imageId'] = image['Id']
    report['imageSizeBytes'] = image['Size']
    report['platform'] = image['Os']+'/'+image['Architecture']
    assert report['platform'] == 'linux/amd64'
    assert image['Config']['User'] == '10001:10001'
    passed('image_platform_and_default_nonroot_user')
    container = docker('run', '--detach', '--read-only', '--cap-drop=ALL',
                       '--security-opt=no-new-privileges', '--pids-limit=128',
                       '--memory=256m', '--cpus=1', '--tmpfs=/tmp:rw,noexec,nosuid,size=16m',
                       '--publish=127.0.0.1::10002', '--label=ada.mine.review=v0.2', TAG)
    binding = docker('port', container, '10002/tcp')
    assert binding.startswith('127.0.0.1:') and '\n' not in binding
    origin = 'http://'+binding
    ready()
    passed('health_endpoint', {'status':'ok'})
    valid = [{}, {'random_val':None}, {'random_val':'a'*4}, {'random_val':'b'*64},
             {'random_val':'review1234'}, {'random_val':'review1234','extra':'ignored'}]
    for payload in valid: solution(payload)
    passed('valid_requests_exact_six_files_and_hashes', len(valid))
    invalid = [{'random_val':''}, {'random_val':'abc'}, {'random_val':'x'*65},
               {'random_val':42}, {'random_val':True}, {'random_val':[]}, None, []]
    for payload in invalid:
        assert request('/solve', payload, 'POST')[0] == 422, payload
    assert request('/solve', method='POST', raw=b'{')[0] == 422
    passed('invalid_requests_return_422', len(invalid)+1)
    assert request('/solve')[0] == 405
    assert request('/missing')[0] == 404
    passed('method_and_route_contract')
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(solution, [{'random_val':f'parallel-{i:04d}'} for i in range(32)]))
    assert all(result == results[0] for result in results)
    passed('concurrent_responses_deterministic', 32)
    inventory_script = """import hashlib,json,os,platform,importlib.metadata as m
from pathlib import Path
r=Path('/app')
print(json.dumps({'uid':os.getuid(),'python':platform.python_version(),
'files':sorted(str(p.relative_to(r)) for p in r.rglob('*') if p.is_file()),
'sources':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (r/'commit').glob('*.js')},
'fileHashes':{str(p.relative_to(r)):hashlib.sha256(p.read_bytes()).hexdigest() for p in r.rglob('*') if p.is_file()},
'packages':{d.metadata['Name']:d.version for d in m.distributions()}}))"""
    inventory = json.loads(docker('exec', container, 'python', '-c', inventory_script))
    assert inventory['uid'] == 10001 and inventory['python'].startswith('3.10.')
    assert inventory['sources'] == manifest['files']
    assert set(inventory['files']) == {'app.py','requirements.lock',*('commit/'+n for n in manifest['files'])}
    assert inventory['fileHashes']['app.py'] == report['buildInputs']['src/app.py']
    assert inventory['fileHashes']['requirements.lock'] == report['buildInputs']['requirements.lock']
    report['runtime'] = inventory
    passed('runtime_files_clean_and_match_manifest')
    dependency_check = docker('exec', container, 'python', '-m', 'pip', 'check')
    assert 'No broken requirements found.' in dependency_check
    passed('installed_dependencies_consistent')
    for _ in range(80):
        state = json.loads(docker('inspect', container))[0]
        if state['State']['Health']['Status'] == 'healthy': break
        time.sleep(.25)
    assert state['State']['Health']['Status'] == 'healthy'
    assert state['HostConfig']['ReadonlyRootfs'] and not state['HostConfig']['Privileged']
    passed('docker_healthcheck_and_readonly_runtime')
    docker('restart','--time=5',container)
    rebound = docker('port',container,'10002/tcp')
    assert rebound.startswith('127.0.0.1:') and '\n' not in rebound
    report['ephemeralPortReassignedOnRestart'] = rebound != binding
    origin = 'http://'+rebound
    ready()
    solution({'random_val':'after-restart'})
    passed('restart_preserves_submission')
    logs = docker('logs', container)
    assert 'Traceback' not in logs
    passed('no_application_traceback')
    docker('stop','--time=5',container)
    state = json.loads(docker('inspect',container))[0]['State']
    assert state['ExitCode'] == 0 and not state['OOMKilled']
    passed('graceful_stop_exit_zero')
    report['passed'] = True
except Exception as error:
    report['error'] = str(error)
    if container:
        try:
            report['failureState'] = json.loads(docker('inspect',container))[0]['State']
            report['failureLogs'] = docker('logs',container)[-5000:]
        except Exception: pass
    raise
finally:
    if container:
        docker('rm','--force',container)
        report['testContainerRemoved'] = True
    (ROOT/'reports/container-verification.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Container review saved; passed='+str(report['passed']),flush=True)
