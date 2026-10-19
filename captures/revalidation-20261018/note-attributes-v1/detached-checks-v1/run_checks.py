"""Retain terminal logs for relevant offline checks, without host operations."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(r'E:\Github\SV2')
OUT=Path(__file__).resolve().parent


def main():
    r={'status':'incomplete','commands':[]}
    assert not (OUT/'report.json').exists()
    commands=[[sys.executable,'-X','utf8','sdk/tests/run_native_regressions.py'],
              [sys.executable,'-X','utf8','tools/build_track_removal_probe.py','--notes','--out',str(OUT/'notes-build')],
              [sys.executable,'-X','utf8','tools/check_re_free.py']]
    try:
        for i,argv in enumerate(commands):
            run=subprocess.run(argv,cwd=ROOT,capture_output=True,timeout=240)
            row={'argv':argv,'exit_code':run.returncode}
            for name,data in (('stdout',run.stdout),('stderr',run.stderr)):
                path=OUT/f'{i}-{name}.log';path.write_bytes(data)
                row[name]={'path':str(path),'sha256':hashlib.sha256(data).hexdigest()}
            r['commands'].append(row);run.check_returncode();print('completed',i,flush=True)
        r['status']='passed'
    finally:(OUT/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
