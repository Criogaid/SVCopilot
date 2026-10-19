"""Stage only the verified resize mutation milestone and fresh ledger prefixes."""
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];OUT=Path(__file__).resolve().parent
PREFIX='captures/revalidation-20261018/note-selection-resize-v1/'
sys.path.insert(0,str(ROOT/'tools'))
from checkpoint_note_resize_live import SOURCES

def git(*args,data=None):return subprocess.run(['git',*args],cwd=ROOT,input=data,capture_output=True,check=True).stdout
def sha(data):return hashlib.sha256(data).hexdigest()

def main():
    assert not git('diff','--cached','--name-only').strip()
    gate=json.loads((ROOT/PREFIX/'checkpoint-write-v2/report.json').read_bytes());assert gate['status']=='passed_note_resize_live_checkpoint' and all(x['passed'] for x in gate['checks'])
    for x in gate['sources']:assert sha((ROOT/x['path']).read_bytes())==x['sha256']
    markers={'docs/C_ABI_REVALIDATION.md':'**2026-10-19：resize与相邻音符实机核验通过。**','docs/REVALIDATION.md':'**2026-10-19：resize差异读取及undo独立核验。**','docs/SESSION_STATE.md':'**2026-10-19 当前接续：resize十场景通过。**'}
    prepared={}
    for relative,marker in markers.items():
        working=(ROOT/relative).read_bytes();text=working.decode('utf-8').replace('\r\n','\n');head=git('show','HEAD:'+relative).decode('utf-8').replace('\r\n','\n');body=text.split('\n\n',1)[1];assert body.startswith(marker);stop=body.index('\n\n**2026-10-19',len(marker));data=(head.split('\n\n',1)[0]+'\n\n'+body[:stop]+'\n\n'+head.split('\n\n',1)[1]).encode('utf-8');(OUT/Path(relative).name).write_bytes(data);prepared[relative]={'data':data,'working_sha256':sha(working),'staged_sha256':sha(data)}
    git('add','--',*SOURCES,PREFIX)
    for name,row in prepared.items():
        oid=git('hash-object','-w','--stdin',data=row['data']).decode().strip();git('update-index','--cacheinfo','100644',oid,name)
    names=[x.decode() for x in git('diff','--cached','--name-only','-z').split(b'\0') if x];assert all(x.startswith(PREFIX) or x in SOURCES or x in prepared for x in names)
    entries={}
    for row in git('ls-files','--stage','-z').split(b'\0'):
        if not row:continue
        meta,name=row.split(b'\t',1);mode,oid,stage=meta.split();assert stage==b'0';entries[name.decode()]=oid
    raw=git('cat-file','--batch',data=b'\n'.join(entries[n] for n in names)+b'\n');cursor=0;rows=[]
    for name in names:
        end=raw.index(b'\n',cursor);oid,kind,size=raw[cursor:end].split();size=int(size);assert oid==entries[name] and kind==b'blob';data=raw[end+1:end+1+size];cursor=end+1+size+1;working=(ROOT/name).read_bytes()
        if name in prepared:assert sha(data)==prepared[name]['staged_sha256'] and sha(working)==prepared[name]['working_sha256']
        elif name.startswith('captures/'):assert data==working,name
        else:assert data==working.replace(b'\r\n',b'\n'),name
        rows.append({'path':name,'sha256':sha(data)})
    assert cursor==len(raw);report=OUT/'staging.json';report.write_text(json.dumps({'status':'passed_scoped_index_and_raw_bytes','files_verified':len(rows),'files':rows,'ledgers':{name:{k:v for k,v in row.items() if k!='data'} for name,row in prepared.items()}},indent=2)+'\n',encoding='utf-8');git('add','--',report.relative_to(ROOT).as_posix());print(json.dumps({'status':'passed_scoped_index_and_raw_bytes','files_verified':len(rows)}))
if __name__=='__main__':main()
