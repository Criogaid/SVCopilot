"""从仓库根目录运行调音工作区的实机验收。"""

import json
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from tools.sv_instances import Identity


def run(*args: str) -> None:
    tuning = Path(__file__).resolve().parents[2] / "tuning"
    subprocess.run([sys.executable, "-B", "-X", "utf8", "-m", "tools.tests.live_project", *args],
                   cwd=tuning, check=True)


def check_owned(folder: Path, target: "Identity") -> None:
    # Pass the full registration so a reused PID cannot select another host.
    run("--owned", str(folder.resolve()), json.dumps(target._asdict()))


if __name__ == "__main__":
    run(*sys.argv[1:])
