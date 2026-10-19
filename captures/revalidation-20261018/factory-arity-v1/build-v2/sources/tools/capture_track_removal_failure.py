"""Read-only exact-PID state and retained VEH evidence after a failed probe.

No attach, host call, deployment, restart, registry change or recovery edit.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil

from deploy_abi_read_fixes import require_terminal_process, require_empty_listener
from revalidate_sample_reads import ROOT, sha


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pid',type=int,required=True);p.add_argument('--probe',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();out=args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT/'captures'):raise SystemExit('Use NEW captures directory')
    probe=json.loads((args.probe/'report.json').read_text(encoding='utf-8'))
    if args.pid!=probe['before']['pid']:raise SystemExit('PID differs from probe identity')
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'utc':datetime.now(timezone.utc).isoformat(),'pid':args.pid,'probe':str(args.probe.resolve()),
            'probe_sha256':sha(args.probe/'report.json'),'probe_identity':probe['before'],
            'first_request':probe.get('pending_step'),'limits':['VEH is first-chance observation; no recovered original CONTEXT unwind or final exit code when PID is already absent.']}
    try:
        report['terminal']=require_terminal_process(args.pid)
        require_empty_listener();report['rpc_listeners']=0
        owned=json.loads(Path(probe['ownership']).read_text(encoding='utf-8'))
        report['files']=[{'path':str(path),'sha256':sha(path)} for path in
            [ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp',Path(owned['fixture']['copy']),Path(probe['derivative']['path']),ROOT/'adapter/dwmapi.dll',Path(owned['after']['path']).with_name('dwmapi.dll')]]
        logfile=Path(os.environ['LOCALAPPDATA'])/'SVCopilot/runtime/crash.log'
        report['log_path']=str(logfile)
        if logfile.is_file():
            shutil.copyfile(logfile,out/'crash.log');report['log_sha256']=sha(out/'crash.log')
            sections=re.findall(r'=== VEH observed[\s\S]*?=== end VEH ===',logfile.read_text(encoding='utf-8',errors='replace'))
            report['pid_log_sections']=[s for s in sections if re.search(r'\bpid=0x0*'+format(args.pid,'x')+r'\b',s,re.I)]
        report['status']='captured'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'terminal':report.get('terminal'),'pid_log_sections':len(report.get('pid_log_sections',[]))}))


if __name__=='__main__':main()
