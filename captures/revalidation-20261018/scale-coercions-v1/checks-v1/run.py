"""Freeze raw output and terminal status of isolated offline checks."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[4];OUT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    report=OUT/'report.json';assert not report.exists();r={'status':'incomplete','commands':[],'tool_sha256':sha(Path(__file__))}
    commands=[[sys.executable,'-X','utf8','sdk/tests/run_native_regressions.py'],
              [sys.executable,'-X','utf8','tools/build_track_removal_probe.py','--notes','--out',str(OUT/'notes-build')],
              [sys.executable,'-X','utf8','tools/check_re_free.py','--self-test'],[sys.executable,'-X','utf8','tools/check_re_free.py']]
    try:
        for i,cmd in enumerate(commands):
            run=subprocess.run(cmd,cwd=ROOT,capture_output=True,timeout=1800);row={'argv':cmd,'exit_code':run.returncode}
            for key,value in (('stdout',run.stdout),('stderr',run.stderr)):
                p=OUT/f'{i:02d}-{key}.log';p.write_bytes(value);row[key]={'path':str(p),'sha256':sha(p)}
            r['commands'].append(row);report.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');run.check_returncode();print('check '+str(i)+' passed',flush=True)
        r['status']='passed'
    finally:report.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
