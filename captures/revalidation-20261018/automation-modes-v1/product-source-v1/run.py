import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT/'tools'))
from checkpoint_pitch_control_reads import tokens
from verify_pending_product_assembly import CONSUMERS
out=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
r={'status':'incomplete','sources':[],'limits':['Comment-only product change since0e90e15; reuse that milestone assembly equivalence. No new product build or runtime ABI proof from token equivalence.']}
try:
 for rel in CONSUMERS+('sdk/backend/live/sv_layout.h',):
  data=subprocess.run(['git','show','0e90e15:'+rel],cwd=ROOT,capture_output=True,check=True).stdout
  old=out/'before'/rel;old.parent.mkdir(parents=True,exist_ok=True);old.write_bytes(data)
  current=out/'current'/rel;current.parent.mkdir(parents=True,exist_ok=True);current.write_bytes((ROOT/rel).read_bytes())
  assert tokens(old)==tokens(current),rel
  r['sources'].append({'path':rel,'before':str(old),'before_sha256':sha(old),'current':str(current),'sha256':sha(current),'tokens_equal':True})
 prior=ROOT/'captures/revalidation-20261018/automation-interpolation-v1/product-assembly-v1/compare/report.json'
 a=json.loads(prior.read_bytes());assert a['status']=='passed_existing_product_assembly_equal' and len(a['consumers'])==13
 r['prior_assembly']={'path':str(prior),'sha256':sha(prior)}
 r['status']='passed_comment_only_product_sources'
finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'status':r['status'],'sources':len(r['sources'])}))
