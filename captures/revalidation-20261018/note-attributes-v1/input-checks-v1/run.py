"""Retain full command output after the interrupted run lost its handle."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(r'E:\Github\SV2')
OUT=Path(__file__).resolve().parent
commands=[[sys.executable,'-X','utf8','sdk/tests/run_native_regressions.py'],
          [sys.executable,'-X','utf8','tools/check_re_free.py','--self-test'],
          [sys.executable,'-X','utf8','tools/check_re_free.py']]
report={'status':'incomplete','reason':'Prior handle15712 missing after intentional pause/resume; no matching regression process remains. Terminal exit/output unavailable, so rerun with durable raw logs.','commands':[]}
try:
    for i,command in enumerate(commands):
        row={'argv':command};report['commands'].append(row)
        result=subprocess.run(command,cwd=ROOT,capture_output=True,timeout=600)
        for stream in ('stdout','stderr'):
            path=OUT/f'{i}-{stream}.log';data=getattr(result,stream);path.write_bytes(data)
            row[stream]={'path':str(path),'sha256':hashlib.sha256(data).hexdigest()}
        row['exit_code']=result.returncode
        (OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        print(f'command{i} exit{result.returncode}',flush=True)
        result.check_returncode()
    report['status']='passed'
finally:(OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
