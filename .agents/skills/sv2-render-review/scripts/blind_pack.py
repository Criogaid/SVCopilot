"""从两个同窗 PCM 文件生成匿名试听片和独立答案。"""

import argparse
import json
import math
import secrets
import wave
from pathlib import Path


def read_segment(path: Path, origin: float, start: float, end: float):
    with wave.open(str(path), "rb") as source:
        rate = source.getframerate()
        width = source.getsampwidth()
        channels = source.getnchannels()
        if channels not in (1, 2) or width not in (2, 3) or rate <= 0:
            raise ValueError(f"{path} 需要单声道或双声道 16/24 位 PCM WAV")
        # Round timeline boundaries before subtracting the render origin.
        offset, first, stop = (int(t * rate + 0.5) for t in (origin, start, end))
        if first >= stop or stop - offset > source.getnframes():
            raise ValueError(f"{path} 区间至少需要一帧且不能超出文件")
        source.setpos(first - offset)
        data = source.readframes(stop - first)
        if len(data) != (stop - first) * channels * width:
            raise ValueError(f"{path} 片段数据不完整")
        return (channels, width, rate), data


def samples(data: bytes, width: int):
    for i in range(0, len(data), width):
        yield int.from_bytes(data[i : i + width], "little", signed=True)


def match_levels(clips: dict[str, bytes], width: int) -> dict[str, float]:
    # Equal frame counts and channel layouts make the RMS ratio independent of sample count.
    energy = {label: sum(x * x for x in samples(data, width)) for label, data in clips.items()}
    target = min(energy.values())
    if not target:
        raise ValueError("--match-rms 需要两份非静音片段")
    gains = {}
    for label, power in energy.items():
        gain = math.sqrt(target / power)
        gains[label] = 20 * math.log10(gain)
        if gain < 1:
            output = bytearray()
            for x in samples(clips[label], width):
                output.extend(round(x * gain).to_bytes(width, "little", signed=True))
            if not any(output):
                raise ValueError("--match-rms 衰减后采样全部舍入为零，请选择电平更高的片段")
            clips[label] = bytes(output)
    return gains


def pack(a: Path, b: Path, out: Path, origin: float, start: float, end: float, repeat: bool, match_rms: bool):
    if not 0 <= origin <= start < end <= 86400:
        raise ValueError("工程秒需满足 0 <= origin <= start < end <= 86400")
    if a.samefile(b):
        raise ValueError("A、B 需要两个独立文件")
    fmt, left = read_segment(a, origin, start, end)
    other, right = read_segment(b, origin, start, end)
    if fmt != other:
        raise ValueError("A、B 的声道、位深和采样率必须一致")
    clips = {"A": left, "B": right}
    gains = match_levels(clips, fmt[1]) if match_rms else {"A": 0, "B": 0}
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
        with (public / name).open("xb") as stream, wave.open(stream, "wb") as dest:
            dest.setparams((*fmt, 0, "NONE", "not compressed"))
            dest.writeframes(clips[label])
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("a", type=Path)
    parser.add_argument("b", type=Path)
    parser.add_argument("out", type=Path, help="尚不存在的目录，父目录须已存在")
    parser.add_argument("--origin", type=float, default=0, help="两份文件首帧的工程秒")
    parser.add_argument(
        "--range", type=float, nargs=2, required=True, metavar=("START", "END"), help="截取的工程秒区间"
    )
    parser.add_argument("--repeat", action="store_true", help="随机重复一份相同 PCM 作为听辨对照")
    parser.add_argument("--match-rms", action="store_true", help="仅衰减较响的试听副本，按整段所有声道匹配 RMS")
    args = parser.parse_args()
    try:
        start, end = args.range
        pack(args.a, args.b, args.out, args.origin, start, end, args.repeat, args.match_rms)
    except (OSError, ValueError, EOFError, wave.Error) as error:
        parser.error(str(error) or "WAV 文件不完整")


if __name__ == "__main__":
    main()
