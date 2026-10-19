"""Observe transport ownership, DLL files, ping and session bookkeeping.

Never resolves project objects, begins/ends sessions, deploys, plays audio,
loads projects, attaches a debugger, or calls host mutation methods.
Optional exact-owner mode checks FILETIME, fixture files and helper cleanup.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import http.client
import json
import os
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]


def snapshot() -> dict:
    command = '''$ErrorActionPreference = 'Stop'
$listeners = @(Get-NetTCPConnection -LocalPort 28765 -State Listen)
if ($listeners.Count -ne 1) { throw 'Expected exactly one RPC listener' }
$owner = Get-CimInstance Win32_Process -Filter "ProcessId=$($listeners[0].OwningProcess)"
if ($owner.Name -ne 'synthv-studio.exe') { throw 'RPC listener is not Synthesizer V' }
[pscustomobject]@{pid=$owner.ProcessId; name=$owner.Name; path=$owner.ExecutablePath; started=$owner.CreationDate.ToUniversalTime().ToString('o'); address=$listeners[0].LocalAddress} | ConvertTo-Json
'''
    process = subprocess.run(["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", command],
                             capture_output=True, text=True, encoding="utf-8", check=True, timeout=20)
    return json.loads(process.stdout)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--owned-report",type=Path,help="Require exact detached ownership and inspect fixture/module identity")
    parser.add_argument("--reference-report",type=Path,help="A completed native report supplying exact creation FILETIME")
    parser.add_argument("--deployed-artifact",type=Path,help="Captured old DLL matching ownership when a newer local candidate exists")
    args = parser.parse_args()
    if bool(args.owned_report)!=bool(args.reference_report):parser.error('Supply both --owned-report and --reference-report')
    if args.deployed_artifact and not args.owned_report:parser.error('Captured deployment requires exact ownership')
    out = (ROOT / args.out).resolve()
    if not out.is_relative_to((ROOT / "captures").resolve()) or out.exists():
        raise SystemExit("Output must be a NEW JSON path below captures")
    report = {"utc": datetime.now(timezone.utc).isoformat(), "before": snapshot(), "calls": [],
              "limit": "Current listener only; no host API parity, GUI repaint, undo or loaded-image hash proof."}
    process=None;owner=None

    def persist():
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    try:
        if args.owned_report:
            from probe_track_removal_native import Process,filetime
            owned_path,reference_path=args.owned_report.resolve(),args.reference_report.resolve()
            if not all(path.is_relative_to(ROOT/'captures') for path in (owned_path,reference_path)):
                raise ValueError('Ownership/reference must be retained captures')
            owner=json.loads(owned_path.read_bytes());reference=json.loads(reference_path.read_bytes())
            if (owner['status']!='deployed_and_open_readback_passed' or owner['creation_flags']!='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'
                    or reference['pending_remote_completion'] is not False or reference['restored'] is not True
                    or report['before']!=owner['after'] or reference['identity']!=owner['after'] or reference['pid']!=owner['new_pid']):
                raise ValueError('Closed native reference/exact ownership required')
            process=Process(owner['new_pid'])
            report['creation_filetime']=filetime(process)
            if process.path.resolve()!=Path(owner['after']['path']).resolve() or report['creation_filetime']!=reference['creation_filetime']:
                raise ValueError('Executable path or exact FILETIME differs')
            report['ownership']={'path':str(owned_path),'sha256':hashlib.sha256(owned_path.read_bytes()).hexdigest()}
            report['reference']={'path':str(reference_path),'sha256':hashlib.sha256(reference_path.read_bytes()).hexdigest()}
            report['fixture_files']=[]
            for key in ('source','copy'):
                path=Path(owner['fixture'][key]);digest=hashlib.sha256(path.read_bytes()).hexdigest()
                report['fixture_files'].append({'kind':key,'path':str(path),'sha256':digest})
                if digest!=owner['fixture']['sha256']:raise ValueError('Fixture changed: '+key)
            command=['powershell.exe','-NoLogo','-NoProfile','-NonInteractive','-Command',
                     f"$ErrorActionPreference='Stop'; @((Get-Process -Id {int(owner['new_pid'])}).Modules | Where-Object {{ $_.ModuleName -like '*probe*' -or $_.ModuleName -eq 'dwmapi.dll' }} | Select-Object ModuleName,FileName) | ConvertTo-Json -Compress"]
            modules=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',check=True,timeout=20)
            report['module_observation']={'argv':command,'exit_code':modules.returncode,'stdout':modules.stdout,'stderr':modules.stderr}
            rows=json.loads(modules.stdout)
            if isinstance(rows,dict):rows=[rows]
            expected={process.path.with_name('dwmapi.dll').resolve(),(Path(os.environ['SystemRoot'])/'System32/dwmapi.dll').resolve()}
            if len(rows)!=2 or any(row['ModuleName'].lower()!='dwmapi.dll' for row in rows) or {Path(row['FileName']).resolve() for row in rows}!=expected:
                raise ValueError('Adapter/official forwarder module identity or leftover probe differs')
        artifact=ROOT / "adapter/dwmapi.dll"
        if args.deployed_artifact:
            artifact=args.deployed_artifact.resolve()
            if not artifact.is_relative_to(ROOT/'captures'):raise ValueError('Deployed artifact must be retained captures')
            report['local_candidate']={'path':str(ROOT/'adapter/dwmapi.dll'),'sha256':hashlib.sha256((ROOT/'adapter/dwmapi.dll').read_bytes()).hexdigest()}
        for path in (artifact, Path(report["before"]["path"]).parent / "dwmapi.dll"):
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            report.setdefault("disk_files", []).append({"path": str(path), "sha256": digest})
            if owner and digest!=owner['installed_after_sha256']:raise ValueError('Owned deployed DLL differs')
        for method in ("session.status", "bridge.ping"):
            connection = http.client.HTTPConnection("127.0.0.1", 28765, timeout=5)
            try:
                connection.request("POST", "/", json.dumps({"jsonrpc": "2.0", "id": len(report["calls"]) + 1,
                                                            "method": method, "params": {}}),
                                   {"Content-Type": "application/json"})
                response = connection.getresponse()
                body = response.read(65537)
                report["calls"].append({"method": method, "http_status": response.status,
                                         "body": body.decode("utf-8")})
                persist()
                frame = json.loads(body)
                if response.status != 200 or len(body) > 65536 or "error" in frame:
                    raise RuntimeError(frame)
                if owner and method=='session.status' and frame['result']['active'] is not False:
                    raise ValueError('Owned test session still active')
            finally:
                connection.close()
        if process:
            if process.state(10000)!=(True,None):raise ValueError('Owned process did not survive10 seconds')
        else:time.sleep(10)
        report["after"] = snapshot()
        if report["before"] != report["after"]:
            raise RuntimeError("Listener identity changed during observation")
        report["status"] = "read_only_transport_passed"
    except Exception as error:
        report["failure"] = repr(error)
        report["status"] = "failed"
        raise
    finally:
        if process:process.close()
        persist()
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
