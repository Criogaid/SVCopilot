"""Build and run native boundary regressions without launching Synthesizer V."""
from pathlib import Path
import subprocess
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


if __name__ == "__main__":
    main()
