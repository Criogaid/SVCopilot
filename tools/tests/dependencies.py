"""静态读取两层共用的 Python 导入关系，包括脚本模式下的裸导入。"""

import ast
from collections.abc import Iterable, Iterator, Mapping, Set
from importlib.util import resolve_name
from pathlib import Path


def module_files(folder: Path, *, include_tests: bool = False) -> dict[str, Path]:
    paths: dict[str, Path] = {}
    for path in folder.rglob("*.py"):
        parts = path.relative_to(folder.parent).with_suffix("").parts
        if not include_tests and parts[1] == "tests":
            continue
        name = ".".join(parts[:-1] if parts[-1] == "__init__" else parts)
        paths[name] = path
    return paths


def module_names(paths: Mapping[str, Path]) -> set[str]:
    # Namespace packages such as tools.audio have no __init__.py.
    return set(paths) | {name.rpartition(".")[0] for name in paths if "." in name}


def imports(source: str, package: str, modules: Set[str]) -> Iterator[tuple[str, int]]:
    """包括函数、条件与 try 内的导入，以及脚本模式下同目录的裸导入。"""
    def absolute(name: str) -> str:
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


def graph(paths: Mapping[str, Path], extra_modules: Iterable[str] = ()) -> dict[str, dict[str, int]]:
    modules = module_names(paths).union(extra_modules)
    result: dict[str, dict[str, int]] = {}
    for name, path in paths.items():
        package = name if path.stem == "__init__" else name.rpartition(".")[0]
        result[name] = dict(imports(path.read_text(encoding="utf-8-sig"), package, modules))
    return result
