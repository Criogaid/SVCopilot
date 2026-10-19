"""Confirm product sources/tokens remain covered by the previous milestone."""
import argparse,json,shutil
from pathlib import Path
from annotate_lock_imports_ida import sha
from checkpoint_pitch_control_reads import tokens
from extract_note_resize_reference_ida import ROOT,BATCH,PRIOR

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py');r={'status':'incomplete','checks':[],'inputs':[],'limits':['Reuses prior13consumer full assembly and native/guard results because product source bytes/layout tokens unchanged; this is not a new full product build/test/deployment. New diagnostic compiled and live-tested separately.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        assembly=load(PRIOR/'product-write-assembly-v1/compare/report.json');check('prior13complete assembly pairs',assembly['status']=='passed_existing_product_assembly_equal' and len(assembly['consumers'])==13 and all(x['assembly_equal'] for x in assembly['consumers']) and all(x['exit']==0 for x in assembly['commands']))
        for x in assembly['headers']:check('retained prior header',sha(Path(x['path']))==x['sha256'])
        check('layout only comments changed',tokens(ROOT/'sdk/backend/live/sv_layout.h')==tokens(assembly['headers'][1]['path']))
        for x in assembly['consumers']:
            check('same current product source bytes',sha(ROOT/x['path'])==x['source_sha256'])
            for y in x['outputs']:check('retained complete assembly bytes',sha(Path(y['path']))==y['sha256'])
        tests=load(PRIOR/'checks-write-v1/report.json');check('prior native/guard/self passed',tests['status']=='passed' and len(tests['commands'])==3 and all(x['exit']==0 for x in tests['commands']))
        for x in tests['commands']:
            for k in ('stdout','stderr'):check('retained prior regression log',sha(Path(x[k]['path']))==x[k]['sha256'])
        products=load(ROOT/'captures/revalidation-20261018/factory-arity-v1/build-v2/report.json')
        for x in products['outputs']:check('all local product outputs unchanged',sha(ROOT/x['path'])==x['sha256'])
        r['status']='passed_note_resize_reference_unchanged_product'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks'])}))
if __name__=='__main__':main()
