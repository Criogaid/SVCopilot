"""对同一段单声道人声运行原版 SV1 和新版主干实验，可附带 SV2 实测结果。"""

import argparse
import array
import hashlib
import io
import json
import math
import shutil
import wave
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal, NotRequired, TypedDict

from audio2score.model import ENGINE_SHA256, SV1, checked_file, load_weights
from audio2score.workspace import private_workspace
from tools import host_session as host

HERE = Path(__file__).resolve().parent
PLUGIN = 'audio2score_probe.dll'
HOP = 240
RATE = 48000
MAX_FRAMES = 1024


@dataclass(frozen=True)
class Note:
    start: float
    duration: float
    pitch: int


class Report(TypedDict):
    audio_sha256: str
    frames: int
    sv1: list[Note]
    prototype: list[Note]
    sv2: NotRequired[list[Note]]
    sv1_vs_sv2: NotRequired[dict[str, int | float]]
    prototype_vs_sv2: NotRequired[dict[str, int | float]]


def read_pcm(data: bytes) -> bytes:
    with wave.open(io.BytesIO(data), 'rb') as wav:
        width, count = wav.getsampwidth(), wav.getnframes()
        if wav.getnchannels() != 1 or wav.getframerate() != RATE or width not in (2, 3):
            raise ValueError('音频必须是 48000 Hz 单声道的 16 或 24 位 PCM WAV')
        if not RATE <= count <= MAX_FRAMES * HOP:
            raise ValueError('单窗口实验只接受 1 到 5.12 秒的人声片段')
        raw = wav.readframes(count)
    if len(raw) != count * width:
        raise ValueError('WAV 实际数据短于声明长度')
    # Like the native single-window reader, discard the final incomplete 5 ms frame.
    scale = 1 << (width * 8 - 1)
    samples = (int.from_bytes(raw[i:i + width], 'little', signed=True) / scale
               for i in range(0, (count // HOP) * HOP * width, width))
    return array.array('f', samples).tobytes()


def read_notes(data: object) -> list[Note]:
    if not isinstance(data, list):
        raise ValueError('notes 必须是音符数组')
    notes: list[Note] = []
    for row in data:
        if not isinstance(row, dict) or set(row) != {'start', 'duration', 'pitch'}:
            raise ValueError('每个音符必须包含 start、duration 和 pitch')
        start, duration, pitch = row['start'], row['duration'], row['pitch']
        if not all(type(v) in (int, float) and math.isfinite(v) for v in (start, duration)) or start < 0 or duration <= 0:
            raise ValueError('start 必须是非负秒数，duration 必须是正秒数')
        if type(pitch) is not int or not 0 <= pitch <= 127:
            raise ValueError('pitch 必须是 0 到 127 的 MIDI 整数')
        if notes and notes[-1].start > start:
            raise ValueError('音符必须按起点排序')
        notes.append(Note(start, duration, pitch))
    return notes


def compare(notes: list[Note], reference: list[Note]) -> dict[str, int | float]:
    metrics: dict[str, int | float] = {'count': len(notes), 'reference_count': len(reference)}
    if len(notes) != len(reference) or not notes:
        return metrics
    paired = list(zip(notes, reference, strict=True))
    return {
        **metrics,
        'matching_pitches': sum(a.pitch == b.pitch for a, b in paired),
        'matching_starts': sum(abs(a.start - b.start) < 1e-6 for a, b in paired),
        'matching_durations': sum(abs(a.duration - b.duration) < 1e-6 for a, b in paired),
        'max_start_error_ms': round(1000 * max(abs(a.start - b.start) for a, b in paired), 3),
        'max_duration_error_ms': round(1000 * max(abs(a.duration - b.duration) for a, b in paired), 3),
    }


def prepare_flat(root: Path) -> None:
    engine = checked_file(SV1 / host.ENGINE_IMAGE, ENGINE_SHA256)
    (root / host.ENGINE_IMAGE).write_bytes(engine)
    for name in ('synthv-flat.exe', 'synthv-flat.dll', 'synthv-studio.dll', 'libunwind.dll',
                 'audio2score-b.bin', 'f0.dnni', 'ornamentation.dnni', 'payload.dnni'):
        shutil.copyfile(SV1 / name, root / name)
    for name in ('fonts', 'clf-data'):
        shutil.copytree(SV1 / name, root / name)
    shutil.copyfile(HERE.parent / 'server' / 'dwmapi.dll', root / 'dwmapi.dll')
    (root / 'plugins').mkdir()


def prepare_host(root: Path, pcm: bytes, filters: bytes) -> None:
    prepare_flat(root)
    shutil.copyfile(HERE / PLUGIN, root / 'plugins' / PLUGIN)
    (root / 'input.f32').write_bytes(pcm)
    (root / 'filters.f32').write_bytes(filters)


def run_host(root: Path, model: bytes, mode: Literal['sv1', 'prototype'], frames: int) -> list[Note]:
    result = root / 'result.json'
    result.unlink(missing_ok=True)
    (root / 'audio2score.dnni').write_bytes(model)
    engine = root / host.ENGINE_IMAGE
    previous = host.HOST_EXE
    host.HOST_EXE = str(root / host.HOST_IMAGE)
    try:
        process, info = host.start_host({'SV_A2S_HOST': str(engine), 'SV_A2S_MODE': mode})
    finally:
        host.HOST_EXE = previous
    try:
        if not host.owns_mcp(process, info['pid']) or Path(info['executable']) != engine:
            raise RuntimeError('专用宿主身份不符')
        status = next((plugin for plugin in info['plugins'] if plugin['name'] == PLUGIN), None)
        if not status or not status['ok']:
            raise RuntimeError(f'验证插件未正常完成，{status}')
        output = json.loads(result.read_text('utf-8'))
        if (output['pid'] != info['pid'] or output['frames'] != frames or
                output['languages'] != (4 if mode == 'sv1' else 5)):
            raise RuntimeError('结果的宿主 PID、帧数或模型输出维度不符')
        return read_notes(output['notes'])
    finally:
        code = host.stop_host(process)
        if code != 0:
            raise RuntimeError(f'{mode} 验证宿主退出码为 {code}')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('audio', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--reference', type=Path, help='由 tests/reference.py 对同一 WAV 生成的对照 JSON')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('结果文件已存在，请指定新路径')
    data = args.audio.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    pcm = read_pcm(data)
    frames = len(pcm) // (4 * HOP)
    reference = None
    if args.reference:
        source = json.loads(args.reference.read_text('utf-8'))
        if source['audio_sha256'] != digest:
            parser.error('SV2 对照使用了不同的音频文件')
        reference = read_notes(source['notes'])
    weights = load_weights()
    with private_workspace() as root:
        prepare_host(root, pcm, weights.filters)
        original = run_host(root, weights.original, 'sv1', frames)
        print(f'SV1 返回 {len(original)} 个音符', flush=True)
        prototype = run_host(root, weights.adapted, 'prototype', frames)
        print(f'原型返回 {len(prototype)} 个音符', flush=True)
    report = Report(audio_sha256=digest, frames=frames, sv1=original, prototype=prototype)
    if reference is not None:
        report['sv2'] = reference
        report['sv1_vs_sv2'] = compare(original, reference)
        report['prototype_vs_sv2'] = compare(prototype, reference)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(report, stream, indent=2, allow_nan=False, default=asdict)
    print(f'已写入 {args.output}')


if __name__ == '__main__':
    main()
