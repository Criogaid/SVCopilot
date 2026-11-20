"""宿主升级后，重新定位 mcp/server/src/sv_lua.c 里依赖版本的常量，并与源码里的现值对照。

做法：启动一个专用宿主，读出它的内存镜像，然后
  - 版本身份、脚本环境构造函数、虚表、析构和执行入口：由 locate_script_env.py 从镜像里定位；
  - 应用程序单例、它的虚表、文档虚表：在运行中的宿主里搜索。镜像可写区里的某个全局指针，沿
    sv_lua.c 里的对象内偏移走到一个对象 D，且 D 的脚本管理器指回 D，这个指针就是应用程序单例。
对象内偏移取自 sv_lua.c，本工具不重新推导；偏移变了时搜索会找不到，需要按 mcp/server/README.md 反汇编核对。

用法：
  python mcp/tools/reverify_host.py            只对照并报告
  python mcp/tools/reverify_host.py --write    把新值写回 sv_lua.c，重新构建，再跑实机检查
运行前不能有其它宿主在运行；已安装的 dwmapi.dll 不需要是最新的。
"""
import re
import struct
import subprocess
import sys
import time
from pathlib import Path

import numpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
from dump_host_image import dump_image, kernel32, open_process, read  # noqa: E402
from host_session import start_host, stop_host  # noqa: E402
from locate_script_env import locate  # noqa: E402

SOURCE = ROOT / "mcp" / "server" / "src" / "sv_lua.c"
# 只用于认出文档对象，sv_lua.c 不需要：文档 -> 脚本管理器 -> 文档。
DOCUMENT_FIELD_SCRIPT_MANAGER = 0x6F8
MANAGER_FIELD_DOCUMENT = 0x18
SECTION_WRITABLE = 0x80000000
USER_ADDRESS_LIMIT = 0x7FFFFFFFFFFF
PROJECT_WAIT_SECONDS = 90


def source_constants(text):
    """sv_lua.c 里的 #define 整数和 BYTES_* 数组。"""
    values = {name: int(value, 16) for name, value in re.findall(r"#define (\w+)\s+(0x[0-9a-fA-F]+)u?\b", text)}
    for name, body in re.findall(r"static const uint8_t (BYTES_\w+)\[\] = \{(.*?)\};", text, re.S):
        values[name] = bytes(int(item, 16) for item in re.findall(r"0x[0-9a-fA-F]{2}", body))
    return values


def writable_ranges(image):
    pe = struct.unpack_from("<I", image, 0x3C)[0]
    count, optional_size = struct.unpack_from("<H", image, pe + 6)[0], struct.unpack_from("<H", image, pe + 20)[0]
    table = pe + 24 + optional_size
    for index in range(count):
        size, rva = struct.unpack_from("<II", image, table + 40 * index + 8)
        if struct.unpack_from("<I", image, table + 40 * index + 36)[0] & SECTION_WRITABLE:
            yield rva, min(size, len(image) - rva)


def find_application(process, base, image, offsets):
    """返回 {常量名: RVA}；找不到或不唯一时返回 None 和原因。"""
    def pointer(address):
        data = read(process, address, 8) if address and address % 8 == 0 else None
        return struct.unpack("<Q", data)[0] if data else None

    def in_image(address):
        return address is not None and base <= address < base + len(image)

    matches = set()
    for rva, size in writable_ranges(image):
        words = numpy.frombuffer(image, dtype="<u8", count=size // 8, offset=rva)
        outside = (words > 0x10000) & (words < USER_ADDRESS_LIMIT) & (words % 16 == 0) \
            & ((words < base) | (words >= base + len(image)))
        for index in numpy.flatnonzero(outside):
            app = int(words[index])
            head = read(process, app, offsets["APP_FIELD_WINDOW_COUNT"] + 4)
            if head is None or not in_image(struct.unpack_from("<Q", head)[0]):
                continue
            count = struct.unpack_from("<i", head, offsets["APP_FIELD_WINDOW_COUNT"])[0]
            if not 1 <= count <= 64:
                continue
            holder = pointer(struct.unpack_from("<Q", head, offsets["APP_FIELD_WINDOWS"])[0] + 8 * (count - 1))
            window = pointer((holder or 0) + offsets["HOLDER_FIELD_WINDOW"]) if holder else None
            document = pointer(window + offsets["WINDOW_FIELD_DOCUMENT"]) if window else None
            manager = pointer(document + DOCUMENT_FIELD_SCRIPT_MANAGER) if document else None
            if not manager or pointer(manager + MANAGER_FIELD_DOCUMENT) != document:
                continue
            document_vtable = pointer(document)
            if in_image(document_vtable):
                matches.add((rva + 8 * int(index), struct.unpack_from("<Q", head)[0] - base, document_vtable - base))
    if len(matches) != 1:
        return None, f"expected exactly one application singleton, found {len(matches)}"
    instance, app_vtable, document_vtable = matches.pop()
    return {"RVA_APP_INSTANCE": instance, "RVA_APP_VTABLE": app_vtable, "RVA_DOCUMENT_VTABLE": document_vtable}, None


def inspect_host(current):
    host, info = start_host()
    try:
        base = int(info["imageBase"], 16)
        process = open_process(host.pid)
        time.sleep(10)   # 等宿主完成启动期初始化，再读取已解包的代码
        image, _ = dump_image(process, base)
        found = locate(image)
        deadline = time.time() + PROJECT_WAIT_SECONDS
        while True:   # 工程窗口出现得比主窗口晚
            application, problem = find_application(process, base, dump_image(process, base)[0], current)
            if application or time.time() > deadline:
                break
            time.sleep(3)
        kernel32.CloseHandle(process)
        return info, {**found, **(application or {})}, problem
    finally:
        print("host exit code", stop_host(host))


def show(value):
    return value.hex(" ") if isinstance(value, bytes) else f"{value:#x}"


def rewrite(text, name, value):
    if isinstance(value, bytes):
        body = ",".join(f"0x{byte:02x}" for byte in value)
        return re.sub(rf"(static const uint8_t {name}\[\] = \{{).*?(\}};)", rf"\1\n    {body} \2", text, flags=re.S)
    return re.sub(rf"(#define {name}\s+)0x[0-9a-fA-F]+", lambda match: f"{match.group(1)}{value:#010x}", text)


def main():
    text = SOURCE.read_text(encoding="utf-8")
    current = source_constants(text)
    info, found, problem = inspect_host(current)
    print(f"host product version {info['productVersion']}")
    changed = {name: value for name, value in found.items() if current[name] != value}
    for name, value in found.items():
        print(f"  {'CHANGED' if name in changed else 'same   '} {name}: {show(current[name])}"
              + (f" -> {show(value)}" if name in changed else ""))
    if problem:
        print(f"NOT LOCATED: application singleton and document vtable ({problem}); see mcp/server/README.md")
        return 1
    if not changed:
        print("sv_lua.c matches this host.")
        return 0
    if "--write" not in sys.argv[1:]:
        print("Run again with --write to update sv_lua.c, rebuild and run the live check.")
        return 1
    for name, value in changed.items():
        text = rewrite(text, name, value)
    SOURCE.write_text(text, encoding="utf-8", newline="\n")
    subprocess.run(["cmd.exe", "/c", "build.bat"], cwd=ROOT / "mcp" / "server", check=True)
    return subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "mcp" / "server" / "tests" / "live_check.py")]).returncode


if __name__ == "__main__":
    sys.exit(main())
