"""离线回归入口。只读仓库，不安装 DLL、不启动 SV2、不加载真实歌曲或模型。"""

import argparse
import ast
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit

from tools.json_records import read
from tools.sv_mcp_proxy import PROXY_TOOLS

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "server/src/sv_mcp.c"
SNAPSHOT = "tools/sv_mcp_snapshot.json"


def native_manifest(source: str):
    """只认当前 g_tools 的字面量和三个表内宏。其他写法报错，不能替代编译后的协议测试。"""
    source = source.replace("\\\n", "")
    macros = dict(re.findall(r"^#define (\w+)(?:\([^)]*\))?[ \t]+(.+)$", source, re.M))
    table = source.split("static const Tool g_tools[] = {", 1)[1].split("\n};", 1)[0]
    entries = []
    while table.strip():
        row = re.match(r'\s*\{\s*("sv_\w+".*?),\s*(tool_\w+),\s*(ANNOT(?:_READ)?)\((.*?)\)\s*},', table, re.S)
        if not row:
            raise ValueError(f"不能解析 g_tools: {table.strip()[:60]}")
        fields, handler, macro, args = row.groups()
        # 表内的相邻 C 字符串也是合法的 Python 字面量，无需执行 C 或宏。
        fields = fields.replace(" TIMING_FIELDS ", f' {macros["TIMING_FIELDS"]} ')
        name, description, schema = ast.literal_eval(f"({fields})")
        if handler != "tool_" + name[3:]:
            raise ValueError(f"{name} 与处理函数 {handler} 不匹配")
        if macro == "ANNOT_READ":
            args = macros[macro].removeprefix("ANNOT(").removesuffix(")").replace("title", args)
        params = dict(zip(("title", "ro", "destructive", "idempotent"), ast.literal_eval(f"({args},)"), strict=True))
        tokens = re.findall(r'"(?:[^"\\]|\\.)*"|\w+', macros["ANNOT"])
        annotations = "".join(json.loads(t) if t.startswith('"') else params[t] for t in tokens)
        entries.append({"name": name, "description": description, "inputSchema": json.loads(schema),
                        "annotations": json.loads(annotations)})
        table = table[row.end():]
    return {"serverInfo": {"name": ast.literal_eval(macros["MCP_SERVER_NAME"]),
                           "version": ast.literal_eval(macros["MCP_SERVER_VERSION"])},
            "instructions": ast.literal_eval(macros["MCP_INSTRUCTIONS"]), "tools": entries}


def check_snapshot(root: Path):
    try:
        native = native_manifest((root / SOURCE).read_text(encoding="utf-8-sig"))
    except (ValueError, SyntaxError, IndexError, KeyError, TypeError) as exc:
        raise ValueError(f"{SOURCE}: {exc}") from exc
    names = [t["name"] for t in native["tools"]]
    if not names or len(names) != len(set(names)):
        raise ValueError(f"{SOURCE}: g_tools 为空或有重复项: {names}")
    try:
        snapshot = read(root / SNAPSHOT)
        if not isinstance(snapshot, dict) or snapshot.keys() != native.keys():
            raise ValueError("顶层字段应为 serverInfo, instructions, tools")
        for key in ("serverInfo", "instructions"):
            if snapshot[key] != native[key]:
                raise ValueError(f"{key} 不一致")
        stored = [t["name"] for t in snapshot["tools"]]
        if stored != names:
            raise ValueError(f"工具或顺序不一致: {stored}，预期 {names}")
        for expected, actual in zip(native["tools"], snapshot["tools"]):
            for key in sorted(expected.keys() | actual.keys()):
                if key not in expected or key not in actual or (
                    json.dumps(expected[key], sort_keys=True) != json.dumps(actual[key], sort_keys=True)
                ):
                    raise ValueError(f"{expected['name']}.{key} 不一致")
    except (ValueError, KeyError, TypeError) as exc:
        raise ValueError(f"{SNAPSHOT} ↔ {SOURCE}: {exc}") from exc
    return set(names)


def check_document(root: Path, path: Path, native: set[str]):
    rel = path.relative_to(root).as_posix()
    text = path.read_text(encoding="utf-8-sig")
    if path.name == "SKILL.md":
        header = re.match(r"---\n(.*?)\n---\n", text, re.S)
        if (not header or re.findall(r"^name:[ \t]*(.*)$", header[1], re.M) != [path.parent.name]
                or not re.search(r"^description:[ \t]*\S", header[1], re.M) or not text[header.end():].strip()):
            raise ValueError(f"{rel}: 需要与目录一致的 name、非空 description 和正文")

    # 两份开发文档的其余位置还引用 sv_* C 函数，不能当作 MCP 工具。
    internal = rel in ("server/README.md", "AGENTS.md")
    if internal:
        listed = re.findall(r"`(sv_\w+)`", text.partition("\n\n")[2].partition("\n\n")[0])
    elif rel == "README.md":
        listed = re.findall(r"^\|\s*`(sv_\w+)`\s*\|", text, re.M)
    elif rel == "docs/mcp-tools.md":
        listed = re.findall(r"^## +`(sv_\w+)`", text, re.M)
    else:
        listed = None
    if listed is not None and Counter(listed) != Counter(native):
        extra = list((Counter(listed) - Counter(native)).elements())
        raise ValueError(f"{rel} ↔ {SOURCE}: 工具缺少 {sorted(native - set(listed))}，多出或重复 {extra}")

    tools = native | {t["name"] for t in PROXY_TOOLS}
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
            continue
        if fenced:
            continue
        if not internal:
            for name in re.findall(r"`(sv_\w+)(?=[`. ])", line):
                if name not in tools:
                    raise ValueError(f"{rel}:{number}: 未知 MCP 工具 {name}")
        for link in re.findall(r"\]\(([^)]+)\)", line):
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            local = unquote(url.path)
            target = (path.parent / local).resolve() if local else path
            if not target.is_relative_to(root) or not target.exists():
                raise ValueError(f"{rel}:{number}: 断链 {link}")
            if url.fragment and target.suffix == ".md":
                titles = re.findall(r"^#{1,6} +(.+)$", target.read_text(encoding="utf-8-sig"), re.M)
                anchors = {re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-") for title in titles}
                if unquote(url.fragment) not in anchors:
                    raise ValueError(f"{rel}:{number}: 标题不存在 {link}")


def check_repository(root: Path):
    native = check_snapshot(root)
    skills = root / "tuning/.agents/skills"
    folders = [d for d in skills.iterdir() if d.is_dir() and not d.name.startswith(".")]
    if not folders:
        raise ValueError(f"{skills}: 没有技能入口")
    paths = {root / f for f in ("README.md", "AGENTS.md", "server/README.md", "docs/mcp-tools.md",
                                "tuning/README.md", "tuning/AGENTS.md")}
    paths.update(d / "SKILL.md" for d in folders)
    paths.update(skills.rglob("*.md"))
    for folder in ("docs", "tuning/docs"):
        paths.update((root / folder).rglob("*.md"))
    for path in sorted(paths):
        check_document(root, path, native)
    print(f"静态核对：{len(native)} 个原生工具与快照，{len(folders)} 个技能，{len(paths)} 份文档", flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mcp", action="store_true", help="另跑预构建的 Windows 假宿主协议测试")
    args = parser.parse_args(argv)
    print("未验：实机、外部模型、真实歌曲。音频与 Lua 环境另跑 tuning/.venv 全量回归；skipped 不计通过。", flush=True)
    if not args.mcp:
        print("未验：假宿主协议（先运行 server/build.bat，再加 --mcp）。", flush=True)
    try:
        if os.environ.get("_SV2_CHECK_OFFLINE"):
            raise ValueError("拒绝递归调用 tools.check_offline")
        check_repository(ROOT)
        # 两层各有同名的 tools 包，必须分开在各自目录里跑。
        layers = (ROOT, ROOT / "tuning")
        for layer in layers:
            if not (layer / "tools/tests/test_dependencies.py").is_file():
                raise ValueError(f"缺少 {(layer / 'tools/tests/test_dependencies.py').relative_to(ROOT).as_posix()}")
        env = {**os.environ, "_SV2_CHECK_OFFLINE": "1"}
        python = [sys.executable, "-B", "-E", "-S", "-X", "utf8"]
        print("依赖图与离线行为测试（-S，不加载 site-packages）", flush=True)
        for layer in layers:
            print(f"测试：{layer.relative_to(ROOT).as_posix()}/tools/tests", flush=True)
            subprocess.run([*python, "-m", "unittest", "discover", "-s", "tools/tests", "-t", "."],
                           cwd=layer, env=env, check=True)
        if args.mcp:
            for binary in ("server/dwmapi.dll", "server/build/synthv-studio.exe"):
                if not (ROOT / binary).is_file():
                    raise ValueError(f"缺少 {binary}，请先运行 server/build.bat")
            print("假宿主协议与运行时快照", flush=True)
            subprocess.run([*python, "server/tests/test_mcp.py"], cwd=ROOT, env=env, check=True)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        print(f"离线检查失败：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
