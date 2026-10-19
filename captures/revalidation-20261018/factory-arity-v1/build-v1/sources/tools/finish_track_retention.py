"""Finish the proven test session once, using the frozen native C driver.

No reload, restart, save, hooks, input simulation or model field writes.
An uncertain remote-thread result is terminal for this runner: retain it and
inspect that specific handle/process before any further host operation.
"""
import argparse
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess

import probe_track_removal_native as transport
from revalidate_live_readonly import snapshot
from revalidate_sample_reads import sha as file_sha

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/track-retention-v1'

def sha(path):return file_sha(Path(path))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve()
    if out.exists() or not out.is_relative_to(BATCH):raise ValueError('Use NEW batch output')
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','utc':datetime.now(timezone.utc).isoformat(),'checks':[]}
    process=None
    def load(path):return json.loads(Path(path).read_text(encoding='utf-8'))
    def check(label,condition):
        report['checks'].append({'label':label,'passed':bool(condition)})
        if not condition:raise AssertionError(label)
    def persist():(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    try:
        run=load(BATCH/'live-v3/report.json');owned=load(run['ownership']['path']);build=load(run['helper_build']['path'])
        check('retained passed run/ownership',run['status']=='passed' and sha(run['ownership']['path'])==run['ownership']['sha256'])
        check('current listener ownership',snapshot()==owned['after']==run['identity'])
        process=transport.Process(run['pid']);created=transport.filetime(process)
        check('exact process creation/path',created==run['creation_filetime'] and str(process.path)==owned['after']['path'])
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):
            check('DLL '+str(path),sha(path)==owned['installed_after_sha256'])
        for path in (Path(owned['fixture']['source']),Path(owned['fixture']['copy'])):
            check('fixture '+str(path),sha(path)==owned['fixture']['sha256'])
        check('retained helper build',build['status']=='passed' and sha(run['helper_build']['path'])==run['helper_build']['sha256'])
        for item in build['outputs']:check('helper '+item['path'],sha(item['path'])==item['sha256'])
        original=run['steps'][0];check('request provenance',sha(original['request'])==original['request_sha256'])
        request=copy.deepcopy(load(original['request']));request.update(action='finish',output=str(out/'finish.json'))
        check('exact restored fixture request',Path(request['expectedPath']).resolve()==Path(owned['fixture']['copy']).resolve() and request['extended'] and not request['explicit'])
        request_path=out/'request.json';request_path.write_text(json.dumps(request)+'\n',encoding='utf-8')
        helpers=Path(run['helper_build']['path']).parent
        command=[str(helpers/'probe_track_removal_native.exe'),str(run['pid']),str(process.path),str(created),
                 str(helpers/'probe_track_removal_native.dll'),str(request_path)]
        report.update(pid=run['pid'],identity=owned['after'],creation_filetime=created,command=command,request_sha256=sha(request_path),remote_completion='unconfirmed')
        persist()
        result=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',timeout=110)
        report.update(driver_exit=result.returncode,driver_stdout=result.stdout,driver_stderr=result.stderr)
        (out/'driver.log').write_text(result.stdout+result.stderr,encoding='utf-8')
        check('run and unload terminal',result.returncode==0 and 'run terminal 0\nunload thread ' in result.stdout and result.stdout.endswith('unload terminal 1\n'))
        report['remote_completion']='confirmed'
        value=load(out/'finish.json');before,after=value['before'],value['after']
        baseline=load(original['output'])['before']
        check('actual C finish/GUI identity',value['snapshotValid'] and value['status']==value['setupStatus']==value['cleanupStatus']==0 and value['pid']==run['pid'] and value['guiBefore']==value['guiAfter'] and value['worker']!=value['guiBefore'])
        check('readback retained tracks/history',before['tracks']==after['tracks']==baseline['tracks'] and before['history']==after['history'])
        check('finished session',before['sessionActive'] and not after['sessionActive'])
        check('restored path',Path(after['path']).resolve()==Path(owned['fixture']['copy']).resolve())
        check('loaded byte ranges',len(value['loadedByteChecks'])==len(request['ranges']) and all(row['match'] and row['actualHex']==want['hex'] for row,want in zip(value['loadedByteChecks'],request['ranges'])))
        report['finish_sha256']=sha(out/'finish.json')
        report['process_after']=dict(zip(('alive','exit_code'),process.state(10000)))
        check('exact host survival',report['process_after']=={'alive':True,'exit_code':None})
        check('listener remains owned',snapshot()==owned['after'])
        command=['powershell.exe','-NoLogo','-NoProfile','-NonInteractive','-Command',
                 f"$ErrorActionPreference='Stop'; @(Get-Process -Id {run['pid']} | Select-Object -ExpandProperty Modules | Select-Object -ExpandProperty FileName) | ConvertTo-Json"]
        modules=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',timeout=20,check=True)
        report['module_paths']=json.loads(modules.stdout)
        check('adapter loaded/no probe module',str(process.path.with_name('dwmapi.dll')).casefold() in {p.casefold() for p in report['module_paths']} and not any('probe_track_removal_native' in p.casefold() for p in report['module_paths']))
        for item in run['fixtures']:check('retained fixture '+item['name'],sha(item['path'])==item['sha256'])
        report['status']='passed'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        if process:process.close()
        persist();print(json.dumps({'status':report['status'],'checks':len(report['checks'])}))


if __name__=='__main__':main()
