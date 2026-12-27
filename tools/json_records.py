"""只读 JSON 记录的字段、文本和版本摘要；不解释制作阶段。"""

import json
from hashlib import sha256
from pathlib import Path


def first_byte(path: Path) -> bytes:
    """Inspect the first byte after an optional UTF-8 BOM and whitespace, without loading a large frame table."""
    with path.open("rb") as source:
        chunk = source.read(4096).removeprefix(b"\xef\xbb\xbf")
        while chunk and not chunk.strip():
            chunk = source.read(4096)
        return chunk.lstrip()[:1]


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError(f"JSON 重复字段 {k}")
        obj[k] = v
    return obj


def fields(obj: object, required: tuple[str, ...], optional: tuple[str, ...] = ()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError(f"需要字段 {', '.join(required)}，可选字段 {', '.join(optional) or '无'}")
    return obj


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text(value):
    require(isinstance(value, str) and value.strip() and "\0" not in value, "需要非空文本")
    return value


def revision(value):
    """Tie evidence to one plan state without modifying the plan."""
    data = json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return sha256(data.encode()).hexdigest()
