"""Merge fresh original Ref offset reads with the prior resize byte gate."""
import argparse,json,shutil
from pathlib import Path
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from annotate_lock_imports_ida import sha
from extract_note_resize_reference_ida import ROOT,BATCH,PRIOR

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py');r={'status':'incomplete','inputs':[],'checks':[],'ranges':[],'limits':['Ref offset getter/resize effective composition; no Ref setter or synthetic offsets/grids. Fresh live admission required for new source targets.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        old=load(PRIOR/'edge-static-replay-v2/report.json');check('prior resize/end proof',old['status']=='passed_note_resize_edges_static' and all(x['passed'] for x in old['checks']))
        for x in old['inputs']:check('retained prerequisite',sha(Path(x['path']))==x['sha256'])
        r['ranges']=[x for x in old['ranges'] if x['label'] not in ('move','moveCaller','prepareCaller')];info=load(BATCH/'static-v1/report.json');manifest=load(BATCH/'static-v1/functions/index.json');image=ROOT/'captures/synthv-unpacked-fixed.exe';raw=image.read_bytes();check('original image',sha(image)==info['image_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3');check('extractor identity',sha(ROOT/'tools/extract_note_resize_reference_ida.py')==info['tool_sha256']);check('current maintained catalogue',sha(Path(info['catalogue']))==info['catalogue_sha256']);md=Cs(CS_ARCH_X86,CS_MODE_64);functions={}
        for x in manifest['functions']:
            f=load(BATCH/'static-v1/functions'/(x['label']+'.json'));at=int(f['va'],16);b=bytes.fromhex(f['bytes_hex']);check('full original '+x['label'],b==raw[at-0x140000000:at-0x140000000+len(b)] and at+len(b)==int(f['end_va'],16));functions[x['label']]=list(md.disasm(b,at));r['ranges'].append({'label':x['label'],'address':at,'hex':b.hex()})
        for x in manifest['tables']:
            at=int(x['va'],16);b=bytes.fromhex(x['bytes_hex']);check('original closure table',b==raw[at-0x140000000:at-0x140000000+len(b)] and x['slots'][2]==info['closure']);r['ranges'].append({'label':'NoteGroupReference.getTimeOffset table','address':at,'hex':b.hex()})
        check('secondary closure calls actual body',any(i.mnemonic=='call' and i.op_str==info['body'] for i in functions['offsetClosure']) and any(i.mnemonic=='add' and i.op_str=='rcx, 8' for i in functions['offsetClosure']));check('official body reads signed64 offset58',any(i.mnemonic=='mov' and i.op_str=='rax, qword ptr [rax + 0x58]' for i in functions['offsetBody']));check('bounded unique gates',len(r['ranges'])==64 and len({x['address'] for x in r['ranges']})==64);r['status']='passed_note_resize_reference_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
