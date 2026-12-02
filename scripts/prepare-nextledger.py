#!/usr/bin/env python3
"""Register the local source once; never print or transmit private signing keys."""
import argparse,json,os,subprocess,time,urllib.request
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--ledger-source',type=Path,required=True);p.add_argument('--ledger-runtime',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
os.umask(0o077);a.output.mkdir(mode=0o700,parents=True,exist_ok=True)
subprocess.run(['go','run',str(Path(__file__).with_name('ledger-registration.go').resolve()),str(a.ledger_runtime.resolve()),str(a.output.resolve())],cwd=a.ledger_source/'app',check=True)
registration=json.loads((a.output/'registration.json').read_text());manifest=json.loads((a.ledger_runtime/'manifest.json').read_text());assert registration['chainId']==manifest['chain_id'],'existing binding belongs to another chain'
wire=(a.output/'register.json').read_bytes();nodes=[];tokens=[]
for i in range(4):
 token=(a.ledger_runtime/f'nodes/node{i}/config/api.token').read_text().strip();tokens.append(token)
 (a.output/f'node{i}.token').write_text(token);(a.output/f'node{i}.token').chmod(0o600)
 nodes.append({'url':f'http://hcc-nextledger-node{i}:8080','tokenFile':f'/run/nextledger/node{i}.token'})
(a.output/'nodes.json').write_text(json.dumps(nodes,indent=2)+'\n')
end=time.monotonic()+90;receipt=None
while time.monotonic()<end and receipt is None:
 for i,token in enumerate(tokens):
  try:
   request=urllib.request.Request(f'http://127.0.0.1:{18213+i}/api/v1/submissions',data=wire,headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
   with urllib.request.urlopen(request,timeout=3) as r:result=json.load(r)
   if result['status']=='REJECTED':raise AssertionError('Registration rejected; existing registry/key must be investigated, never overwritten')
   if result['status']=='COMMITTED':receipt=result['receipt'];break
  except (OSError,ValueError):continue
 if receipt is None:time.sleep(1)
assert receipt is not None,'Registration is still pending; private binding retained for safe retry'
assert receipt['chain_id']==manifest['chain_id'] and receipt['kind']=='register'
registration['applicationId']=receipt['application_id'];(a.output/'binding.json').write_text(json.dumps(registration,indent=2)+'\n');(a.output/'registration-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
for f in a.output.iterdir():
 if f.is_file():f.chmod(0o600)
print(json.dumps({'source':'nextcontribution','chain':registration['chainId'],'applicationId':registration['applicationId'],'registrationStatus':'COMMITTED','privateMaterialPrinted':False}))
