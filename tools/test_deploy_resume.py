"""Disposable-files-only checks for aborted deployment recovery guards."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import deploy_abi_read_fixes as deploy
from revalidate_sample_reads import sha


class ResumeGuards(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="sv2-deploy-resume-")
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name).resolve()
        capture = self.root / "captures"
        capture.mkdir()
        (self.root / "adapter").mkdir()
        (self.root / "installed").mkdir()
        self.source = self.root / "sample.svp"
        self.source.write_bytes(b'{"tracks":[]}\0')
        built = self.root / "adapter/dwmapi.dll"
        built.write_bytes(b"new")
        installed = self.root / "installed/dwmapi.dll"
        installed.write_bytes(b"old")
        self.executable = self.root / "installed/synthv-studio.exe"
        before = {"pid": 123, "path": str(self.executable), "started": "exact-start"}
        owned = capture / "owned.json"
        self.write(owned, {"after": before, "new_pid": 123, "status": "deployed_and_open_readback_passed",
                           "creation_flags": "DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP"})
        prior_dir = capture / "failed"
        prior_dir.mkdir()
        (prior_dir / "installed-before.dll").write_bytes(b"old")
        (prior_dir / "sample.svp").write_bytes(self.source.read_bytes())
        self.failed = prior_dir / "report.json"
        self.prior = {"status": "failed", "before": before,
                      "failure": "RuntimeError('Exact target has not exited; do not replace DLL')",
                      "ownership": {"path": str(owned), "sha256": sha(owned)},
                      "built_sha256": sha(built), "installed_before_sha256": sha(installed), "build_logs": [],
                      "fixture": {"copy": str(prior_dir / "sample.svp"), "sha256": sha(self.source)}}
        self.write(self.failed, self.prior)
        self.out = capture / "resumed"
        self.out.mkdir()
        self.args = SimpleNamespace(resume_report=self.failed, pid=123)
        self.report = {"build_logs": []}
        for name, value in (("ROOT", self.root), ("FIXTURE", self.source)):
            patcher = patch.object(deploy, name, value)
            patcher.start(); self.addCleanup(patcher.stop)

    @staticmethod
    def write(path, value):
        path.write_text(json.dumps(value), encoding="utf-8")

    @staticmethod
    def missing(code):
        error = OSError("synthetic Win32 error")
        error.winerror = code
        return error

    def test_live_process_refused_without_copy(self):
        target = SimpleNamespace(state=lambda: (True, None), close=lambda: None)
        with patch.object(deploy, "Process", return_value=target), patch.object(deploy.subprocess, "run") as command:
            with self.assertRaisesRegex(RuntimeError, "still exists and is live"):
                deploy.resume_after_exit(self.args, self.out, self.report)
            command.assert_not_called()
        self.assertFalse((self.out / "fixture").exists())

    def test_access_error_is_not_terminal(self):
        with patch.object(deploy, "Process", side_effect=self.missing(5)):
            with self.assertRaises(OSError):
                deploy.resume_after_exit(self.args, self.out, self.report)
        self.assertFalse((self.out / "fixture").exists())

    def test_missing_pid_and_empty_port_allows_preparation_only(self):
        with patch.object(deploy, "Process", side_effect=self.missing(87)), \
             patch.object(deploy.subprocess, "run", return_value=SimpleNamespace(stdout="0\n")):
            executable, built, installed, copy, expected = deploy.resume_after_exit(self.args, self.out, self.report)
        self.assertEqual(executable, self.executable)
        self.assertEqual(built.read_bytes(), b"new")
        self.assertEqual(installed.read_bytes(), b"old")  # helper must not deploy/spawn
        self.assertEqual(copy.read_bytes(), self.source.read_bytes())
        self.assertEqual(expected, {"tracks": []})
        self.assertEqual(self.report["resumed_from"]["terminal_evidence"]["winerror"], 87)

    def test_occupied_port_refused(self):
        with patch.object(deploy, "Process", side_effect=self.missing(87)), \
             patch.object(deploy.subprocess, "run", return_value=SimpleNamespace(stdout="1\n")):
            with self.assertRaisesRegex(RuntimeError, "RPC port is occupied"):
                deploy.resume_after_exit(self.args, self.out, self.report)
        self.assertFalse((self.out / "fixture").exists())

    def test_changed_installed_dll_refused(self):
        (self.root / "installed/dwmapi.dll").write_bytes(b"different")
        with patch.object(deploy, "Process", side_effect=self.missing(87)), \
             patch.object(deploy.subprocess, "run", return_value=SimpleNamespace(stdout="0\n")):
            with self.assertRaisesRegex(RuntimeError, "changed since"):
                deploy.resume_after_exit(self.args, self.out, self.report)
        self.assertFalse((self.out / "fixture").exists())

    def test_already_spawned_report_refused(self):
        self.prior["new_pid"] = 456
        self.write(self.failed, self.prior)
        with patch.object(deploy, "Process") as process:
            with self.assertRaisesRegex(RuntimeError, "exact failed pre-copy"):
                deploy.resume_after_exit(self.args, self.out, self.report)
            process.assert_not_called()

    def exited_args(self):
        path = self.root / 'captures/owned.json'
        record = json.loads(path.read_text(encoding='utf-8'))
        record.update(installed_after_sha256=sha(self.root / 'installed/dwmapi.dll'),
                      fixture={'copy': self.prior['fixture']['copy'], 'sha256': sha(self.source)})
        self.write(path, record)
        return SimpleNamespace(owned_report=path, pid=123)

    def test_exited_owner_refuses_live_process(self):
        args = self.exited_args()
        target = SimpleNamespace(state=lambda: (True, None), close=lambda: None)
        with patch.object(deploy, 'Process', return_value=target), patch.object(deploy.subprocess, 'run') as command:
            with self.assertRaisesRegex(RuntimeError, 'still exists and is live'):
                deploy.replace_exited_owned(args, self.out, self.report)
            command.assert_not_called()
        self.assertFalse((self.out / 'fixture').exists())

    def test_exited_owner_access_error_is_not_exit(self):
        args = self.exited_args()
        with patch.object(deploy, 'Process', side_effect=self.missing(5)):
            with self.assertRaises(OSError):
                deploy.replace_exited_owned(args, self.out, self.report)
        self.assertFalse((self.out / 'fixture').exists())

    def test_exited_owner_empty_port_prepares_only(self):
        args = self.exited_args()
        with patch.object(deploy, 'Process', side_effect=self.missing(87)), patch.object(deploy.subprocess, 'run', return_value=SimpleNamespace(stdout='0\n')):
            executable, built, installed, copy, expected = deploy.replace_exited_owned(args, self.out, self.report)
        self.assertEqual(installed.read_bytes(), b'old')
        self.assertEqual(built.read_bytes(), b'new')
        self.assertEqual(copy.read_bytes(), self.source.read_bytes())
        self.assertEqual(expected, {'tracks': []})
        self.assertEqual(self.report['ownership']['verified_terminal']['winerror'], 87)

    def test_exited_owner_rejects_occupied_port(self):
        args = self.exited_args()
        with patch.object(deploy, 'Process', side_effect=self.missing(87)), patch.object(deploy.subprocess, 'run', return_value=SimpleNamespace(stdout='1\n')):
            with self.assertRaisesRegex(RuntimeError, 'RPC port is occupied'):
                deploy.replace_exited_owned(args, self.out, self.report)
        self.assertFalse((self.out / 'fixture').exists())

    def test_exited_owner_changed_hash_refused(self):
        args = self.exited_args()
        (self.root / 'installed/dwmapi.dll').write_bytes(b'changed')
        with patch.object(deploy, 'Process', side_effect=self.missing(87)), patch.object(deploy.subprocess, 'run', return_value=SimpleNamespace(stdout='0\n')):
            with self.assertRaisesRegex(RuntimeError, 'changed since deployment'):
                deploy.replace_exited_owned(args, self.out, self.report)
        self.assertFalse((self.out / 'fixture').exists())

    def open_args(self):
        (self.root/'adapter/dwmapi.dll').write_bytes(b'old')
        self.open_prior={
            'status':'failed','new_pid':123,'after_spawn':self.prior['before'],
            'creation_flags':'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP',
            'spawned_process_exit_code':None,'installed_after_sha256':sha(self.root/'installed/dwmapi.dll'),
            'fixture':self.prior['fixture'],'build_logs':[], 'dwmapi_modules':[],
            'loaded_adapter_module':{},'deployment_utc':'original',
            'calls':[{'request':{'method':'ui.open_project'},'http_status':200,
                      'response':json.dumps({'error':{'code':-32000,'message':'open failed (sdkCode -5)'}})}]}
        self.write(self.failed,self.open_prior)
        return SimpleNamespace(resume_open_report=self.failed,pid=123)

    def test_open_resume_requires_completed_refusal(self):
        args=self.open_args();self.open_prior['calls'][0].pop('response');self.write(self.failed,self.open_prior)
        with patch.object(deploy,'Process') as process:
            with self.assertRaisesRegex(RuntimeError,'terminal NOT_READY'):
                deploy.resume_owned_open(args,self.report,lambda *a,**k:self.fail('unexpected RPC'))
            process.assert_not_called()

    def test_open_resume_rejects_pid_reuse_before_rpc(self):
        args=self.open_args();identity=self.prior['before'];closed=[]
        target=SimpleNamespace(path=self.executable,state=lambda:(True,None),close=lambda:closed.append(True))
        with patch.object(deploy,'Process',return_value=target),patch.object(deploy,'snapshot',side_effect=[identity,{**identity,'started':'replacement'}]):
            with self.assertRaisesRegex(RuntimeError,'identity changed'):
                deploy.resume_owned_open(args,self.report,lambda *a,**k:self.fail('unexpected RPC'))
        self.assertEqual(closed,[True])

    def test_open_resume_requires_unchanged_deployed_artifact(self):
        args=self.open_args();(self.root/'installed/dwmapi.dll').write_bytes(b'changed')
        target=SimpleNamespace(path=self.executable,state=lambda:(True,None),close=lambda:None)
        with patch.object(deploy,'Process',return_value=target),patch.object(deploy,'snapshot',return_value=self.prior['before']):
            with self.assertRaisesRegex(RuntimeError,'build or fixture changed'):
                deploy.resume_owned_open(args,self.report,lambda *a,**k:self.fail('unexpected RPC'))

    def test_open_resume_reads_prerequisite_and_opens_once_without_redeploy(self):
        args=self.open_args();calls=[]
        target=SimpleNamespace(path=self.executable,state=lambda:(True,None),close=lambda:None)
        def rpc(method,params=None,timeout=5):
            calls.append(method)
            return {'fileName':self.prior['fixture']['copy'],'trackCount':0} if method=='sv_get_project_info' else {'status':'ok'}
        with patch.object(deploy,'Process',return_value=target),patch.object(deploy,'snapshot',return_value=self.prior['before']),patch.object(deploy.subprocess,'Popen') as spawn:
            deploy.resume_owned_open(args,self.report,rpc);spawn.assert_not_called()
        self.assertEqual(calls,['sv_get_project_info','ui.open_project','sv_get_project_info'])
        self.assertEqual(self.report['status'],'deployed_and_open_readback_passed')
        self.assertEqual((self.root/'installed/dwmapi.dll').read_bytes(),b'old')


if __name__ == "__main__":
    unittest.main()
