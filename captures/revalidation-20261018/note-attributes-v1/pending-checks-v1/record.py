"""Record already completed terminal checks; does not run or simulate tests.

Exit codes below were observed from exec_command/write_stdin in this session.
Regression stdout/stderr was redirected together by the original PowerShell
command. Guard output was returned by the tool, without a separate raw file.
"""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[5]
OUT=Path(__file__).resolve().parent
BATCH=OUT.parent


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    report=OUT/'report.json';assert not report.exists()
    log=BATCH/'pending-regressions-v1.log';build=BATCH/'pending-notes-build-v1/report.json'
    r=json.loads(build.read_bytes());assert r['status']=='passed' and all(c['exit']==0 for c in r['commands'])
    log_text=log.read_text(encoding='utf-8-sig');assert 'Playback control production admission: 0 failures; 479 checks' in log_text and 'FAILED (' not in log_text
    data={'status':'passed','recording_tool_sha256':sha(Path(__file__)),
          'commands':[{'argv':['python','-X','utf8','sdk/tests/run_native_regressions.py'],'exit_code':0,
                       'combined_log':{'path':str(log),'sha256':sha(log)}},
                      {'argv':['python','-X','utf8','tools/build_track_removal_probe.py','--notes','--out',str(build.parent)],'exit_code':0,
                       'report':{'path':str(build),'sha256':sha(build)}},
                      {'argv':['python','-X','utf8','tools/check_re_free.py','--self-test'],'exit_code':0,'observed_result':'Ran 2 tests; OK'},
                      {'argv':['python','-X','utf8','tools/check_re_free.py'],'exit_code':0,'observed_result':'SDK public/core RE-free gate: passed'}],
          'limits':['Records terminal tool exit results; guard stdout was returned by the tool and not separately redirected. Mock/offline checks are not live ABI proof.']}
    report.write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8');print(json.dumps({'status':'passed','commands':len(data['commands'])}))


if __name__=='__main__':main()
