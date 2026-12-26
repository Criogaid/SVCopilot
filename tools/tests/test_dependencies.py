"""静态检查 tools 的全部 Python 导入语句；不加载音频依赖，也不连接宿主。"""

import ast
import sys
import unittest
from graphlib import CycleError, TopologicalSorter
from importlib.util import resolve_name
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]


def imports(source, package, modules):
    """包括函数、条件与 try 内的导入，以及脚本模式下同目录的裸导入。"""
    def absolute(name):
        sibling = f"{package}.{name}"
        return sibling if sibling in modules else name

    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            for item in node.names:
                yield absolute(item.name), node.lineno
        elif isinstance(node, ast.ImportFrom):
            name = node.module or ""
            base = resolve_name("." * node.level + name, package) if node.level else absolute(name)
            yield base, node.lineno
            for item in node.names:
                child = f"{base}.{item.name}"
                if child in modules:
                    yield child, node.lineno


def graph():
    paths = {}
    for path in TOOLS.rglob("*.py"):
        parts = path.relative_to(TOOLS.parent).with_suffix("").parts
        if parts[1] == "tests":
            continue
        name = ".".join(parts[:-1] if parts[-1] == "__init__" else parts)
        paths[name] = path
    modules = set(paths) | {"tools", "tools.audio"}
    result = {}
    for name, path in paths.items():
        package = name if path.stem == "__init__" else name.rpartition(".")[0]
        result[name] = dict(imports(path.read_text(encoding="utf-8-sig"), package, modules))
    return result


class DependencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.edges = graph()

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
