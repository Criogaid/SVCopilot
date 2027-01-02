"""离线门槛的故障样本全部放在临时目录，不在测试内再次跑整套发现。"""

import io
import json
import os
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from functools import cached_property
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools import check_offline as gate


class OfflineChecks(unittest.TestCase):
    @cached_property
    def root(self) -> Path:
        return Path(self.enterContext(TemporaryDirectory())).resolve()

    def put(self, name: str, content: str) -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        _ = path.write_text(content, encoding="utf-8")
        return path

    def test_repository_contracts(self):
        with redirect_stdout(io.StringIO()):
            gate.check_repository(gate.ROOT)

    def test_snapshot_drift_including_non_name_fields(self):
        self.put(gate.SOURCE, (gate.ROOT / gate.SOURCE).read_text(encoding="utf-8"))
        source = (gate.ROOT / gate.SNAPSHOT).read_text(encoding="utf-8")
        for field in ("name", "inputSchema", "annotations", "description"):
            with self.subTest(field=field):
                data = json.loads(source)
                tool = next(t for t in data["tools"] if t["name"] == "sv_eval")
                tool[field] = "sv_wrong"
                self.put(gate.SNAPSHOT, json.dumps(data))
                with self.assertRaises(ValueError) as failure:
                    gate.check_snapshot(self.root)
                message = str(failure.exception)
                self.assertIn(gate.SOURCE, message)
                self.assertIn(gate.SNAPSHOT, message)
                self.assertIn("sv_wrong" if field == "name" else "sv_eval." + field, message)

    def test_doc_catalog_and_skill_tool_references(self):
        path = self.put("docs/mcp-tools.md", "## `sv_typo`\n")
        with self.assertRaisesRegex(ValueError, "docs/mcp-tools.md.*sv_eval.*sv_typo"):
            gate.check_document(self.root, path, {"sv_eval"})
        name = "tuning/.agents/skills/sv-test/SKILL.md"
        header = "---\nname: sv-test\ndescription: 例\n---\n"
        path = self.put(name, header + "`sv_instances`、`sv_eval.file`\n")
        gate.check_document(self.root, path, {"sv_eval"})
        for text, error in ((header + "`sv_typo`", "SKILL.md:5.*sv_typo"),
                            (header.replace("sv-test", "other") + "正文", "SKILL.md.*name"),
                            (header.replace("例", "") + "正文", "SKILL.md.*description")):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, error):
                gate.check_document(self.root, self.put(name, text), {"sv_eval"})

    def test_relative_links_and_headings(self):
        self.put("docs/章节.md", "## Test：例\n")
        path = self.put("docs/入口.md", "[页](章节.md#test例)\n[外部](https://invalid.example)\n")
        gate.check_document(self.root, path, set())
        for target in ("不存在.md", "章节.md#错误"):
            with self.subTest(target=target), self.assertRaisesRegex(ValueError, f"docs/入口.md:2.*{target}"):
                path.write_text(f"# 入口\n[页]({target})\n", encoding="utf-8")
                gate.check_document(self.root, path, set())

    def mock_discovery(self):
        self.enterContext(patch.object(gate, "ROOT", self.root))
        self.enterContext(patch.object(gate, "check_repository"))
        self.enterContext(patch.dict(os.environ, {"_SV2_CHECK_OFFLINE": ""}))
        self.enterContext(redirect_stdout(io.StringIO()))
        errors = self.enterContext(redirect_stderr(io.StringIO()))
        return self.enterContext(patch.object(subprocess, "run")), errors

    def test_discovery_requires_both_dependency_checks_before_starting(self):
        run, errors = self.mock_discovery()
        paths = ("tools/tests/test_dependencies.py", "tuning/tools/tests/test_dependencies.py")
        for missing, present in (paths, paths[::-1]):
            with self.subTest(missing=missing):
                entry = self.put(present, "")
                start = errors.tell()
                self.assertNotEqual(gate.main([]), 0)
                self.assertIn(f"缺少 {missing}", errors.getvalue()[start:])
                run.assert_not_called()
                entry.unlink()

    def test_discovery_is_isolated_and_cannot_recurse(self):
        self.put("tools/tests/test_dependencies.py", "")
        self.put("tuning/tools/tests/test_dependencies.py", "")
        run, _ = self.mock_discovery()
        self.assertEqual(gate.main([]), 0)
        self.assertEqual([c.kwargs["cwd"] for c in run.call_args_list], [self.root, self.root / "tuning"])
        for call in run.call_args_list:
            self.assertEqual(call.args[0], [sys.executable, "-B", "-E", "-S", "-X", "utf8",
                                            "-m", "unittest", "discover", "-s", "tools/tests", "-t", "."])
            self.assertTrue(call.kwargs["check"])
            with patch.dict(os.environ, call.kwargs["env"]):
                self.assertNotEqual(gate.main([]), 0)
            self.assertEqual(run.call_count, 2)

        self.assertNotEqual(gate.main(["--mcp"]), 0)  # 明确要求假宿主但未构建不能算通过
        for binary in ("server/dwmapi.dll", "server/build/synthv-studio.exe"):
            self.put(binary, "")
        self.assertEqual(gate.main(["--mcp"]), 0)
        self.assertEqual(run.call_args.args[0][-1], "server/tests/test_mcp.py")
        run.side_effect = subprocess.CalledProcessError(1, "unittest")
        self.assertNotEqual(gate.main([]), 0)
