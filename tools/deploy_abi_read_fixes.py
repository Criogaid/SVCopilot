"""Deploy a built adapter to the exact sample host, then open a byte-exact copy.

Requires explicit PID and successful build evidence. No desktop input, Lua,
catalog/recovery edits, process-name killing or retry of business calls.
The replacement process is a dedicated test host owned by this workflow.
"""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

from revalidate_live_readonly import snapshot
from revalidate_sample_reads import ROOT, FIXTURE, sha

sys.path.insert(0, str(ROOT / "sdk/tests"))
from test_bridge_live import Process


def require_terminal_process(pid):
    """An absent PID must be Win32 error87; access/observation errors are not exit."""
    target = None
    try:
        target = Process(pid)
        alive, exit_code = target.state()
        if alive:
            raise RuntimeError("Original PID still exists and is live; do not resume")
        return {"kind": "signaled_process_handle", "exit_code": exit_code, "pid": pid}
    except OSError as exc:
        if getattr(exc, "winerror", None) != 87:
            raise
        return {"kind": "OpenProcess_ERROR_INVALID_PARAMETER", "winerror": 87, "pid": pid}
    finally:
        if target is not None:
            target.close()


def require_empty_listener():
    result = subprocess.run(["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command",
        "$ErrorActionPreference='Stop'; @(Get-NetTCPConnection -State Listen | Where-Object LocalPort -eq 28765).Count"],
        capture_output=True, text=True, check=True, timeout=20)
    if result.stdout.strip() != "0":
        raise RuntimeError("RPC port is occupied; do not resume or manage its owner")


def resume_owned_open(args, report, rpc):
    """Continue only a completed NOT_READY refusal, without another deployment."""
    prior_path=args.resume_open_report.resolve()
    if not prior_path.is_relative_to(ROOT/'captures'):
        raise RuntimeError('Open-resume report must be retained below captures')
    prior=json.loads(prior_path.read_bytes())
    calls=[c for c in prior['calls'] if c['request']['method']=='ui.open_project']
    if (prior['status']!='failed' or prior.get('new_pid')!=args.pid or
        prior.get('creation_flags')!='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP' or
        prior.get('spawned_process_exit_code') is not None or len(calls)!=1 or
        calls[0].get('http_status')!=200 or
        json.loads(calls[0].get('response','{}')).get('error')!=
            {'code':-32000,'message':'open failed (sdkCode -5)'}):
        raise RuntimeError('Resume requires a terminal NOT_READY open response from our spawned host')
    before=snapshot();process=Process(args.pid)
    try:
        if before!=prior['after_spawn'] or not process.state()[0] or process.path.resolve()!=Path(before['path']).resolve() or snapshot()!=before:
            raise RuntimeError('Spawned process identity changed')
        built=ROOT/'adapter/dwmapi.dll';installed=process.path.with_name('dwmapi.dll')
        copy=Path(prior['fixture']['copy']).resolve();expected=json.loads(FIXTURE.read_bytes().rstrip(b'\0'))
        if (sha(built)!=prior['installed_after_sha256'] or sha(installed)!=sha(built) or
            not copy.is_relative_to(ROOT/'captures') or sha(copy)!=sha(FIXTURE) or
            sha(FIXTURE)!=prior['fixture']['sha256'] or report['build_logs']!=prior['build_logs']):
            raise RuntimeError('Deployed build or fixture changed')
        for key in ('new_pid','creation_flags','after_spawn','loaded_adapter_module','dwmapi_modules',
                    'installed_after_sha256','fixture','deployment_utc'):
            report[key]=prior[key]
        report['resumed_open_from']={'path':str(prior_path),'sha256':sha(prior_path)}
        # A successful typed project read now proves document/GUI availability.
        # This is a new prerequisite observation, never a loop of open requests.
        report['open_prerequisite']=rpc('sv_get_project_info',timeout=40)
        verify_project_open(report,rpc,copy,expected)
        if not process.state()[0]:raise RuntimeError('Owned process exited during open')
    finally:process.close()


def verify_project_open(report,rpc,copy,expected):
    report['open_result']=rpc('ui.open_project',{'path':str(copy)},timeout=60)
    info=rpc('sv_get_project_info');report['loaded_project']=info
    if Path(info['fileName']).resolve()!=copy or info['trackCount']!=len(expected['tracks']):
        raise RuntimeError('Native open readback mismatch')
    report['after']=snapshot()
    if report['after']!=report['after_spawn']:raise RuntimeError('Listener identity changed during native open')
    if sha(FIXTURE)!=report['fixture']['sha256'] or sha(copy)!=sha(FIXTURE):raise RuntimeError('Fixture bytes changed')
    report['status']='deployed_and_open_readback_passed'


def replace_exited_owned(args, out, report):
    """Prepare replacement only for a terminal host created by our own report.

    This does not kill anything, deploy or spawn. The common main procedure
    performs those final stages only after build/ownership/hash gates pass.
    """
    prior_path = (ROOT / args.owned_report).resolve()
    if not prior_path.is_relative_to(ROOT / "captures"):
        raise RuntimeError("Ownership report must be below captures")
    prior = json.loads(prior_path.read_text(encoding="utf-8"))
    if (prior.get("status") != "deployed_and_open_readback_passed" or prior.get("new_pid") != args.pid or
            prior.get("after", {}).get("pid") != args.pid or
            prior.get("creation_flags") != "DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP"):
        raise RuntimeError("Exiting host ownership does not match")
    terminal = require_terminal_process(args.pid)
    require_empty_listener()
    executable = Path(prior["after"]["path"]).resolve()
    built, installed = ROOT / "adapter/dwmapi.dll", executable.with_name("dwmapi.dll")
    previous_copy = Path(prior["fixture"]["copy"]).resolve()
    if (not previous_copy.is_relative_to(ROOT / "captures") or
            sha(installed) != prior["installed_after_sha256"] or
            sha(FIXTURE) != prior["fixture"]["sha256"] or sha(previous_copy) != sha(FIXTURE)):
        raise RuntimeError("Installed DLL or owned fixture changed since deployment")
    copy = out / "fixture" / "Sample Project.svp"
    copy.parent.mkdir()
    shutil.copyfile(FIXTURE, copy)
    shutil.copyfile(installed, out / "installed-before.dll")
    report.update(before=prior["after"], old_host_exited=True,
                  ownership={"path": str(prior_path), "sha256": sha(prior_path), "verified_terminal": terminal},
                  built_sha256=sha(built), installed_before_sha256=sha(installed),
                  fixture={"source": str(FIXTURE), "copy": str(copy), "sha256": sha(FIXTURE)})
    return executable, built, installed, copy, json.loads(FIXTURE.read_bytes().rstrip(b"\0"))


def resume_after_exit(args, out, report):
    """Resume only an aborted pre-copy deployment after terminal evidence.

    A timeout alone never authorizes replacement/restart. A still-live process
    is refused; no second termination request is issued. Preserve the failed
    report and original tool snapshot in their existing directory.
    """
    prior_path = (ROOT / args.resume_report).resolve()
    if not prior_path.is_relative_to(ROOT / "captures"):
        raise RuntimeError("Resume report must be below captures")
    prior = json.loads(prior_path.read_text(encoding="utf-8"))
    if (prior.get("status") != "failed" or prior.get("new_pid") is not None or
            prior.get("old_host_exited") or prior.get("before", {}).get("pid") != args.pid or
            prior.get("failure") != "RuntimeError('Exact target has not exited; do not replace DLL')"):
        raise RuntimeError("Resume requires the exact failed pre-copy termination stage")
    ownership_path = Path(prior["ownership"]["path"]).resolve()
    if not ownership_path.is_relative_to(ROOT / "captures"):
        raise RuntimeError("Ownership report must be below captures")
    ownership = json.loads(ownership_path.read_text(encoding="utf-8"))
    if (sha(ownership_path) != prior["ownership"]["sha256"] or ownership.get("after") != prior["before"] or
            ownership.get("new_pid") != args.pid or ownership.get("status") != "deployed_and_open_readback_passed" or
            ownership.get("creation_flags") != "DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP"):
        raise RuntimeError("Resume ownership chain does not match")
    # A missing PID must be ERROR_INVALID_PARAMETER, not an access error or an
    # observation failure. An opened signaled handle is also terminal evidence.
    terminal = require_terminal_process(args.pid)
    require_empty_listener()
    executable = Path(prior["before"]["path"]).resolve()
    built, installed = ROOT / "adapter/dwmapi.dll", executable.with_name("dwmapi.dll")
    backup = prior_path.parent / "installed-before.dll"
    if (sha(built) != prior["built_sha256"] or sha(installed) != prior["installed_before_sha256"] or
            sha(backup) != prior["installed_before_sha256"] or report["build_logs"] != prior["build_logs"] or
            sha(FIXTURE) != prior["fixture"]["sha256"] or sha(Path(prior["fixture"]["copy"])) != sha(FIXTURE)):
        raise RuntimeError("Build, installed DLL, backup or source changed since failed deployment")
    copy = out / "fixture" / "Sample Project.svp"
    copy.parent.mkdir()
    shutil.copyfile(FIXTURE, copy)
    shutil.copyfile(installed, out / "installed-before.dll")
    report.update(before=prior["before"], ownership=prior["ownership"],
                  resumed_from={"path": str(prior_path), "sha256": sha(prior_path), "terminal_evidence": terminal,
                                "listener_count": 0, "utc": datetime.now(timezone.utc).isoformat()},
                  built_sha256=sha(built), installed_before_sha256=sha(installed), old_host_exited=True,
                  fixture={"source": str(FIXTURE), "copy": str(copy), "sha256": sha(FIXTURE)})
    expected = json.loads(FIXTURE.read_bytes().rstrip(b"\0"))
    return executable, built, installed, copy, expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", required=True, type=int)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--sdk-log", required=True, type=Path)
    parser.add_argument("--adapter-log", required=True, type=Path)
    parser.add_argument("--owned-report", type=Path,
                        help="Prior deployment report establishing ownership of the current copy host")
    parser.add_argument("--resume-report", type=Path,
                        help="Resume a failed pre-copy termination only after proving the old PID terminal")
    parser.add_argument("--replace-exited-owned", action="store_true",
                        help="Replace an already terminal ownership-proven test host; never terminates a process")
    parser.add_argument('--resume-open-report',type=Path,
                        help='Continue one completed NOT_READY project-open refusal on the same owned host')
    parser.add_argument('--startup-observation-seconds',type=int,default=0,
                        help='Observe the spawned process for0..60 seconds before the first SDK/RPC call')
    args = parser.parse_args()
    if not 0<=args.startup_observation_seconds<=60:
        parser.error('--startup-observation-seconds must be in0..60')
    if args.startup_observation_seconds and args.resume_open_report:
        parser.error('Startup observation requires a newly spawned host')
    if args.replace_exited_owned and (not args.owned_report or args.resume_report):
        parser.error('--replace-exited-owned requires --owned-report and excludes --resume-report')
    if args.resume_open_report and (args.owned_report or args.resume_report or args.replace_exited_owned):
        parser.error('--resume-open-report excludes deployment/replacement modes')
    out = (ROOT / args.out).resolve()
    if not out.is_relative_to(ROOT / "captures") or out.exists():
        raise SystemExit("Output must be NEW below captures")
    # Builds are performed separately; this tool must never deploy a stale DLL.
    logs = [(ROOT / args.sdk_log).resolve(), (ROOT / args.adapter_log).resolve()]
    for path, marker in zip(logs, ("SDK Build SUCCESS:", "Build SUCCESS:")):
        if marker not in path.read_text(encoding="utf-8", errors="replace"):
            raise SystemExit(f"Missing successful build evidence: {path}")
    out.mkdir(parents=True)
    (out / "tool.py").write_bytes(Path(__file__).read_bytes())
    report = {"utc": datetime.now(timezone.utc).isoformat(), "status": "incomplete", "calls": [],
              "tool_sha256": sha(Path(__file__)), "build_logs": [{"path": str(p), "sha256": sha(p)} for p in logs],
              "limits": ["Disk/module identity and fresh process, no loaded-memory byte comparison.",
                         "Project-open success requires subsequent content comparison."]}
    child = None

    def save():
        (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def rpc(method, params=None, timeout=5):
        call = {"utc": datetime.now(timezone.utc).isoformat(), "request": {
            "jsonrpc": "2.0", "id": len(report["calls"]) + 1, "method": method, "params": params or {}}}
        report["calls"].append(call)
        conn = http.client.HTTPConnection("127.0.0.1", 28765, timeout=timeout)
        try:
            conn.request("POST", "/", json.dumps(call["request"]).encode("utf-8"), {"Content-Type": "application/json"})
            response = conn.getresponse()
            raw = response.read(65537)
            call.update(http_status=response.status, response=raw.decode("utf-8"))
            frame = json.loads(raw)
            if len(raw) > 65536 or response.status != 200 or "error" in frame or frame.get("id") != call["request"]["id"]:
                raise RuntimeError(frame)
            return frame["result"]
        except Exception as exc:
            call["failure"] = repr(exc)
            raise
        finally:
            conn.close()
            save()

    try:
        if args.resume_open_report:
            resume_owned_open(args,report,rpc)
            print(json.dumps({'status':report['status'],'pid':args.pid,'resumed_open':True}),flush=True)
            return
        if args.replace_exited_owned:
            executable, built, installed, copy, expected = replace_exited_owned(args, out, report)
        elif args.resume_report:
            executable, built, installed, copy, expected = resume_after_exit(args, out, report)
        else:
            executable, built, installed, copy, expected = prepare_deployment(args, out, report, rpc, save)
        save()
        shutil.copyfile(built, installed)
        report["installed_after_sha256"] = sha(installed)
        if sha(built) != sha(installed):
            raise RuntimeError("Adapter copy hash mismatch")
        report["deployment_utc"] = datetime.now(timezone.utc).isoformat()
        child = subprocess.Popen([str(executable)], cwd=executable.parent,
            creationflags=0x00000008 | 0x00000200, close_fds=True)
        report["new_pid"] = child.pid
        report["creation_flags"] = "DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP"
        save()
        print(f"Dedicated test host started: PID {child.pid}", flush=True)
        if args.startup_observation_seconds:
            report['startup_observation']={'seconds':args.startup_observation_seconds,
                'started_utc':datetime.now(timezone.utc).isoformat(),'complete':False}
            save();observation_end=time.monotonic()+args.startup_observation_seconds
            while time.monotonic()<observation_end:
                if child.poll() is not None:
                    report['new_exit_code']=child.returncode
                    raise RuntimeError('Spawned host exited during natural startup observation')
                time.sleep(max(0,min(1,observation_end-time.monotonic())))
            report['startup_observation'].update(complete=True,ended_utc=datetime.now(timezone.utc).isoformat())
            save()
        deadline = time.monotonic() + 120
        while True:
            if child.poll() is not None:
                report["new_exit_code"] = child.returncode
                raise RuntimeError("Spawned host exited before readiness")
            try:
                rpc("session.status", timeout=2)
                break
            except (OSError, http.client.HTTPException):
                if time.monotonic() >= deadline:
                    raise RuntimeError("Readiness observation expired; host not automatically restarted")
                time.sleep(1)
        report["after_spawn"] = snapshot()
        if report["after_spawn"]["pid"] != child.pid:
            raise RuntimeError("RPC listener is not the spawned test host")
        command = f"(Get-Process -Id {child.pid}).Modules | Where-Object {{$_.ModuleName -ieq 'dwmapi.dll'}} | Select-Object FileName,BaseAddress,ModuleMemorySize | ConvertTo-Json"
        modules = subprocess.run(["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", command],
                                 capture_output=True, text=True, encoding="utf-8", check=True, timeout=20)
        module_data = json.loads(modules.stdout)
        module_list = module_data if isinstance(module_data, list) else [module_data]
        report["dwmapi_modules"] = module_list
        matching = [m for m in module_list if Path(m["FileName"]).resolve() == installed.resolve()]
        if len(matching) != 1:
            raise RuntimeError("Expected exactly one adapter module at the installation path")
        report["loaded_adapter_module"] = matching[0]
        verify_project_open(report,rpc,copy,expected)
        print(json.dumps({"status": report["status"], "pid": child.pid, "fixture": str(copy)}), flush=True)
    except Exception as exc:
        report.update(status="failed", failure=repr(exc))
        if child is not None:
            report["spawned_process_exit_code"] = child.poll()
        raise
    finally:
        save()


def prepare_deployment(args, out, report, rpc, save):
    """Original exact-owner preflight/termination, returning only after exit."""
    process = None
    try:
        before = snapshot()
        report["before"] = before
        if before["pid"] != args.pid:
            raise RuntimeError("Listener PID differs from explicit target")
        process = Process(args.pid)
        if process.path.resolve() != Path(before["path"]).resolve():
            raise RuntimeError("Process path differs from listener identity")
        info = rpc("sv_get_project_info")
        expected = json.loads(FIXTURE.read_bytes().rstrip(b"\0"))
        current_fixture = FIXTURE.resolve()
        if args.owned_report:
            prior_path = (ROOT / args.owned_report).resolve()
            if not prior_path.is_relative_to(ROOT / "captures"):
                raise RuntimeError("Ownership report must be below captures")
            prior = json.loads(prior_path.read_text(encoding="utf-8"))
            current_fixture = Path(prior["fixture"]["copy"]).resolve()
            if (prior.get("status") != "deployed_and_open_readback_passed"
                    or prior.get("creation_flags") != "DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP"
                    or prior.get("new_pid") != args.pid or prior.get("after") != before
                    or not current_fixture.is_relative_to(ROOT / "captures")
                    or prior["fixture"]["sha256"] != sha(FIXTURE)
                    or sha(current_fixture) != sha(FIXTURE)
                    or prior["installed_after_sha256"] != sha(process.path.with_name("dwmapi.dll"))):
                raise RuntimeError("Prior ownership does not match the live process, build or fixture")
            report["ownership"] = {"path": str(prior_path), "sha256": sha(prior_path),
                                   "verified_identity": before, "current_fixture": str(current_fixture)}
        if Path(info["fileName"]).resolve() != current_fixture or info["trackCount"] != len(expected["tracks"]):
            raise RuntimeError("Target is not the authorized sample or owned copy host")
        built = ROOT / "adapter/dwmapi.dll"
        installed = process.path.with_name("dwmapi.dll")
        report["built_sha256"] = sha(built)
        report["installed_before_sha256"] = sha(installed)
        shutil.copyfile(installed, out / "installed-before.dll")
        copy = out / "fixture" / "Sample Project.svp"
        copy.parent.mkdir()
        shutil.copyfile(FIXTURE, copy)
        report["fixture"] = {"source": str(FIXTURE), "copy": str(copy), "sha256": sha(FIXTURE)}
        if sha(copy) != sha(FIXTURE) or snapshot() != before or not process.state()[0]:
            raise RuntimeError("Host identity or fixture changed before deployment")
        save()

        # Hold the process object while opening the termination handle; never
        # stop by image name or target a PID read from an old session record.
        target = process.kernel.OpenProcess(0x00100001, False, args.pid)
        if not target:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            process.kernel.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
            process.kernel.TerminateProcess.restype = wintypes.BOOL
            if not process.kernel.TerminateProcess(target, 0):
                raise ctypes.WinError(ctypes.get_last_error())
            if process.state(5000)[0]:
                raise RuntimeError("Exact target has not exited; do not replace DLL")
        finally:
            process.kernel.CloseHandle(target)
        report["old_host_exited"] = True
        save()
        return process.path, built, installed, copy, expected
    finally:
        if process is not None:
            process.close()


if __name__ == "__main__":
    main()
