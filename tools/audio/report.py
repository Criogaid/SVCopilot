"""音频报告的 JSON 输出。读写报告不需要加载测量依赖。"""

import json
import re
import sys
from pathlib import Path


def write(result: object, output: Path | None) -> None:
    text = json.dumps(result, ensure_ascii=False, allow_nan=False, indent=1)
    # 纯数字的列表写成一行，便于直接阅读。
    text = re.sub(r"\[\n\s*([-+.\deE,\s]+?)\n\s*\]", lambda m: "[" + " ".join(m[1].split()) + "]", text)
    if output is None:
        sys.stdout.write(text + "\n")
        return
    with output.open("x", encoding="utf-8") as stream:
        stream.write(text)
