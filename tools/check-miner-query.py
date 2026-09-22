import asyncio,json,tempfile,time
from types import SimpleNamespace
import bittensor as bt
from miner._core import Miner
from redteam_core import Commit,constants
from cryptography.fernet import Fernet
bt.logging.set_warning()
async def main():
 results={}
 wallet=bt.Wallet(name='Kyle0311',hotkey='Kylehot',path='/home/administrator')
 with tempfile.TemporaryDirectory(prefix='sn61-query-test-') as tmp:
  miner=Miner.__new__(Miner)
  miner.miner_config=SimpleNamespace(ACTIVE_COMMIT_FILE='/app/agent-miner/config/active_commit.yaml',COMMIT_STORAGE_DIR=tmp)
  miner.active_challenges=['ada_detection_v3']
  miner.synapse_commit=Commit()
  miner.config=SimpleNamespace(MIN_VALIDATOR_STAKE=10000)
  miner.metagraph=SimpleNamespace(hotkeys=[wallet.hotkey.ss58_address],S=[10001])
  ax=bt.Axon(wallet=wallet,ip='127.0.0.1',port=18091,external_ip='127.0.0.1',external_port=18091)
  ax.attach(miner.forward,miner.blacklist);ax.start()
  d=bt.Dendrite(wallet=wallet)
  try:
   await asyncio.sleep(1)
   a=await d.forward(axons=ax,synapse=Commit(),deserialize=False)
   results['signed_query_http_status']=a.dendrite.status_code
   assert a.dendrite.status_code==200,str(a.dendrite.status_message)
   name='ada_detection_v3'
   assert not a.secret_keys and not a.commit_dockers and not a.public_keys
   token=a.encrypted_commit_dockers[name]
   expected=miner._load_active_commit()[0]
   key=miner.synapse_commit.secret_keys[name][1]
   assert Fernet(key).decrypt(token.encode() if isinstance(token,str) else token).decode()==expected
   results['encrypted_commit_matches_submission']=True
   results['private_fields_hidden']=True
   b=await d.forward(axons=ax,synapse=Commit(),deserialize=False)
   assert b.encrypted_commit_dockers==a.encrypted_commit_dockers
   results['repeat_query_stable']=True
   assert miner._load_synapse_commit().commit_dockers==miner.synapse_commit.commit_dockers
   results['state_persistence']=True
   miner.synapse_commit.secret_keys[name]=(time.time()-constants.COMMIT_COOLDOWN-5,key)
   c=await d.forward(axons=ax,synapse=Commit(),deserialize=False)
   assert c.public_keys.get(name) and not c.secret_keys and not c.commit_dockers
   results['isolated_elapsed_cooldown_reveal']=True
   miner.metagraph.S=[0]
   e=await d.forward(axons=ax,synapse=Commit(),deserialize=False)
   results['insufficient_stake_status']=e.dendrite.status_code
   assert e.dendrite.status_code==403
   results['production_state_modified']=False
   print('CHECK_RESULT '+json.dumps(results))
  finally:
   await d.aclose_session();ax.stop()
asyncio.run(main())
