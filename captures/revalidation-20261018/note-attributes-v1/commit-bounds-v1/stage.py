"""Stage the numeric and NaN milestone and only this round's ledger prefixes."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(r'E:\Github\SV2')
PREFIX='captures/revalidation-20261018/note-attributes-v1/'
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
from checkpoint_note_attributes_write import SOURCES_BOUNDS as SOURCES


def git(*args,data=None): return subprocess.run(['git',*args],cwd=ROOT,input=data,capture_output=True,check=True).stdout
def sha(data): return hashlib.sha256(data).hexdigest()


def main():
    assert not git('diff','--cached','--name-only').strip()
    gate=json.loads((ROOT/PREFIX/'bounds-checkpoint-v1/report.json').read_bytes())
    assert gate['status']=='passed_note_attributes_numeric_checkpoint' and all(row['passed'] for row in gate['checks'])
    for row in gate['sources']:assert sha((ROOT/row['path']).read_bytes())==row['sha256']
    markers={'docs/C_ABI_REVALIDATION.md':'**2026-10-19：属性finite bounds／quiet NaN及线编码限制。**',
             'docs/REVALIDATION.md':'**2026-10-19：Note属性数值边界与quiet NaN。**',
             'docs/SESSION_STATE.md':'**2026-10-19 当前接续：属性有限越界／quiet NaN实机通过。**'}
    prepared={}
    for relative,marker in markers.items():
        working=(ROOT/relative).read_bytes();text=working.decode('utf-8').replace('\r\n','\n')
        head=git('show','HEAD:'+relative).decode('utf-8').replace('\r\n','\n');body=text.split('\n\n',1)[1]
        assert body.startswith(marker);stop=body.index('\n\n**2026-10-19',len(marker))
        data=(head.split('\n\n',1)[0]+'\n\n'+body[:stop]+'\n\n'+head.split('\n\n',1)[1]).encode('utf-8')
        (OUT/Path(relative).name).write_bytes(data)
        prepared[relative]={'data':data,'working_sha256':sha(working),'staged_sha256':sha(data)}
    git('add','--',*SOURCES,PREFIX)
    for name,row in prepared.items():
        oid=git('hash-object','-w','--stdin',data=row['data']).decode().strip();git('update-index','--cacheinfo','100644',oid,name)
    names=[p.decode('utf-8') for p in git('diff','--cached','--name-only','-z').split(b'\0') if p]
    assert all(p.startswith(PREFIX) or p in SOURCES or p in prepared for p in names)
    entries={}
    for row in git('ls-files','--stage','-z').split(b'\0'):
        if not row:continue
        meta,name=row.split(b'\t',1);mode,oid,stage=meta.split();assert stage==b'0';entries[name.decode('utf-8')]=oid
    raw=git('cat-file','--batch',data=b'\n'.join(entries[name] for name in names)+b'\n');cursor=0;rows=[]
    for name in names:
        end=raw.index(b'\n',cursor);oid,kind,size=raw[cursor:end].split();size=int(size)
        assert oid==entries[name] and kind==b'blob';data=raw[end+1:end+1+size];cursor=end+1+size+1
        working=(ROOT/name).read_bytes()
        if name in prepared:assert sha(data)==prepared[name]['staged_sha256'] and sha(working)==prepared[name]['working_sha256']
        elif name.startswith('captures/'):assert data==working,name
        else:assert data==working.replace(b'\r\n',b'\n'),name
        rows.append({'path':name,'sha256':sha(data)})
    assert cursor==len(raw)
    report=OUT/'staging.json';report.write_text(json.dumps({'status':'passed_scoped_index_and_raw_bytes','files_verified':len(rows),'files':rows,
        'ledgers':{name:{k:v for k,v in row.items() if k!='data'} for name,row in prepared.items()}},indent=2)+'\n',encoding='utf-8')
    git('add','--',report.relative_to(ROOT).as_posix());print(json.dumps({'status':'passed_scoped_index_and_raw_bytes','files_verified':len(rows)}))


if __name__=='__main__':main()
