"""调音工具。本目录找不到的模块（宿主启停、JSON 读取等）从仓库顶层 tools/ 取；顶层不得反过来导入这里。"""

from pathlib import Path

__path__.append(str(Path(__file__).resolve().parents[2] / "tools"))
