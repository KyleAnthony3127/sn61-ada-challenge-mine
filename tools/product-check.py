"""Launch one authorized profile, run local page tests, then stop it. Never log credentials."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlencode
ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT.parent / 'ada-detection-challenge/dev/ada-gates/run-headed-product.py'
spec = importlib.util.spec_from_file_location('existing_transport', LAB)
transport = importlib.util.module_from_spec(spec)
spec.loader.exec_module(transport)
product, mode, label = sys.argv[1:]
if product not in ('adspower', 'multilogin', 'octo') or mode not in ('headed','headless'):
    raise SystemExit('Invalid product/mode')
os.umask(0o077)
cfg = transport.read_config()
request = transport.request_json
headless = mode == 'headless'
stop = None
try:
    if product == 'adspower':
        slot=os.environ.get('ADA_ADSPOWER_SLOT','existing')
        if slot=='existing':profile=cfg['ADSPOWER_PROFILE_ID']
        else:
            if slot not in ('1','2'):raise ValueError('Invalid profile slot')
            suffix='' if slot=='1' else '-2'
            profile=json.loads((transport.PRODUCT_ROOT/'state'/f'adspower-core152-disposable-id{suffix}.json').read_text())['profile_id']
        headers = {'Authorization':'Bearer '+cfg['ADSPOWER_API_KEY']}
        def action(action_name):
            parameters = {'user_id':profile}
            if action_name == 'start':
                parameters.update(headless='1' if headless else '0',open_tabs='0',
                                  launch_args=json.dumps(['--no-sandbox']))
            _, payload = request('http://local.adspower.net:50325/api/v1/browser/'
                                 +action_name+'?'+urlencode(parameters),headers)
            if payload.get('code') != 0: raise RuntimeError('AdsPower action failed')
            return payload
        data = action('start')
        stop = lambda: action('stop')
    elif product == 'multilogin':
        profile = cfg['MULTILOGIN_PROFILE_ID']; folder = cfg['MULTILOGIN_FOLDER_ID']
        headers = {'Authorization':'Bearer '+cfg['MULTILOGIN_AUTOMATION_TOKEN']}
        base = 'https://launcher.mlx.yt:45001/api/'
        status, data = request(base+'v2/profile/f/'+folder+'/p/'+profile
                              +'/start?automation_type=puppeteer&headless_mode='+str(headless).lower(),headers)
        if status != 200: raise RuntimeError('Multilogin start failed')
        stop = lambda:request(base+'v1/profile/stop/p/'+profile,headers)
    else:
        status, data = request('http://127.0.0.1:58888/api/profiles/one_time/start',
                              {'Content-Type':'application/json'},
                              {'profile_data':{'fingerprint':{'os':'win'},'start_pages':['about:blank']},
                               'headless':headless,'debug_port':True,'flags':['--no-sandbox'],'timeout':120})
        if status != 200 or data.get('state') != 'STARTED':raise RuntimeError('Octo start failed')
        stop = lambda:request('http://127.0.0.1:58888/api/profiles/stop',
                             {'Content-Type':'application/json'},{'uuid':data['uuid']})
    port = data.get('data',{}).get('port') or data.get('debug_port') or data.get('automation',{}).get('port')
    port = port or data.get('data',{}).get('debug_port')
    if not port:raise RuntimeError('No CDP port')
    for source_set in (['u15','candidate'] if os.environ.get('ADA_AB')=='1' else [os.environ.get('ADA_SOURCE_SET','candidate')]):
        test_env=dict(os.environ,ADA_SOURCE_SET=source_set)
        result = subprocess.run(['node',str(ROOT/'tools/browser-check.mjs'),'cdp',
                                 'http://127.0.0.1:'+str(port),label+'-'+source_set,mode],timeout=90,env=test_env)
        if result.returncode:raise RuntimeError('Page test failed')

finally:
    if stop:
        try:
            stop(); print(product,'profile_stop_acknowledged')
        except Exception as error:
            print(product,'profile_stop_failed',type(error).__name__)
            raise SystemExit(2)
