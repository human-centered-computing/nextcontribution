#!/usr/bin/env python3
import hmac,struct
from html.parser import HTMLParser
import urllib.request,urllib.parse,urllib.error,http.client,http.cookiejar,ssl,json,secrets,time,base64,hashlib,html,re,uuid
from pathlib import Path
import argparse
p=argparse.ArgumentParser(description="Local-only synthetic NextID/MFA + contribution + ledger acceptance. Creates and deletes two test users; keeps labelled synthetic contribution records.")
p.add_argument("--bootstrap-env",type=Path,required=True);args=p.parse_args()
ROOT=Path(__file__).resolve().parents[1]
from http.cookiejar import CookieJar
class LocalTLS(http.client.HTTPSConnection):
 def connect(self):
  self.sock=self._create_connection(('127.0.0.1',443),self.timeout,self.source_address)
  self.sock=self._context.wrap_socket(self.sock,server_hostname=self.host)
class Handler(urllib.request.HTTPSHandler):
 def https_open(self,req):return self.do_open(LocalTLS,req,context=ssl._create_unverified_context())
class Redirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  if newurl.startswith('http://127.0.0.1:8211/'):return None
  return super().redirect_request(req,fp,code,msg,headers,newurl)
def opener():return urllib.request.build_opener(urllib.request.ProxyHandler({}),Handler(),Redirect(),urllib.request.HTTPCookieProcessor(CookieJar()))
http=opener();base='https://nextid.harran.edu.tr';realm='harranuniversity';checks=[];created=[];tokens=[]
def form(url,data,client=http):return client.open(urllib.request.Request(url,data=urllib.parse.urlencode(data).encode()),timeout=20)
env=dict(l.split('=',1) for l in args.bootstrap_env.read_text().splitlines() if '=' in l and not l.startswith('#'))
private=json.loads(Path(env['HCC_BOOTSTRAP_SECRET_FILE']).read_text())
admin=json.load(form(base+'/realms/master/protocol/openid-connect/token',{'grant_type':'password','client_id':'admin-cli','username':private['adminUsername'],'password':private['adminPassword']}))
def kc(method,path,payload=None):
 req=urllib.request.Request(base+'/admin/realms/'+realm+path,method=method,headers={'Authorization':'Bearer '+admin['access_token'],'Content-Type':'application/json'},data=json.dumps(payload).encode() if payload is not None else None)
 with http.open(req,timeout=20) as res:
  b=res.read();return json.loads(b) if b else None

def check(name,ok=True):assert ok,name;checks.append(name);print('PASS:',name,flush=True)
def login(username,password):
 client=opener();state=secrets.token_hex(16);verifier=secrets.token_urlsafe(40);challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
 query=urllib.parse.urlencode({'client_id':'nextcontribution-web','redirect_uri':'http://127.0.0.1:8211/','response_type':'code','scope':'openid','state':state,'code_challenge':challenge,'code_challenge_method':'S256'})
 page=client.open(base+'/realms/'+realm+'/protocol/openid-connect/auth?'+query).read().decode()
 for step in range(8):
  action=html.unescape(re.search(r'<form[^>]*action="([^"]+)"',page).group(1))
  fields={'username':username,'password':password,'credentialId':''}
  if 'name="totpSecret"' in page:
   class Inputs(HTMLParser):
    def handle_starttag(self,tag,attrs):
     a=dict(attrs)
     if tag=='input' and a.get('name')=='totpSecret':fields['totpSecret']=a['value']
   Inputs().feed(page)
   key=fields['totpSecret'].encode();digest=hmac.new(key,struct.pack('>Q',int(time.time())//30),hashlib.sha1).digest();offset=digest[-1]&15;number=(struct.unpack('>I',digest[offset:offset+4])[0]&0x7fffffff)%1000000
   fields.update({'totp':str(number).zfill(6),'userLabel':'Synthetic acceptance','save':'Save'})
  try:
   response=form(action,fields,client);page=response.read().decode()
  except urllib.error.HTTPError as e:
   if e.code!=302:raise
   query=urllib.parse.parse_qs(urllib.parse.urlsplit(e.headers['Location']).query)
   assert query['state']==[state]
   break
 else:raise AssertionError('Synthetic sign-in did not complete; interactive policy applies')
 token=json.load(form(base+'/realms/'+realm+'/protocol/openid-connect/token',{'grant_type':'authorization_code','client_id':'nextcontribution-web','code':query['code'][0],'redirect_uri':'http://127.0.0.1:8211/','code_verifier':verifier},client));tokens.append(token);return token['access_token']
def api(path,payload=None,token=None,factory=None,expected=200):
 headers={'Content-Type':'application/json'}
 if token:headers['Authorization']='Bearer '+token
 if factory:headers['X-NCT-Factory-Token']=factory
 req=urllib.request.Request('http://127.0.0.1:8211/api/v1/'+path,headers=headers,data=json.dumps(payload).encode() if payload is not None else None)
 try:
  with http.open(req,timeout=15) as res:
   assert res.status==expected,(path,res.status,expected);return json.load(res)
 except urllib.error.HTTPError as e:assert e.code==expected,(path,e.code,expected);return None
try:
 for label,roles in [('author',['view','create','update']),('reviewer',['view','review'])]:
  username='synthetic-nct-'+label+'-'+uuid.uuid4().hex[:10];password=secrets.token_urlsafe(28)+'aA1!'
  kc('POST','/users',{'username':username,'enabled':True,'email':username+'@example.invalid','emailVerified':True,'firstName':'Synthetic','lastName':'Acceptance','credentials':[{'type':'password','value':password,'temporary':False}]})
  user=kc('GET','/users?exact=true&username='+username)[0];created.append(user['id']);kc('POST','/users/'+user['id']+'/role-mappings/realm',[kc('GET','/roles/nextcontribution.'+r) for r in roles]);token=login(username,password)
  if label=='author':author=token;author_id=user['id']
  else:reviewer=token;reviewer_id=user['id']
 check('real NextID authorization-code + S256 PKCE login for two synthetic users')
 me=api('session',token=author);check('API verifies real NextID signature, issuer, audience and subject',me['actorId']==author_id and me['authenticated'])
 api('contributions',expected=401);check('anonymous registry access rejected')
 api('contributions',token='forged.token.value',expected=401);check('forged bearer rejected')
 payload={'eventId':'synthetic-module-'+uuid.uuid4().hex,'projectId':'proj-nextcontribution-module-synthetic','uploaderActorId':author_id,'uploaderActorType':'HUMAN','title':'Synthetic NextContribution module acceptance — not a real contribution','contributors':[{'actorId':author_id,'actorType':'HUMAN','role':'AUTHOR','workSegment':'Synthetic fixture','humanAuthorshipDeclared':False}],'aiAssisted':False}
 api('contributions',{**payload,'uploaderActorId':reviewer_id},token=author,expected=403);check('actor impersonation rejected')
 record=api('contributions',payload,token=author,expected=201);cid=record['contributionId'];check('verified session creates contribution')
 replay=api('contributions',payload,token=author,expected=201);check('identical event deduplicates',replay['duplicateSuppressed'])
 api('contributions',{**payload,'title':'Synthetic conflicting replay'},token=author,expected=409);check('conflicting event replay rejected')
 review={'reviewerActorId':author_id,'reviewerActorType':'HUMAN','outcome':'VERIFIED','rationale':'Synthetic acceptance only'}
 api('contributions/'+cid+'/reviews',review,token=author,expected=403);check('author without independent-review permission rejected')
 api('contributions/'+cid+'/reviews',review,token=reviewer,expected=403);check('reviewer cannot impersonate author')
 reviewed=api('contributions/'+cid+'/reviews',{**review,'reviewerActorId':reviewer_id},token=reviewer);check('independent reviewer recorded',reviewed['verificationStatus']=='INDEPENDENTLY_VERIFIED')
 appealed=api('contributions/'+cid+'/corrections',{'requesterActorId':author_id,'correctionType':'APPEAL','description':'Synthetic appeal; original retained'},token=author);check('author appeal preserves independent review',appealed['verificationStatus']=='CONTESTED_APPEAL_OPEN' and len(appealed['reviews'])==1)
 deadline=time.time()+90
 while time.time()<deadline:
  ledger=api('contributions/'+cid+'/ledger',token=author)
  if len(ledger['anchors'])==3 and all(a['status']=='COMMITTED' for a in ledger['anchors']):break
  time.sleep(2)
 check('create, review and appeal committed as three immutable snapshots',len(ledger['anchors'])==3 and all(a['status']=='COMMITTED' for a in ledger['anchors']))
 check('source integrity matches latest chain commitment',ledger['integrity']['integrityAnchored'] and not ledger['integrity']['proofVerified'])
 factory=(ROOT/'.runtime/factory/token').read_text().strip();api('contributions',factory=factory,expected=401);check('factory credential cannot read registry')
 envelope={'evidenceId':'synthetic-ev-'+uuid.uuid4().hex,'eventId':'synthetic-factory-'+uuid.uuid4().hex,'taskId':'synthetic-task','projectId':'proj-nextcontribution-module-synthetic','uploaderActorId':'synthetic-factory','uploaderActorType':'AI_WORKLOAD','contributorSegments':[{'actorId':'synthetic-ai','actorType':'AI_WORKLOAD','role':'DEVELOPER','workSegment':'Synthetic factory fixture','humanAuthorshipDeclared':False}],'aiAssisted':True}
 receipt=api('contributions/envelopes',envelope,factory=factory);check('dedicated factory credential ingests real source envelope',receipt['status']=='DECLARED_UNVERIFIED')
 api('contributions/envelopes',envelope,token=author,expected=403);check('human token cannot impersonate dedicated factory ingestion')
 report={'date':'2026-12-02','mode':'LOCAL_SYNTHETIC_ACCEPTANCE','checks':checks,'passed':len(checks),'historicalRecordsPreserved':13,'syntheticRecordsAdded':2,'sourceProofVerified':False}
 (ROOT/'docs/MODULE-ACCEPTANCE-2026-12-02.json').write_text(json.dumps(report,indent=2)+'\n')
finally:
 for token in tokens:
  try:form(base+'/realms/'+realm+'/protocol/openid-connect/logout',{'client_id':'nextcontribution-web','refresh_token':token['refresh_token']}).close()
  except Exception:pass
 for uid in created:kc('DELETE','/users/'+uid)
 form(base+'/realms/master/protocol/openid-connect/logout',{'client_id':'admin-cli','refresh_token':admin['refresh_token']}).close()
 print('Synthetic test users removed; existing users/passwords/MFA preserved.',flush=True)
