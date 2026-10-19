"""Read-only public declaration/DEF/archive/PE-export inventory (not support proof)."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import pefile

ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(ROOT/'captures') and not out.exists()
    out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'definitions':{},'binaries':{},'checks':[],
       'limits':['Header/DEF matching is lexical; symbol/export existence does not prove signature, support, ownership or runtime behavior.',
                 'sv_run_on_main_thread is adapter-owned and intentionally excluded from the standalone mock.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def record(relative):
        p=ROOT/relative;r['inputs'].append({'path':relative,'sha256':sha(p)})
        target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True)
        if p.suffix in ('.h','.def'):shutil.copyfile(p,target)
        return p
    try:
        h=record('sdk/include/sv_sdk.h').read_text(encoding='utf-8')
        text=re.sub(r'/\*.*?\*/|//[^\n]*','',h,flags=re.S);names=set(re.findall(r'\b(sv_[a-z0-9_]+)\s*\(',text));r['public']=sorted(names)
        for relative in ('adapter/dwmapi.def','sdk/sv_mock.def'):
            text=record(relative).read_text();entries=re.findall(r'^\s+(sv_\w+)\b',text,re.M)
            expected=names-({'sv_run_on_main_thread'} if 'mock' in relative else set())
            missing=expected-set(entries);r['definitions'][relative]={'missing':sorted(missing),'duplicates':sorted(n for n,c in Counter(entries).items() if c>1)}
            check(relative+' no missing declarations',not missing)
        for relative in ('adapter/dwmapi.dll','sdk/lib/sv_mock.dll'):
            path=record(relative);pe=pefile.PE(str(path));entries=[s.name.decode('ascii') for s in pe.DIRECTORY_ENTRY_EXPORT.symbols if s.name]
            expected=names-({'sv_run_on_main_thread'} if 'mock' in relative else set())
            r['binaries'][relative]={'exports':entries,'public_present':len(expected&set(entries)),'missing':sorted(expected-set(entries))}
            check(relative+' public exported',expected<=set(entries))
        path=record('sdk/lib/libsv_live.a');cmd=['nm','--defined-only','--extern-only',str(path)]
        v=subprocess.run(cmd,capture_output=True,text=True);(out/'archive-nm.txt').write_text(v.stdout,encoding='utf-8');(out/'archive-nm.stderr.txt').write_text(v.stderr,encoding='utf-8')
        symbols=set(re.findall(r'\bT (sv_\w+)\b',v.stdout));r['archive']={'argv':cmd,'exit':v.returncode,'symbols':sorted(symbols),'public_present':len(names&symbols),'missing':sorted(names-symbols)}
        check('archive plus adapter dispatcher complete',v.returncode==0 and names-symbols=={'sv_run_on_main_thread'})
        r['status']='passed_public_sdk_symbol_surface'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'public':len(r['public']),'defs':r['definitions']}))
if __name__=='__main__':main()
