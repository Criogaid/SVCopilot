"""静态检查 tools 的全部 Python 导入语句；不加载音频依赖，也不连接宿主。"""

import sys
import unittest
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.tests.dependencies import graph, imports, module_files

TOOLS = Path(__file__).resolve().parents[1]
HOST_TOOLS = TOOLS.parents[1] / "tools"


class DependencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Keep the original graph intact, including json_records and the other host modules.
        cls.edges = graph(module_files(HOST_TOOLS) | module_files(TOOLS))

    def test_tuning_and_host_imports_share_one_tools_package(self):
        from tools import host, host_session, json_records, score

        for module, path in ((host, HOST_TOOLS / "host.py"),
                             (host_session, HOST_TOOLS / "host_session.py"),
                             (json_records, HOST_TOOLS / "json_records.py"),
                             (score, TOOLS / "score.py")):
            with self.subTest(module=module.__name__):
                self.assertEqual(Path(module.__file__).resolve(), path)
        self.assertIs(host.host, host_session)

    def test_existing_graph_check_reports_both_modules_and_lines(self):
        tools = Path(self.enterContext(TemporaryDirectory())) / "tools"
        tools.mkdir()
        (tools / "one.py").write_text("def f():\n    from . import two\n", encoding="utf-8")
        (tools / "two.py").write_text("import one\n", encoding="utf-8")
        case = DependencyTests("test_no_cycles_even_in_function_bodies")
        case.edges = graph(module_files(tools))
        with self.assertRaises(AssertionError) as failure:
            case.test_no_cycles_even_in_function_bodies()
        self.assertIn("tools.one:2", str(failure.exception))
        self.assertIn("tools.two:1", str(failure.exception))

    def test_nested_and_package_imports_are_edges(self):
        modules = {"tools.one", "tools.two", "tools.audio.three"}
        source = ("def f():\n    from tools import one as first\n"
                  "    from . import two\n    import two as second\n    import tools.audio.three\n")
        edges = list(imports(source, "tools", modules))
        self.assertIn(("tools.one", 2), edges)
        self.assertIn(("tools.two", 3), edges)
        self.assertIn(("tools.two", 4), edges)
        self.assertIn(("tools.audio.three", 5), edges)
        self.assertIn(("tools.one", 1), imports("from ..one import x", "tools.audio", modules))

    def test_no_cycles_even_in_function_bodies(self):
        local = {name: deps.keys() & self.edges.keys() for name, deps in self.edges.items()}
        try:
            TopologicalSorter(local).prepare()
        except CycleError as exc:
            cycle = list(reversed(exc.args[1]))
            steps = [f"{a}:{self.edges[a][b]}" for a, b in zip(cycle, cycle[1:])]
            self.fail(" -> ".join([*steps, cycle[-1]]))

    def test_standard_library_side_never_imports_audio_dependencies(self):
        allowed = sys.stdlib_module_names | {"tools"}
        for name, deps in self.edges.items():
            if name.startswith("tools.audio.") or name == "tools.audio":
                continue
            for dep, line in deps.items():
                if dep == "tools.audio" or dep.startswith("tools.audio."):
                    self.fail(f"{name}:{line} -> {dep}")
                self.assertIn(dep.split(".")[0], allowed, f"{name}:{line} -> {dep}")

    def test_shared_rules_do_not_load_workflows(self):
        foundations = {
            "json_records": set(),
            "project_clock": set(),
            "capture": {"project_clock"},
            "phrase_captions": {"capture", "project_clock"},
            "phrase_audio": {"capture", "phrase_captions", "project_clock"},
            "production_files": {"json_records"},
            "studio_plan": {"json_records", "production_files", "project_clock"},
            "performance": {"json_records", "project_clock"},
        }
        for name, allowed in foundations.items():
            deps = self.edges["tools." + name]
            local = {dep.removeprefix("tools.") for dep in deps if dep.startswith("tools.")}
            self.assertFalse(local - allowed, f"{name} -> {sorted(local - allowed)}")
        for name, deps in self.edges.items():
            self.assertNotIn("tools.phrase_review", deps, name)
        self.assertNotIn("tools.production", self.edges["tools.studio_post"])
