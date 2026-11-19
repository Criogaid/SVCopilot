"""在宿主内存镜像里定位 Lua 脚本环境，输出 mcp/src/sv_lua.c 需要核对的值。

输入是 dump_host_image.py 生成的镜像（文件偏移等于 RVA）。定位方法不依赖具体地址：
  1. 找到唯一的字符串 "SV"（脚本里的全局对象名）；
  2. 找到用 `lea r8, [rip+...]` 引用它的指令，所在函数就是 Lua 脚本环境的构造函数；
  3. 构造函数开头的 `lea rax, [rip+...]; mov [rsi], rax` 给出虚表，虚表槽 0 和 9 是析构和执行源码。
应用程序单例和工程文档的定位见 mcp/README.md。

用法：python mcp/tools/locate_script_env.py <镜像文件>
"""
import bisect
import json
import re
import struct
import sys
from pathlib import Path

LEA_R8_RIP = b"\x4c\x8d\x05"
LEA_RAX_RIP_STORE_RSI = re.compile(rb"\x48\x8d\x05(....)\x48\x89\x06", re.S)
ENV_SLOT_DTOR, ENV_SLOT_RUN = 0, 9
VTABLE_SEARCH_BYTES = 0x60
EXCEPTION_DIRECTORY_INDEX = 3


def main():
    image = Path(sys.argv[1]).read_bytes()
    pe = struct.unpack_from("<I", image, 0x3C)[0]
    optional = pe + 24
    timestamp = struct.unpack_from("<I", image, pe + 8)[0]
    image_base, = struct.unpack_from("<Q", image, optional + 24)
    size_of_image = struct.unpack_from("<I", image, optional + 56)[0]
    pdata_rva, pdata_size = struct.unpack_from("<II", image, optional + 112 + 8 * EXCEPTION_DIRECTORY_INDEX)
    functions = sorted(entry for entry in (struct.unpack_from("<III", image, pdata_rva + 12 * i)
                                           for i in range(pdata_size // 12)) if entry[0])
    starts = [entry[0] for entry in functions]

    def function_containing(rva):
        index = bisect.bisect_right(starts, rva) - 1
        if index < 0 or not functions[index][0] <= rva < functions[index][1]:
            raise SystemExit(f"no function covers RVA {rva:#x}")
        return functions[index][0]

    names = [match.start() + 1 for match in re.finditer(rb"\x00SV\x00", image)]
    if len(names) != 1:
        raise SystemExit(f"expected exactly one \"SV\" string, found {len(names)}")
    references = []
    position = image.find(LEA_R8_RIP)
    while position >= 0:
        if position + 7 + struct.unpack_from("<i", image, position + 3)[0] == names[0]:
            references.append(position)
        position = image.find(LEA_R8_RIP, position + 1)
    if len(references) != 1:
        raise SystemExit(f"expected exactly one reference to the \"SV\" string, found {len(references)}")

    ctor = function_containing(references[0])
    store = LEA_RAX_RIP_STORE_RSI.search(image, ctor, ctor + VTABLE_SEARCH_BYTES)
    if not store:
        raise SystemExit("the constructor does not start with the expected vtable store")
    vtable = store.start() + 7 + struct.unpack("<i", store.group(1))[0]

    def slot(index):
        return struct.unpack_from("<Q", image, vtable + 8 * index)[0] - image_base

    dtor, run = slot(ENV_SLOT_DTOR), slot(ENV_SLOT_RUN)
    print(json.dumps({
        "HOST_PE_TIMESTAMP": f"{timestamp:#x}",
        "HOST_SIZE_OF_IMAGE": f"{size_of_image:#x}",
        "RVA_LUA_ENV_CTOR": f"{ctor:#x}",
        "CTOR_VTABLE_LEA_OFFSET": f"{store.start() - ctor:#x}",
        "RVA_LUA_ENV_VTABLE": f"{vtable:#x}",
        "RVA_LUA_ENV_DTOR": f"{dtor:#x}",
        "RVA_LUA_ENV_RUN": f"{run:#x}",
        "BYTES_CTOR": image[ctor:ctor + 20].hex(" "),
        "BYTES_RUN": image[run:run + 30].hex(" "),
        "BYTES_DTOR": image[dtor:dtor + 16].hex(" "),
    }, indent=2))


if __name__ == "__main__":
    main()
