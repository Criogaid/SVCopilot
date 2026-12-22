"""给专用 SV1 实例准备主干权重。输入和输出都只在本机使用。"""

import hashlib
import struct
from dataclasses import dataclass
from pathlib import Path


SV1 = Path(r'C:\Program Files\Synthesizer V Studio Flat')
SV2 = Path(r'C:\Program Files\Synthesizer V Studio 2 Pro')
ENGINE_SHA256 = '89878abd2417f9149c9f9a898caa381bb268c38b7b96c74627a884dc0fea561f'
SV1_SHA256 = 'cf6a0f44b600e3c8cc774d942113109d25dd9d8fcfa45dcf34308e3197cee19a'
SV2_SHA256 = 'f298161222f706f8996980f0afa7c2f2e6f0bbc71e7e4f339923e669764fa811'
HEADER = struct.Struct('<16sI')


@dataclass(frozen=True)
class Weights:
    original: bytes
    adapted: bytes
    filters: bytes


def checked_file(path: Path, digest: str) -> bytes:
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f'文件版本未验证，请使用 SV1 Flat 1.11.0b1 和 SV2 Pro 2.3.1 的原始文件。{path}')
    return data


def _records(data: bytes) -> list[tuple[bytes, bytes]]:
    # Both pinned files have a v2 header followed by type descriptors and sized payloads.
    offset = 8
    rows: list[tuple[bytes, bytes]] = []
    while offset < len(data):
        descriptor, length = HEADER.unpack_from(data, offset)
        offset += HEADER.size
        rows.append((descriptor, data[offset:offset + length]))
        offset += length
    if offset != len(data):
        raise ValueError('模型记录长度超过文件末尾')
    return rows


def load_weights() -> Weights:
    original = checked_file(SV1 / 'audio2score.dnni', SV1_SHA256)
    updated = checked_file(SV2 / 'audio2score.dnni', SV2_SHA256)
    old, new = _records(original), _records(updated)
    # Keep SV1's four-language metadata. No phonetic transcription is requested.
    # SV2 adds a language before the normalizers and three spectrum records before the trunk.
    # The six widened tensors in the trunk keep their new dimensions and full payloads.
    payloads = old[:9] + new[10:16] + new[19:]
    adapted = bytearray(original[:8])
    for (descriptor, _), (_, payload) in zip(old, payloads, strict=True):
        adapted.extend(HEADER.pack(descriptor, len(payload)))
        adapted.extend(payload)
    if struct.unpack('<8I', new[16][1]) != (1, 1024, 240, 1024, 512, 512, 0, 0):
        raise ValueError('频谱参数与实验插件不匹配')
    matrix = new[18][1]
    if struct.unpack_from('<2I', matrix) != (72, 513) or len(matrix) != 8 + 72 * 513 * 4:
        raise ValueError('滤波矩阵必须为 72 行、513 列的单精度浮点数')
    return Weights(original, bytes(adapted), matrix[8:])
