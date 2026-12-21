"""用新开的专用宿主和示例计划验收技能脚本。需要 Mai 和 Kasane Teto，拒绝复用已有宿主。"""

import importlib.util
import wave
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / ".agents/skills"
BUILD = SKILLS / "sv-project-build/scripts"
spec = importlib.util.spec_from_file_location("sv_project", BUILD / "project.py")
assert spec is not None and spec.loader is not None
project = importlib.util.module_from_spec(spec)
spec.loader.exec_module(project)

PITCH_SCRIPT = SKILLS / "sv-pitch-editing/scripts/pitch.py"
pitch_spec = importlib.util.spec_from_file_location("sv_pitch", PITCH_SCRIPT)
assert pitch_spec is not None and pitch_spec.loader is not None
pitch = importlib.util.module_from_spec(pitch_spec)
pitch_spec.loader.exec_module(pitch)

BOUNDARY_SCRIPT = SKILLS / "sv-phoneme-edit/scripts/boundary.py"
boundary_spec = importlib.util.spec_from_file_location("sv_boundary", BOUNDARY_SCRIPT)
assert boundary_spec is not None and boundary_spec.loader is not None
boundary = importlib.util.module_from_spec(boundary_spec)
boundary_spec.loader.exec_module(boundary)

from tools.host_session import ToolError, call_tool


def run_script(skill: str, script: str, args: dict[str, object]):
    path = SKILLS / skill / "scripts" / script
    return call_tool("sv_eval", {"source": path.read_text("utf-8"), "args": args})


def wait():
    result = call_tool("sv_render", {"action": "waitSynthesis"})
    assert result["ready"] and result["synthesisJobs"] == 0


def assert_no_popups(label: str):
    window = call_tool("sv_host_info")["window"]
    assert window is not None and window["enabled"] is True and window["otherWindows"] == 0, (label, window)


def notes(args):
    return run_script("sv-project-edit", "notes.lua", args)


def refusal(operation, reason: str):
    try:
        operation()
    except ToolError as exc:
        assert reason in str(exc), exc
        return
    raise AssertionError(f"Expected script rejection containing {reason}")


def apply_note(plan):
    preview = notes(plan)
    assert notes({**plan, "apply": True, "expected": preview}) == {
        "changed": len(plan["targets"]),
        "field": plan["field"],
    }
    wait()
    return preview


def check_notes():
    first = {"track": "Lead", "group": "Window", "index": 1}
    second = {**first, "index": 2}
    lyric = {"field": "lyrics", "targets": [{**first, "value": "さ"}, {**second, "value": "し"}]}
    snapshot = notes(lyric)
    other = {"field": "pitch", "targets": [{**second, "value": 63}]}
    apply_note(other)
    refusal(lambda: notes({**lyric, "apply": True, "expected": snapshot}), "stale preview")
    reread = notes(lyric)
    assert reread["edits"][0]["before"] == snapshot["edits"][0]["before"]
    assert reread["edits"][1]["before"]["pitch"] == 63
    apply_note(lyric)
    assert notes({"field": "lyrics", "targets": [{**first, "value": "す"}]})["edits"][0]["before"]["lyrics"] == "さ"
    refusal(
        lambda: notes({"field": "pitch", "targets": [{**first, "value": 62}, {**first, "value": 63}]}),
        "Duplicate note",
    )
    refusal(
        lambda: notes({"field": "pitch", "targets": [{**first, "index": 99, "value": 62}]}),
        "Invalid 1-based note index",
    )
    assert_no_popups("after check_notes")
    print("checked stale second target, pitch, lyrics, duplicate and out-of-range refusals")


def _slice_pcm(wav_path: str, start_s: float, end_s: float) -> bytes:
    with wave.open(wav_path, "rb") as audio:
        rate = audio.getframerate()
        width = audio.getsampwidth()
        channels = audio.getnchannels()
        first = int(start_s * rate)
        last = min(audio.getnframes(), int(end_s * rate))
        raw = audio.readframes(audio.getnframes())
    stride = width * channels
    return raw[first * stride : last * stride]


def check_phones(folder: Path):
    def render(tag: str) -> bytes:
        job = call_tool(
            "sv_render",
            {
                "action": "start",
                "destination": str(folder),
                "filename": tag,
                "mixdown": False,
                "tracks": ["Reply"],
                "channels": 1,
                "sampleRate": 48000,
                "bitDepth": 16,
            },
        )
        result = call_tool("sv_render", {"action": "wait"})
        assert result["state"] == "idle" and result["lastExport"]["files"][0]["written"], result
        return _slice_pcm(job["files"][0], 2.6, 5.05)

    target = {"track": "Reply", "group": "Answer", "index": 2, "slot": 1, "symbol": "ts"}
    plan = {"field": "dur", "targets": [{**target, "value": 1.5}]}
    invalid = {**plan, "targets": [{**target, "value": 1.5, "symbol": "s"}]}
    refusal(lambda: notes(invalid), "target phoneme changed")

    def timing():
        location = call_tool(
            "sv_eval",
            {
                "source": """
local ti, gi = SVMCP.indexOf(SVMCP.group("Reply", "Answer"))
return {trackIndex=ti, groupIndex=gi}
"""
            },
        )
        return call_tool("sv_phoneme_timing", location)["notes"]

    before = timing()
    initial = render("before")
    control = render("control")
    preview = apply_note(plan)
    changed = render("change")

    def difference(a: bytes, b: bytes) -> int:
        x = memoryview(a).cast("h")
        y = memoryview(b).cast("h")
        return sum((i - j) ** 2 for i, j in zip(x, y, strict=True))

    print("consonant: squared PCM residual, A/A and A/B", difference(initial, control), difference(initial, changed))
    assert difference(initial, changed) > difference(initial, control)
    after = timing()
    result = notes({"field": "strength", "targets": [{**target, "value": 1.3}]})
    assert result["edits"][0]["previous"] == preview["edits"][0]["previous"]
    assert result["edits"][0]["following"] == preview["edits"][0]["following"]
    assert abs((after[1]["phonemes"][0]["end"] - after[1]["phonemes"][0]["start"])
               - (before[1]["phonemes"][0]["end"] - before[1]["phonemes"][0]["start"])) > 0.0005
    print("Japanese boundary before / after", before[1]["phonemes"], after[1]["phonemes"])
    print("preceding vowel before / after", before[0]["phonemes"][-1], after[0]["phonemes"][-1])
    apply_note({"field": "strength", "targets": [{**target, "value": 1.3}]})
    changed_lyric = {"field": "lyrics", "targets": [{"track": "Reply", "group": "Answer", "index": 2, "value": "あ"}]}
    refusal(lambda: notes(changed_lyric), "per-phone edits")
    clean = {"track": "Lead", "group": "Window", "index": 2, "value": "d o"}
    apply_note({"field": "phonemes", "targets": [clean]})
    observed = notes({"field": "phonemes", "targets": [{**clean, "value": "t o"}]})["edits"][0]
    assert observed["before"]["override"] == "d o"
    assert observed["reading"] == "d o"
    assert_no_popups("after check_phones")
    print("checked dur PCM diff, timing shift, strength, per-phone guard and explicit phonemes override")


def check_expression():
    def edit(request):
        return run_script("sv-expression", "expression.lua", request)

    voice = {"track": "Reply", "group": "Answer", "field": "paramLoudness", "value": -3}
    preview = edit(voice)
    applied = edit({**voice, "apply": True, "expected": preview})
    assert applied["value"] == -3
    catalog = call_tool("sv_list_singers")
    singer = next(s for s in catalog["installed"] if s["name"] == "Kasane Teto")
    modes = singer["vocalModes"]
    assert modes and len(modes) >= 2, singer
    mode_a, mode_b = modes[0], modes[1]
    request = {**voice, "field": "vocalMode", "mode": mode_a, "value": 0.8, "singer": singer}
    refusal(lambda: edit({**request, "mode": "Unknown Mode"}), "absent from the supplied singer")
    for mode, strength in ((mode_a, 0.8), (mode_b, 0.4), (mode_b, 0.0)):
        one = {**request, "mode": mode, "value": strength}
        prior = edit(one)
        update = edit({**one, "apply": True, "expected": prior})
        assert not update["inherited"] and abs(update["value"] - strength) < 1e-4, update
    assert_no_popups("after vocal modes")
    print("checked singer catalog, vocalMode lanes, inheritance and reset")

    quarter = 705600000
    target = {"track": "Reply", "group": "Answer", "field": "loudness", "first": 0, "last": 3 * quarter}
    window = {**target, "points": [[quarter, 3], [2 * quarter, 3]]}
    refusal(lambda: edit({**window, "points": [[quarter, 999]]}), "outside parameter range")
    preview = edit(window)
    result = edit({**window, "apply": True, "expected": preview})
    assert result["count"] == 4, result
    measure = edit({**target, "threshold": 1.5})
    assert measure["secondsAbove"] > 0, measure
    assert edit({**target, "threshold": 12.0})["secondsAbove"] == 0
    refusal(lambda: edit({**window, "apply": True, "expected": preview}), "preview changed")
    assert_no_popups("after check_expression")
    print("checked voice, cubic window, threshold and stale curve", measure)


def check_pitch_compare(folder: Path, base_groups_path: Path):
    quarter = 705600000
    call_tool(
        "sv_eval",
        {
            "source": """
local g = SVMCP.group("Reply", "Answer"):getTarget()
local c = g:getParameter("pitchDelta")
SV:getProject():newUndoRecord()
c:add(SVMCP.args.onset, 0)
c:add(SVMCP.args.onset + SVMCP.args.dur // 2, 40)
c:add(SVMCP.args.onset + SVMCP.args.dur, 0)
""",
            "args": {"onset": quarter, "dur": quarter},
        },
    )
    wait()
    cand_svp = folder / "cand.svp"
    cand_groups_path = folder / "cand.groups.json"
    call_tool("sv_save_project", {"path": str(cand_svp)})
    project.capture(cand_svp, cand_groups_path, ["Reply"], None)
    rows = pitch.compare(project.read(base_groups_path), project.read(cand_groups_path))
    assert len(rows) == 3, rows
    assert rows[0]["all"]["max_abs_cents"] == 0, rows[0]
    assert rows[1]["central"]["median_cents"] > 20, rows[1]
    assert rows[2]["all"]["max_abs_cents"] == 0, rows[2]
    assert_no_popups("after check_pitch_compare")
    print("checked pitch.compare on two live captures:", rows[1]["central"])


def check_capture(folder: Path, source: Path) -> Path:
    groups = folder / "groups.json"
    phones = folder / "phones.json"
    result = project.capture(source, groups, ["Reply"], phones)
    assert result["notes"] == result["phones"]["notes"] == 3
    snapshot = project.read(groups)
    assert [m["bpm"] for m in snapshot["tempo"]] == [121, 114]
    (group,) = snapshot["groups"]
    assert group["name"] == "Answer"
    timing = project.read(phones)["Answer"]
    for n, t in zip(group["notes"], timing, strict=True):
        assert n["startSeconds"] == t["scoreStart"] and n["endSeconds"] == t["scoreEnd"]
    assert timing[1]["phonemes"][0]["symbol"] == "ts"
    assert abs(timing[1]["scoreEnd"] - 8 * 60 / 121) < 1e-6
    assert abs(timing[2]["scoreEnd"] - (8 * 60 / 121 + 2 * 60 / 114)) < 1e-6
    assert abs(timing[1]["end"] - timing[1]["scoreEnd"]) < 1e-6
    assert timing[1]["phonemes"][-1]["end"] == timing[1]["end"]
    win = boundary.window(snapshot, project.read(phones), "Reply", "Answer", 2)
    assert win["clockChecked"] and win["notes"][1]["phones"][0]["symbol"] == "ts"
    assert_no_popups("after check_capture")
    print("checked reopened tempo map, Japanese phones, boundary.py and microsecond score/timing alignment")
    return groups


def main(folder: Path):
    example = project.read(BUILD / "example.json")
    baseline = folder / "demo.svp"
    with project.session() as pid:
        print("owned host", pid)
        created = project.build(example, baseline, None)
        assert created["tracks"] == ["Lead", "Reply"] and created["notes"] == 7, created
        digest = sha256(baseline.read_bytes()).digest()
        base_groups = check_capture(folder, baseline)
        wait()
        check_notes()
        call_tool("sv_open_project", {"path": str(baseline), "discardChanges": True})
        wait()
        check_phones(folder)
        call_tool("sv_open_project", {"path": str(baseline), "discardChanges": True})
        wait()
        check_expression()
        call_tool("sv_open_project", {"path": str(baseline), "discardChanges": True})
        wait()
        check_pitch_compare(folder, base_groups)
        assert sha256(baseline.read_bytes()).digest() == digest
        print("skill host checks passed, source unchanged")


if __name__ == "__main__":
    with TemporaryDirectory(prefix="sv1-skill-") as temporary:
        main(Path(temporary).resolve())
