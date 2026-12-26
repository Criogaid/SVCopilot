"""从两个同窗 WAV 文件生成匿名试听片和独立答案。"""

import argparse
import json
import math
import secrets
import struct
from array import array
from pathlib import Path

from tools.phrase_audio import FLOAT, PCM, wav_layout


def read_segment(path: Path, origin: float, start: float, end: float):
    """返回（编码、声道、采样率、位深）和片段的原始字节。"""
    with path.open("rb") as source:
        try:
            layout, size = wav_layout(source)
        except ValueError as exc:
            raise ValueError(f"{path} {exc}") from exc
        kind, channels, rate, bits = layout
        if channels not in (1, 2) or (kind, bits) not in ((PCM, 16), (PCM, 24), (FLOAT, 32)) or rate <= 0:
            raise ValueError(f"{path} 需要单声道或双声道的 16/24 位 PCM 或 32 位浮点 WAV")
        width = channels * bits // 8
        # Round timeline boundaries before subtracting the render origin.
        offset, first, stop = (int(t * rate + 0.5) for t in (origin, start, end))
        if first >= stop or stop - offset > size // width:
            raise ValueError(f"{path} 区间至少需要一帧且不能超出文件")
        source.seek((first - offset) * width, 1)
        data = source.read((stop - first) * width)
        if len(data) != (stop - first) * width:
            raise ValueError(f"{path} 片段数据不完整")
        if kind == FLOAT and not all(math.isfinite(x) for (x,) in struct.iter_unpack("<f", data)):
            raise ValueError(f"{path} 含有非有限的采样值")
        return layout, data


def samples(data: bytes, layout: tuple[int, int, int, int]):
    if layout[0] == FLOAT:
        for (x,) in struct.iter_unpack("<f", data):
            yield x
        return
    width = layout[3] // 8
    for i in range(0, len(data), width):
        yield int.from_bytes(data[i : i + width], "little", signed=True)


def scaled(data: bytes, layout: tuple[int, int, int, int], gain: float) -> bytes:
    if layout[0] == FLOAT:
        values = array("f", (x * gain for x in samples(data, layout)))
        return struct.pack(f"<{len(values)}f", *values)
    width = layout[3] // 8
    return b"".join(round(x * gain).to_bytes(width, "little", signed=True) for x in samples(data, layout))


def write_wav(path: Path, layout: tuple[int, int, int, int], data: bytes) -> None:
    kind, channels, rate, bits = layout
    width = channels * bits // 8
    body = struct.pack("<4sIHHIIHH", b"fmt ", 16, kind, channels, rate, rate * width, width, bits)
    if kind == FLOAT:
        body += struct.pack("<4sII", b"fact", 4, len(data) // width)
    padding = b"\0" * (len(data) % 2)
    body += struct.pack("<4sI", b"data", len(data)) + data + padding
    with path.open("xb") as stream:
        stream.write(struct.pack("<4sI4s", b"RIFF", 4 + len(body), b"WAVE") + body)


def match_levels(clips: dict[str, bytes], layout: tuple[int, int, int, int]) -> dict[str, float]:
    # Equal frame counts and channel layouts make the RMS ratio independent of sample count.
    energy = {label: sum(x * x for x in samples(data, layout)) for label, data in clips.items()}
    target = min(energy.values())
    if not target:
        raise ValueError("--match-rms 需要两份非静音片段")
    gains = {}
    for label, power in energy.items():
        gain = math.sqrt(target / power)
        gains[label] = 20 * math.log10(gain)
        if gain < 1:
            output = scaled(clips[label], layout, gain)
            if not any(output):
                raise ValueError("--match-rms 衰减后采样全部舍入为零，请选择电平更高的片段")
            clips[label] = output
    return gains


def pair(a: Path, b: Path, origin: float, start: float, end: float):
    if not 0 <= origin <= start < end <= 86400:
        raise ValueError("工程秒需满足 0 <= origin <= start < end <= 86400")
    if a.samefile(b):
        raise ValueError("A、B 需要两个独立文件")
    fmt, left = read_segment(a, origin, start, end)
    other, right = read_segment(b, origin, start, end)
    if fmt != other:
        raise ValueError("A、B 的声道、位深和采样率必须一致")
    return fmt, {"A": left, "B": right}


def private_destination(out):
    # Each pack contains a private key. Never nest it in an earlier listener copy.
    if any(parent.name.casefold() == "public" for parent in (out.resolve(), *out.resolve().parents)):
        raise ValueError("不能在 public 听者目录内生成含答案的盲听包")


def save(a, b, out, origin, start, end, repeat, match_rms, fmt, clips):
    private_destination(out)
    gains = match_levels(clips, fmt) if match_rms else {"A": 0, "B": 0}
    order = list(clips)
    rng = secrets.SystemRandom()
    if repeat:
        order.append(rng.choice(order))
    rng.shuffle(order)

    out.mkdir()
    public = out / "public"
    public.mkdir()
    key = {}
    for index, label in enumerate(order, 1):
        name = f"{index:02}.wav"
        key[name] = label
        write_wav(public / name, fmt, clips[label])
    with (out / "key.json").open("x", encoding="utf-8") as stream:
        json.dump(
            {
                "A": str(a.resolve()),
                "B": str(b.resolve()),
                "origin": origin,
                "range": [start, end],
                "clips": key,
                "match_rms": match_rms,
                "gain_db": gains,
            },
            stream,
            ensure_ascii=False,
            indent=2,
        )


def pack(a: Path, b: Path, out: Path, origin: float, start: float, end: float, repeat: bool, match_rms: bool):
    save(a, b, out, origin, start, end, repeat, match_rms, *pair(a, b, origin, start, end))


def comparison(a, b, mix_a, mix_b, out, origin, start, end, repeat):
    """Validate all pairs and gain adjustment before creating the first pack."""
    private_destination(out)
    fmt, vocals = pair(a, b, origin, start, end)
    layout, mixes = pair(mix_a, mix_b, origin, start, end)
    if fmt[2] != layout[2] or any(v.samefile(m) for v in (a, b) for m in (mix_a, mix_b)):
        raise ValueError("人声与合听需同采样率、不同文件")
    for info, clips in ((fmt, vocals), (layout, mixes)):
        for data in clips.values():
            valid = 0 < max(map(abs, samples(data, info))) <= 1 if info[0] == FLOAT else any(data)
            if not valid:
                raise ValueError("对照片段静音或超过满刻度，先核对原始导出与电平")
    match_levels(vocals.copy(), fmt)
    out.mkdir()
    save(a, b, out / "vocal", origin, start, end, repeat, False, fmt, vocals)
    save(a, b, out / "matched", origin, start, end, repeat, True, fmt, vocals.copy())
    save(mix_a, mix_b, out / "mix", origin, start, end, repeat, False, layout, mixes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("a", type=Path)
    parser.add_argument("b", type=Path)
    parser.add_argument("out", type=Path, help="尚不存在的目录，父目录须已存在")
    parser.add_argument("--origin", type=float, default=0, help="两份文件首帧的工程秒")
    parser.add_argument(
        "--range", type=float, nargs=2, required=True, metavar=("START", "END"), help="截取的工程秒区间"
    )
    parser.add_argument("--repeat", action="store_true", help="随机重复一份相同片段 作为听辨对照")
    parser.add_argument("--match-rms", action="store_true", help="仅衰减较响的试听副本，按整段所有声道匹配 RMS")
    parser.add_argument("--mix-pair", type=Path, nargs=2, metavar=("MIX_A", "MIX_B"),
                        help="另给同伴奏同起点的 A/B 合听，分三包比较原人声、等响人声与原合听")
    args = parser.parse_args()
    try:
        start, end = args.range
        if args.mix_pair:
            if args.match_rms:
                parser.error("--mix-pair 已包含等响人声，合听不做等响")
            comparison(args.a, args.b, *args.mix_pair, args.out, args.origin, start, end, args.repeat)
        else:
            pack(args.a, args.b, args.out, args.origin, start, end, args.repeat, args.match_rms)
    except (OSError, ValueError) as error:
        parser.error(str(error) or "WAV 文件不完整")


if __name__ == "__main__":
    main()
