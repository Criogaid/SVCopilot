"""Build and run native boundary regressions without launching Synthesizer V."""
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def main():
    for compiler, standard in (("gcc", "c11"), ("g++", "c++20")):
        subprocess.run([compiler, f"-std={standard}", "-Wall", "-Wextra", "-Werror",
                        "-fsyntax-only", "-I", "sdk/include", "-I", "sdk/backend/live",
                        "-x", "c++" if compiler == "g++" else "c", "-"],
                       input='#include "sv_sdk.h"\n#include "sv_mock.h"\n#include "sv_rpc_dispatcher.h"\n#include "sv_layout.h"\n',
                       text=True, cwd=ROOT, check=True)

    with tempfile.TemporaryDirectory(prefix="sv2-regressions-") as directory:
        executable = Path(directory) / "test_bridge_json.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_bridge_json.c",
            "sdk/backend/live/sv_thunk_tables.c", "sdk/core/sv_bridge_json.c", "sdk/third_party/yyjson/yyjson.c",
            "-o", str(executable),
        ], cwd=ROOT, check=True)
        subprocess.run([str(executable)], cwd=directory, check=True, timeout=30)

        strings = Path(directory) / "test_thunk_strings.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-Wl,--disable-dynamicbase,--image-base,0x140000000",
            "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_thunk_strings.c",
            "-o", str(strings),
        ], cwd=ROOT, check=True)
        subprocess.run([str(strings)], cwd=directory, check=True, timeout=30)

        ref_offsets = Path(directory) / "sv_scalar_setters.o"
        subprocess.run([
            "g++", "-std=c++20", "-fno-exceptions", "-fno-rtti",
            "-O2", "-Wall", "-Wextra", "-Werror",
            "-I", "sdk/include", "-I", "sdk/backend/live", "-c", "sdk/backend/live/sv_scalar_setters.cpp",
            "-o", str(ref_offsets),
        ], cwd=ROOT, check=True)

        names = Path(directory) / "test_native_names.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-Wl,--disable-dynamicbase,--image-base,0x140000000",
            "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_native_names.c",
            "sdk/backend/live/sv_access.c", "sdk/backend/live/sv_cores.c", "sdk/backend/live/sv_live.c",
            "sdk/backend/live/sv_thunk.c", "sdk/backend/live/sv_thunk_tables.c", str(ref_offsets),
            "-o", str(names),
        ], cwd=ROOT, check=True)
        subprocess.run([str(names)], cwd=directory, check=True, timeout=30)

        offsets = Path(directory) / "test_native_offsets.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-Wl,--disable-dynamicbase,--image-base,0x140000000",
            "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_native_offsets.c",
            "sdk/backend/live/sv_access.c", "sdk/backend/live/sv_cores.c", "sdk/backend/live/sv_live.c",
            "sdk/backend/live/sv_thunk_tables.c", str(ref_offsets), "-o", str(offsets),
        ], cwd=ROOT, check=True)
        subprocess.run([str(offsets)], cwd=directory, check=True, timeout=30)

        mock = Path(directory) / "sv_mock.o"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-I", "sdk/include",
            "-c", "sdk/backend/mock/sv_mock.c", "-o", str(mock),
        ], cwd=ROOT, check=True)
        rpc_offsets = Path(directory) / "test_rpc_ref.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-I", "sdk/include", "sdk/tests/test_rpc_ref.c", str(mock),
            "sdk/third_party/yyjson/yyjson.c", "-o", str(rpc_offsets),
        ], cwd=ROOT, check=True)
        subprocess.run([str(rpc_offsets)], cwd=directory, check=True, timeout=30)

        mock_bridge = Path(directory) / "test_mock_bridge.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-I", "sdk/include", "sdk/tests/test_mock_bridge.c", str(mock),
            "sdk/backend/mock/sv_mock_bridge.c", "sdk/core/sv_bridge_json.c",
            "sdk/core/sv_rpc_scalar.c", "sdk/third_party/yyjson/yyjson.c",
            "-o", str(mock_bridge),
        ], cwd=ROOT, check=True)
        subprocess.run([str(mock_bridge)], cwd=directory, check=True, timeout=30)

        memory = Path(directory) / "test_memory.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-Wl,--disable-dynamicbase,--image-base,0x140000000",
            "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_memory.c", "-o", str(memory),
        ], cwd=ROOT, check=True)
        subprocess.run([str(memory)], cwd=directory, check=True, timeout=30)

        # Compile the actual handler in isolation, without DllMain or host I/O.
        source = (ROOT / "adapter/src/main.c").read_text(encoding="utf-8")
        start = source.index("static LONG WINAPI SvCrashVeh(")
        end = source.index("\n/* =====", start)
        (Path(directory) / "crash_handler_under_test.c").write_text(
            source[start:end], encoding="utf-8")
        veh = Path(directory) / "test_crash_log.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-I", directory, "-I", "sdk/backend/live", "adapter/tests/test_crash_log.c", "-o", str(veh),
        ], cwd=ROOT, check=True)
        subprocess.run([str(veh)], cwd=directory, check=True, timeout=30)

    subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest", "discover",
                    "-s", "sdk/tests", "-p", "test_bridge_live_harness.py"],
                   cwd=ROOT, check=True, timeout=30)
    subprocess.run([sys.executable, "-X", "utf8", "sdk/tests/test_mock_server.py"],
                   cwd=ROOT, check=True, timeout=90)

if __name__ == "__main__":
    main()
