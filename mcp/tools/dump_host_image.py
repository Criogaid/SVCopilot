"""把运行中宿主的主模块内存镜像写到文件，供离线反汇编（安装目录里的可执行文件是加壳的）。

输出是按 RVA 排布的原始镜像：文件偏移等于 RVA。不可读的页填零。
用法：python mcp/tools/dump_host_image.py <输出文件> [等待秒数]
"""
import ctypes
import json
import struct
import sys
import time
from ctypes import wintypes
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from host_session import start_host, stop_host  # noqa: E402

PROCESS_VM_READ = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400
PAGE = 0x1000

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p,
                                       ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]


def read(process, address, size):
    buffer = ctypes.create_string_buffer(size)
    done = ctypes.c_size_t()
    ok = kernel32.ReadProcessMemory(process, address, buffer, size, ctypes.byref(done))
    return buffer.raw if ok and done.value == size else None


def open_process(pid):
    process = kernel32.OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, False, pid)
    if not process:
        raise ctypes.WinError(ctypes.get_last_error())
    return process


def dump_image(process, base):
    """返回 (按 RVA 排布的镜像, 不可读页数)。"""
    header = read(process, base, PAGE)
    pe = struct.unpack_from("<I", header, 0x3C)[0]
    size = struct.unpack_from("<I", header, pe + 0x50)[0]
    image = bytearray(size)
    unreadable = 0
    for offset in range(0, size, PAGE):
        page = read(process, base + offset, PAGE)
        if page is None:
            unreadable += 1
        else:
            image[offset:offset + PAGE] = page
    return bytes(image), unreadable


def main():
    out = Path(sys.argv[1])
    settle = float(sys.argv[2]) if len(sys.argv) > 2 else 10.0
    host, info = start_host()
    try:
        time.sleep(settle)   # 等宿主完成启动期初始化，再读取已解包的代码
        process = open_process(host.pid)
        image, unreadable = dump_image(process, int(info["imageBase"], 16))
        kernel32.CloseHandle(process)
        out.write_bytes(image)
        print(json.dumps({**info, "sizeOfImage": len(image), "unreadablePages": unreadable, "out": str(out)}))
    finally:
        print("host exit code", stop_host(host))


if __name__ == "__main__":
    main()
