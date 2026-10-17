"""Build and run native boundary regressions without launching Synthesizer V."""
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def main():
    with tempfile.TemporaryDirectory(prefix="sv2-regressions-") as directory:
        executable = Path(directory) / "test_bridge_json.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-I", "sdk/include", "-I", "sdk/src", "sdk/tests/test_bridge_json.c",
            "sdk/src/sv_thunk_tables.c", "sdk/third_party/yyjson/yyjson.c",
            "-o", str(executable),
        ], cwd=ROOT, check=True)
        subprocess.run([str(executable)], cwd=directory, check=True, timeout=30)

        strings = Path(directory) / "test_thunk_strings.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-Wl,--disable-dynamicbase,--image-base,0x140000000",
            "-I", "sdk/include", "-I", "sdk/src", "sdk/tests/test_thunk_strings.c",
            "-o", str(strings),
        ], cwd=ROOT, check=True)
        subprocess.run([str(strings)], cwd=directory, check=True, timeout=30)

        names = Path(directory) / "test_native_names.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-Wl,--disable-dynamicbase,--image-base,0x140000000",
            "-I", "sdk/include", "-I", "sdk/src", "sdk/tests/test_native_names.c",
            "sdk/src/sv_access.c", "sdk/src/sv_cores.c", "sdk/src/sv_live.c",
            "-o", str(names),
        ], cwd=ROOT, check=True)
        subprocess.run([str(names)], cwd=directory, check=True, timeout=30)

        # Compile the actual handler in isolation, without DllMain or host I/O.
        source = (ROOT / "adapter/src/main.c").read_text(encoding="utf-8")
        start = source.index("static LONG WINAPI SvCrashVeh(")
        end = source.index("\n/* =====", start)
        (Path(directory) / "crash_handler_under_test.c").write_text(
            source[start:end], encoding="utf-8")
        veh = Path(directory) / "test_crash_log.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-I", directory, "adapter/tests/test_crash_log.c", "-o", str(veh),
        ], cwd=ROOT, check=True)
        subprocess.run([str(veh)], cwd=directory, check=True, timeout=30)

    subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest", "discover",
                    "-s", "sdk/tests", "-p", "test_bridge_live_harness.py"],
                   cwd=ROOT, check=True, timeout=30)

if __name__ == "__main__":
    main()
