"""对已有整曲导出做逐句分层审查，或读取母带 WAV 测量响度、真峰值与立体声。无宿主写入。"""
import argparse
from pathlib import Path

import numpy as np

from tools.audio import masking, mix_features
from tools.audio.common import RATE, Clip, db, load, power, read_window, write
from tools.json_records import require
from tools.production_files import RoundFiles
from tools.project_clock import seconds
from tools.studio_plan import load_plan
from tools.studio_post import batch, missing_parts, wav


def level(data):
    peak = float(np.max(np.abs(data)))
    return {"peakDb": db(peak ** 2) if peak else None, "rmsDb": db(power(data)) if peak else None}


def active(data):
    """Screen out isolated impulses and sub-floor residue, not a detector of singing."""
    return np.count_nonzero(np.max(np.abs(data), axis=1) > 1e-5) >= min(len(data), RATE // 200)


def layers(root, info, entry, ear, gain, *, mix=None, calls=False):
    start, stop = map(seconds, entry["window"])
    require(0 <= start < stop and round(stop * RATE) <= info["files"]["mix"]["frames"], "合听窗口超出导出范围")
    audio = {name: mix.cut(start, stop) if name == "mix" and mix is not None
             else load(root / row["path"], 0, start, stop).samples for name, row in info["files"].items()}
    pid = entry.get("id", entry.get("phrase"))
    roles = {p["track"]: p["role"] for p in info["parts"]}
    lead = next(p["track"] for p in info["parts"] if p["role"] == "lead" and pid in p["phrases"])
    voice = audio[lead]
    present = [n for n in roles if active(audio[n])]
    if "id" in entry:
        require(lead in present, f"{pid} 主唱无有效信号，请核对静音与声部表")
    beds = [p["track"] for p in info["backing"]]
    vocal = sum(audio[n] for n in roles)
    bed = sum(audio[n] for n in beds)
    mix = audio["mix"]
    groups = {"lead": level(voice), "allVocals": level(vocal), "mix": level(mix)}
    warnings = []
    for role in ("double", "harmony"):
        names = [n for n in present if roles[n] == role]
        if names:
            groups["lead+" + role] = level(voice + sum(audio[n] for n in names))
        if role == "double" and any(np.array_equal(audio[n], voice) for n in names):
            warnings.append(f"{pid} 叠唱与主唱窗口相同，复查独立演唱")
    def relative(target, *, require_backing=False):
        if len(target) < RATE // 20:
            return None
        return mix_features.balance(Clip(target, start), Clip(bed, start), [(pid, start, stop)],
                                    require_backing=require_backing)[0]

    def losses(target, others):
        result = {}
        for name, other in (("instrumental", bed), ("withOtherVoices", others)):
            found = masking.measure(ear, Clip(target, start), Clip(other, start), gain, start, stop)
            result[name] = masking.summary(ear, found, start, stop, True)
        return result

    item = {"phrase": pid, "window": [start, stop], "levels": groups, "leadVsBacking": relative(voice),
            "active": present, "residual": level(mix - vocal - bed)}
    if ear is not None:
        if len(voice) < masking.SIZE:
            warnings.append(f"{pid} {start}–{stop} 秒短于一个遮蔽分析窗，未估算")
        elif lead in present:
            item["masking"] = losses(voice, bed + vocal - voice)
        else:
            warnings.append(f"{pid} {start}–{stop} 秒主唱无声，未估算遮蔽")
    if calls:
        # A reply can own a cue even while the designated lead is silent.
        item["calls"] = {}
        for part in info["parts"]:
            track = part["track"]
            if part["role"] != "call" or pid not in part["phrases"] or track not in present:
                continue
            target = audio[track]
            row = {"level": level(target), "vsBacking": relative(target, require_backing=True)}
            if ear is not None and len(target) >= masking.SIZE:
                row["masking"] = losses(target, bed + sum(audio[n] for n in roles if n != track))
            item["calls"][track] = row
    return item, warnings


def rough(path, delivery, mask=False, *, calls=False):
    records = RoundFiles()
    doc, index, main, _ = load_plan(path, records=records)
    require(main is not None, "草案尚无整合版")
    root = index.parent
    info = batch(root, doc, main, delivery, records=records)
    warnings = []
    for name, row in info["files"].items():
        if row["overFullScale"]:
            warnings.append(f"{name} 浮点超零 {row['overFullScale']} 帧，峰值 {row['peakDb']} dBFS @ {row['peakAt']} s")
    if info["mixMinusStems"]["peakDb"] > -80:
        warnings.append("总混减分轨有残差；检查增益、旁路和总线，分层求和只作诊断")
    ear = gain = reference = mix = None
    if mask:
        # One playback setting for the complete export; never re-level each phrase.
        mix = load(root / info["files"]["mix"]["path"])
        base = mix_features.loudness(mix.samples)["integratedLufs"]
        if base is None:
            warnings.append("总混无可测综合响度，未估算遮蔽")
        else:
            reference = {"integratedLufs": base, "levelDbSpl": 75}
            gain = 10 ** ((reference["levelDbSpl"] - base) / 10)
            ear = masking.Ear()
    results = []
    for entry in main["scope"] + main.get("cues", []):
        item, issues = layers(root, info, entry, ear, gain, mix=mix, calls=calls)
        results.append(item)
        warnings.extend(issues)
    warnings.extend(missing_parts(info, results))
    return {"batch": info, "windows": results, "warnings": warnings, "maskReference": reference}


def meter(path, *, approved_key=None):
    if approved_key is not None:
        require(len(approved_key) == 64 and all(c in "0123456789abcdef" for c in approved_key),
                "需要当前获批混音的 approved_key")
    asset = wav(path)
    require(asset["channels"] == 2, "母带测量需要双声道 WAV")
    window = read_window(path)
    rate = asset["sampleRate"]
    require(window.rate == rate and window.samples.shape == (asset["frames"], 2), "母带文件在测量中改变")
    # K-weighting uses the 48 kHz clip. True peak and stereo use the same read at native rate.
    clip = window.clip()
    native = Clip(window.samples, 0.0)
    return {"asset": asset, "approved_key": approved_key, "meterRate": RATE, "peakRate": rate,
            "loudness": mix_features.loudness(clip.samples),
            "peak": mix_features.peaks(native, rate=rate), "stereo": mix_features.stereo(native.samples)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    review = modes.add_parser("rough", help="分层审查已经过 deliver 验证的分轨")
    review.add_argument("studio", type=Path)
    review.add_argument("delivery", help="相对于 studio.json 的 deliver 报告路径")
    review.add_argument("--mask", action="store_true", help="同窗估计伴奏单独和加入人声后的遮蔽")
    review.add_argument("--calls", action="store_true", help="单列本句有信号的 call 轨，配合 --mask 逐轨估算遮蔽")
    master = modes.add_parser("meter", help="核验用户已有母带 WAV")
    master.add_argument("audio", type=Path)
    master.add_argument("--approved-key", help="正式验收时填实际来源混音的 approved_key，省略仅供参考")
    for sub in (review, master):
        sub.add_argument("-o", "--output", type=Path, help="新报告，不覆盖旧文件")
    args = parser.parse_args()
    try:
        result = (rough(args.studio, args.delivery, args.mask, calls=args.calls) if args.mode == "rough"
                  else meter(args.audio, approved_key=args.approved_key))
        write(result, args.output)
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, StopIteration, OverflowError) as exc:
        parser.error(f"请核实导出与制作记录：{exc}")


if __name__ == "__main__":
    main()
