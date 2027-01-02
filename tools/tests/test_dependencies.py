"""顶层工具和服务端不得反向依赖调音工作区。"""

import unittest
from pathlib import Path

from tools.tests.dependencies import graph, module_files, module_names

ROOT = Path(__file__).resolve().parents[2]


class LayerTests(unittest.TestCase):
    def test_tuning_does_not_shadow_host_modules(self):
        host = module_names(module_files(ROOT / "tools"))
        tuning = module_names(module_files(ROOT / "tuning/tools"))
        self.assertEqual((host & tuning) - {"tools"}, set())

    def test_host_and_server_do_not_import_tuning(self):
        sources = module_files(ROOT / "tools", include_tests=True)
        sources.update(module_files(ROOT / "server", include_tests=True))
        tuning = module_files(ROOT / "tuning/tools", include_tests=True)
        private = module_names(tuning) - module_names(sources)
        for name, deps in graph(sources, private).items():
            for dep, line in deps.items():
                if dep.split(".")[0] == "tuning" or dep in private or f"tools.{dep}" in private:
                    self.fail(f"{sources[name].relative_to(ROOT)}:{line} -> {dep}")
