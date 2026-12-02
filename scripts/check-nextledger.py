#!/usr/bin/env python3
"""Synthetic local integration acceptance; never edits historical source records.
Optional quorum exercise stops only the selected local testnet node0/node1, then restores them.
"""
import argparse,base64,hashlib,json,subprocess,time,urllib.error,urllib.request,uuid
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--config-root',type=Path,required=True);p.add_argument('--ledger-runtime',type=Path,required=True);p.add_argument('--exercise-quorum',action='store_true');p.add_argument('--access-token-file',type=Path);a=p.parse_args()
BASE='http://127.0.0.1:8211';CHECKS=[]
ACCESS=a.access_token_file.read_text().strip() if a.access_token_file else None
ACTOR=json.loads(base64.urlsafe_b64decode(ACCESS.split('.')[1]+'==='))['sub'] if ACCESS else 'synthetic-connector'
manifest=json.loads((a.ledger_runtime/'manifest.json').read_text());assert manifest['mode']=='LOCAL_SYNTHETIC_PILOT'
def api(path,payload=None):
 body=json.dumps(payload,separators=(',',':')).encode() if payload is not None else None
 req=urllib.request.Request(BASE+path,data=body,headers={'Content-Type':'application/json',**({'Authorization':'Bearer '+ACCESS} if ACCESS else {})})
 with urllib.request.urlopen(req,timeout=10) as response:return json.load(response)
def check(label,condition=True):
 assert condition,label;CHECKS.append(label);print('PASS:',label,flush=True)
def wait(label,fn,seconds=100):
 end=time.monotonic()+seconds;last=None
 while time.monotonic()<end:
  try:
   result=fn()
   if result:check(label);return result
  except (OSError,ValueError,KeyError) as ex:last=type(ex).__name__
  time.sleep(1)
 raise AssertionError(f'{label}: timeout ({last})')
def compose(module,*args):
 root=a.config_root/module
 subprocess.run(['docker','compose','--env-file',str(root/'.runtime/deployment.env'),'-f',str(root/'docker-compose.yml'),*args],check=True,stdout=subprocess.DEVNULL)
def create(label):
 payload={'eventId':'synthetic-ledger-'+uuid.uuid4().hex,'projectId':'proj-nextcontribution-ledger-synthetic','uploaderActorId':ACTOR,'uploaderActorType':'HUMAN' if ACCESS else 'AI_WORKLOAD','title':'Synthetic NextLedger integration '+label,'contributors':[{'actorId':'synthetic-human','actorType':'HUMAN','role':'DESIGNER','workSegment':'Synthetic design example','humanAuthorshipDeclared':False},{'actorId':'synthetic-ai','actorType':'AI_WORKLOAD','role':'DEVELOPER','workSegment':'Synthetic test draft','humanAuthorshipDeclared':False,'aiProvider':'synthetic-local-test','aiModelVersion':'fixture-v1'}],'aiAssisted':True}
 return payload,api('/api/v1/contributions',payload)
def ledger(cid):return api('/api/v1/contributions/'+cid+'/ledger')
def committed(cid,count):
 result=ledger(cid)
 rejected=[x for x in result['anchors'] if x['status']=='REJECTED']
 if rejected:raise AssertionError('Ledger rejected source transaction: '+rejected[-1]['lastError'])
 return result if len(result['anchors'])==count and all(x['status']=='COMMITTED' for x in result['anchors']) else False
original=api('/api/v1/contributions');original_ids={x['contributionId'] for x in original}
check('ledger integration enabled',api('/api/v1/status')['blockchainEnabled'])
payload,record=create('initial');cid=record['contributionId'];check('new contribution preserved source verification status',record['verificationStatus']=='DECLARED_UNVERIFIED')
first=wait('source-signed record committed to actual NextLedger',lambda:committed(cid,1));anchor=first['anchors'][0];receipt=json.loads(anchor['receiptJson'])
check('commitment matches current off-chain snapshot',first['integrity']['integrityAnchored'])
check('ledger integrity does not claim independent proof or human credit',not first['integrity']['proofVerified'] and not anchor['proofVerified'] and api('/api/v1/contributions/'+cid)['verificationStatus']=='DECLARED_UNVERIFIED')
replay=api('/api/v1/contributions',payload);check('same source event deduplicates without another anchor',replay['contributionId']==cid and replay['duplicateSuppressed'] and len(replay['ledgerAnchors'])==1)
try:api('/api/v1/contributions',{**payload,'title':'conflicting replacement'})
except urllib.error.HTTPError as ex:check('conflicting event replay rejected',ex.code==409)
else:raise AssertionError('conflicting replay accepted')
api('/api/v1/contributions/'+cid+'/corrections',{'requesterActorId':ACTOR,'correctionType':'APPEAL','description':'Synthetic clarification; no real person','updatedHumanAiDivision':'Human example design; AI example draft'})
revision=wait('correction committed as linked ledger revision',lambda:committed(cid,2));child=json.loads(revision['anchors'][-1]['receiptJson'])
check('old receipt retained and correction links exact predecessor',child['kind']=='revise' and child['previous_tx_id']==receipt['transaction_id'] and revision['anchors'][0]['transactionId']==anchor['transactionId'])
if a.exercise_quorum:
 try:
  compose('NextLedger','stop','node0','node1');time.sleep(4)
  _,pending=create('quorum outage');pid=pending['contributionId'];time.sleep(7)
  queued=ledger(pid);check('source accepts contribution without ledger quorum',len(queued['anchors'])==1)
  check('no false committed receipt during quorum outage',queued['anchors'][0]['status'] in ('PENDING','SUBMITTED') and queued['anchors'][0]['transactionId'] is None)
  stable=queued['anchors'][0]['eventId']
  compose('NextContribution','restart','api')
  wait('NextContribution healthy after restart',lambda:json.load(urllib.request.urlopen(BASE+'/actuator/health',timeout=3))['status']=='UP')
  recovered=ledger(pid);check('durable source outbox survives service restart',recovered['anchors'][0]['eventId']==stable and recovered['anchors'][0]['status'] in ('PENDING','SUBMITTED'))
 finally:compose('NextLedger','start','node0','node1')
 recovered=wait('pending contribution finalized after quorum returns',lambda:committed(pid,1))
 for i in range(4):
  token=(a.ledger_runtime/f'nodes/node{i}/config/api.token').read_text().strip();last=recovered['anchors'][0]
  req=urllib.request.Request(f'http://127.0.0.1:{18213+i}/api/v1/receipts/'+str(last['transactionId']),headers={'Authorization':'Bearer '+token})
  wait(f'node{i} has the same contribution receipt',lambda req=req:json.load(urllib.request.urlopen(req,timeout=5))['receipt']['commitment']==last['commitment'])
current=api('/api/v1/contributions');check('all historical contributions preserved',original_ids<={x['contributionId'] for x in current})
result={'passed':True,'checks':CHECKS,'syntheticContributionIds':[cid]+([pid] if a.exercise_quorum else []),'chain':manifest['chain_id'],'independentProofVerified':False}
out=Path(__file__).resolve().parents[1]/'.runtime/nextledger-validation.json';out.parent.mkdir(exist_ok=True);out.write_text(json.dumps(result,indent=2)+'\n')
print('ALL NEXTCONTRIBUTION / NEXTLEDGER CHECKS PASSED',flush=True)
