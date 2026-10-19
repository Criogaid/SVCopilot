"""Retain offline regression/legacy feature/guard output after numeric probe changes."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(r'E:\Github\SV2');OUT=Path(__file__).resolve().parent
commands=[[sys.executable,'-X','utf8','sdk/tests/run_native_regressions.py'],
          [sys.executable,'-X','utf8','tools/build_track_removal_probe.py','--notes','--out',str(OUT/'notes-build')],
          [sys.executable,'-X','utf8','tools/check_re_free.py']]
report={'status':'incomplete','commands':[],'limits':['Offline/build only, not live ABI or product deployment evidence.']}
try:
    for i,command in enumerate(commands):
        result=subprocess.run(command,cwd=ROOT,capture_output=True,timeout=600);row={'argv':command,'exit_code':result.returncode};report['commands'].append(row)
        for stream in ('stdout','stderr'):
            path=OUT/f'{i}-{stream}.log';data=getattr(result,stream);path.write_bytes(data);row[stream]={'path':str(path),'sha256':hashlib.sha256(data).hexdigest()}
        (OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(f'command{i} exit{result.returncode}',flush=True);result.check_returncode()
    report['status']='passed'
finally:(OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
