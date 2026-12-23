"""用新开的专用宿主和示例计划验收技能脚本。需要 Mai 和 Kasane Teto，拒绝复用已有宿主。"""

import importlib.util
import json
import wave
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / ".agents/skills"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


project = _load_module("sv_project", SKILLS / "sv-project-build/scripts/project.py")
pitch = _load_module("sv_pitch", SKILLS / "sv-pitch-editing/scripts/pitch.py")
boundary = _load_module("sv_boundary", SKILLS / "sv-phoneme-edit/scripts/boundary.py")
blind_pack = _load_module("sv_blind_pack", SKILLS / "sv-render-review/scripts/blind_pack.py")
kana = _load_module("sv_kana", SKILLS / "sv-lyrics/scripts/kana.py")
arrange = _load_module("sv_arrange", SKILLS / "sv-vocal-arrangement/scripts/arrange.py")

from tools import host_window, phrase_audio, phrase_review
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


BUILD = SKILLS / "sv-project-build/scripts"


def check_parameter_definitions():
    catalog = call_tool("sv_list_singers")
    singer = next(s for s in catalog["installed"] if s["name"] == "Kasane Teto")
    assert singer["vocalModes"], singer
    mode_lane = "vocalMode_" + singer["vocalModes"][0]
    expected_defs = {
        "pitchDelta": ([-1200.0, 1200.0], 0.0),
        "vibratoEnv": ([0.0, 2.0], 1.0),
        "loudness": ([-48.0, 24.0], 0.0),
        "tension": ([-2.0, 2.0], 0.0),
        "breathiness": ([-2.0, 2.0], 0.0),
        "voicing": ([0.0, 1.0], 1.0),
        "gender": ([-2.0, 2.0], 0.0),
        "toneShift": ([-800.0, 800.0], 0.0),
        mode_lane: ([-150.0, 150.0], 0.0),
    }
    observed = call_tool(
        "sv_eval",
        {
            "source": """
local ref = SVMCP.group("Reply", "Answer")
local g = ref:getTarget()
local defs = {}
for _, name in ipairs(SVMCP.args.lanes) do
    local d = g:getParameter(name):getDefinition()
    defs[name] = {range = d.range, defaultValue = d.defaultValue}
end
local voice_before = ref:getVoice()
local note = g:getNote(1)
local attr_before = note:getAttributes()
ref:setVoice({
    tF0Left = 0.08, tF0Right = 0.08, dF0Left = 0.12, dF0Right = 0.12,
    tF0VbrStart = 0.2, tF0VbrLeft = 0.15, tF0VbrRight = 0.15, dF0Vbr = 0.8, fF0Vbr = 5.5,
    paramLoudness = -1.5, paramTension = 0.2, paramBreathiness = -0.1, paramGender = 0.1, paramToneShift = 50,
})
local voice_after = ref:getVoice()
note:setAttributes({
    tF0Offset = -0.02, tF0Left = 0.07, tF0Right = 0.09, dF0Left = 0.1, dF0Right = 0.1,
    tF0VbrStart = 0.22, tF0VbrLeft = 0.1, tF0VbrRight = 0.1, dF0Vbr = 0.5, pF0Vbr = 0.3,
    fF0Vbr = 5.2, dF0Jitter = 0.1, dF0VbrMod = 0.05, tNoteOffset = 0.01,
    rTone = 0.2, rIntonation = 0.4, exprGroup = "test",
    dur = {1.1}, alt = {1}, strength = {1.2},
})
local attr_after = note:getAttributes()
return {defs = defs, voiceBefore = voice_before, voiceAfter = voice_after, attrBefore = attr_before, attrAfter = attr_after}
""",
            "args": {"lanes": list(expected_defs)},
        },
    )
    for lane, (exp_range, exp_default) in expected_defs.items():
        actual = observed["defs"][lane]
        assert actual["range"] == exp_range and actual["defaultValue"] == exp_default, (lane, actual, exp_range, exp_default)
    expected_voice = {
        "tF0Left": 0.08, "tF0Right": 0.08, "dF0Left": 0.12, "dF0Right": 0.12,
        "tF0VbrStart": 0.2, "tF0VbrLeft": 0.15, "tF0VbrRight": 0.15, "dF0Vbr": 0.8, "fF0Vbr": 5.5,
        "paramLoudness": -1.5, "paramTension": 0.2, "paramBreathiness": -0.1, "paramGender": 0.1, "paramToneShift": 50,
    }
    for key, val in expected_voice.items():
        assert abs(observed["voiceAfter"][key] - val) < 1e-4, (key, observed["voiceAfter"][key], val)
    assert "vocalModeParams" not in observed["voiceBefore"], observed["voiceBefore"]
    assert "vocalModeParams" not in observed["voiceAfter"], observed["voiceAfter"]
    expected_attr = {
        "tF0Offset": -0.02, "tF0Left": 0.07, "tF0Right": 0.09, "dF0Left": 0.1, "dF0Right": 0.1,
        "tF0VbrStart": 0.22, "tF0VbrLeft": 0.1, "tF0VbrRight": 0.1, "dF0Vbr": 0.5, "pF0Vbr": 0.3,
        "fF0Vbr": 5.2, "dF0Jitter": 0.1, "dF0VbrMod": 0.05, "tNoteOffset": 0.01,
        "rTone": 0.2, "rIntonation": 0.4, "exprGroup": "test",
    }
    for key, val in expected_attr.items():
        got = observed["attrAfter"][key]
        if isinstance(val, str):
            assert got == val, (key, got, val)
        else:
            assert abs(got - val) < 1e-4, (key, got, val)
    for key, val in (("dur", [1.1]), ("alt", [1]), ("strength", [1.2])):
        got = observed["attrAfter"][key]
        assert len(got) == 1 and abs(got[0] - val[0]) < 1e-4, (key, got, val)
    assert_no_popups("after check_parameter_definitions")
    print("checked live 1.11.0b1 parameter definitions (9 NoteGroup lanes), 14 voice keys and 20 note attributes")


def check_expression(folder: Path, base_groups_path: Path, base_phones_path: Path):
    def edit(request):
        if request.get("apply"):
            # Stop a delayed automatic preview in this dedicated test session.
            call_tool("sv_eval", {"source": "SV:getPlayback():stop(); return true"})
        return run_script("sv-expression", "expression.lua", request)

    def render_stereo(tag: str) -> dict[str, str]:
        job = call_tool(
            "sv_render",
            {
                "action": "start",
                "destination": str(folder),
                "filename": tag,
                "mixdown": True,
                "tracks": ["Lead", "Reply"],
                "channels": 2,
                "sampleRate": 48000,
                "bitDepth": 24,
            },
        )
        result = call_tool("sv_render", {"action": "wait"})
        assert result["state"] == "idle" and not result["lastExport"]["aborted"], result
        files = result["lastExport"]["files"]
        assert len(files) == 3 and all(item["written"] for item in files), result
        assert [item["path"] for item in files] == job["files"], (job, result)
        return {
            "Lead": next(Path(p).name for p in job["files"] if p.endswith("_Lead.wav")),
            "Reply": next(Path(p).name for p in job["files"] if p.endswith("_Reply.wav")),
            "mix": next(Path(p).name for p in job["files"] if p.endswith("_MixDown.wav")),
        }

    voice = {"track": "Reply", "group": "Answer", "field": "paramLoudness", "value": -3}
    preview = edit(voice)
    applied = edit({**voice, "apply": True, "expected": preview})
    assert applied["value"] == -3
    wait()
    catalog = call_tool("sv_list_singers")
    singer = next(s for s in catalog["installed"] if s["name"] == "Kasane Teto")
    modes = singer["vocalModes"]
    assert modes and len(modes) >= 2, singer
    mode_a, mode_b = modes[0], modes[1]
    request = {**voice, "field": "vocalMode", "mode": mode_a, "value": 80, "singer": singer}
    refusal(lambda: edit({**request, "mode": "Unknown Mode"}), "absent from the supplied singer")
    refusal(lambda: edit({**request, "value": 151}), "outside parameter range")
    refusal(lambda: edit({**request, "value": -151}), "outside parameter range")

    wait()
    render_stereo("expr_warmup")
    manifest_a = render_stereo("expr_A")
    manifest_a2 = render_stereo("expr_A2")
    prior_a = edit(request)
    if prior_a["inherited"]:
        local = {**voice, "field": "vocalMode_" + mode_a, "singer": singer, "first": 0,
                 "last": 705600000, "points": [[352800000, 30]]}
        refusal(lambda: edit(local), "cannot change vocal mode inheritance")
    update_a = edit({**request, "apply": True, "expected": prior_a})
    assert not update_a["inherited"] and abs(update_a["value"] - 80) < 1e-4, update_a
    wait()
    manifest_b = render_stereo("expr_B")

    first = phrase_review.frame(2.6)
    stop = phrase_review.frame(5.05)
    pcm_a = phrase_audio.clip(folder / manifest_a["Reply"], first, stop)
    pcm_a2 = phrase_audio.clip(folder / manifest_a2["Reply"], first, stop)
    pcm_b = phrase_audio.clip(folder / manifest_b["Reply"], first, stop)
    res_aa = phrase_audio.difference(pcm_a, pcm_a2)
    res_ab = phrase_audio.difference(pcm_a, pcm_b)
    print(f"vocalMode {mode_a}=80 stereo 24-bit PCM residual: A/A={res_aa}, A/B={res_ab}")
    assert res_ab["rms"] > res_aa["rms"] and res_ab["peak"] > res_aa["peak"], (res_aa, res_ab)

    for tag, manifest in (("expr_A", manifest_a), ("expr_A2", manifest_a2), ("expr_B", manifest_b)):
        (folder / f"{tag}.files.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    job_path = folder / "expr_job.json"
    job_path.write_text(
        json.dumps(
            {
                "intent": f"Apply vocalMode {mode_a}=80 to Reply while keeping Lead unchanged",
                "range": [2.6, 5.05],
                "groups": str(base_groups_path),
                "phones": str(base_phones_path),
                "audio": {
                    "origin": 0,
                    "before": "expr_A.files.json",
                    "repeat": "expr_A2.files.json",
                    "after": "expr_B.files.json",
                    "tracks": {"Lead": "keep", "Reply": "change", "mix": "change"},
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    svg_path = folder / "reply.svg"
    png_path = folder / "reply.png"
    review_svg = phrase_review.review(job_path, ("Reply", svg_path))
    review_png = phrase_review.review(job_path, ("Reply", png_path))
    assert review_svg["status"] == "pass" and review_png["status"] == "pass", (review_svg, review_png)
    assert svg_path.stat().st_size > 0 and "<svg" in svg_path.read_text("utf-8"), svg_path
    assert png_path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"), png_path

    blind_dir = folder / "blind"
    blind_pack.pack(folder / manifest_a["Reply"], folder / manifest_b["Reply"], blind_dir, 0, 2.6, 5.05, True, True)
    clips = sorted((blind_dir / "public").glob("*.wav"))
    key = json.loads((blind_dir / "key.json").read_text("utf-8"))
    assert len(clips) == 3 and len(key["clips"]) == 3 and key["match_rms"] is True, (clips, key)

    for mode, strength in ((mode_b, -30), (mode_b, 0)):
        one = {**request, "mode": mode, "value": strength}
        prior = edit(one)
        update = edit({**one, "apply": True, "expected": prior})
        assert not update["inherited"] and abs(update["value"] - strength) < 1e-4, update
    assert_no_popups("after vocal modes")
    print("checked singer catalog, vocalMode (-30/0/80), A/A/B PCM, phrase_review plots and blind_pack")

    quarter = 705600000
    target = {"track": "Reply", "group": "Answer", "field": "loudness", "first": 0, "last": 3 * quarter}
    local_mode = {**target, "field": "vocalMode_" + mode_a, "singer": singer,
                  "first": quarter, "points": [[2 * quarter, 30]]}
    refusal(lambda: edit({**local_mode, "field": "vocalMode_Bogus"}), "absent from the supplied singer")
    refusal(lambda: edit({**local_mode, "value": 30}), "interior points")
    refusal(lambda: edit({**request, "points": local_mode["points"]}), "local window")
    preview = edit(local_mode)
    assert preview["insert"] == [[quarter, 80], [2 * quarter, 30], [3 * quarter, 80]], preview
    assert edit({**local_mode, "apply": True, "expected": preview})["count"] == 5
    refusal(lambda: edit(local_mode), "unchanged")
    wait()
    saved = str(folder / "window.svp")
    call_tool("sv_save_project", {"path": saved})
    call_tool("sv_open_project", {"path": saved})
    wait()
    observed = edit({**local_mode, "points": [[2 * quarter, 0]]})
    expected = sorted(preview["before"] + preview["insert"])
    assert observed["before"] == expected and not observed["inherited"], observed
    print("checked local vocal mode, outer knots and inheritance after reopen")

    # Mutate a different part of the live project between preview and apply.
    stale = {**local_mode, "points": [[2 * quarter, 0]], "apply": True, "expected": observed}

    def lane():
        return call_tool("sv_eval", {"source": """
local ref = SVMCP.group("Reply", "Answer")
return ref:getTarget():getParameter(SVMCP.args.field):getAllPoints()
""", "args": {"field": local_mode["field"]}})

    location = call_tool("sv_eval", {"source": """
local ti, gi = SVMCP.indexOf(SVMCP.group("Reply", "Answer"))
return {trackIndex=ti, groupIndex=gi}
"""})
    assert observed["binding"]["name"] == singer["name"]
    call_tool("sv_set_singer", {**location, "singer": "Mai"})
    wait()
    before = lane()
    refusal(lambda: edit(stale), "Effective singer changed")
    assert lane() == before
    call_tool("sv_open_project", {"path": saved, "discardChanges": True})
    wait()
    stale["expected"] = edit({**local_mode, "points": stale["points"]})
    call_tool("sv_eval", {"source": """
SV:getProject():newUndoRecord()
local other = SV:create("NoteGroupReference")
other:setTarget(SVMCP.group("Reply", "Answer"):getTarget())
other:setTimeOffset(16 * SV.QUARTER)
SVMCP.track("Lead"):addGroupReference(other)
return true
"""})
    wait()
    refusal(lambda: edit(stale), "Shared vocal mode lane")
    assert lane() == expected
    call_tool("sv_open_project", {"path": saved, "discardChanges": True})
    wait()
    print("checked stale singer override and newly shared group reject the saved preview")

    refusal(lambda: edit({**target, "field": "rapIntonation", "points": [[quarter, 0.6]]}), "Unknown automation lane")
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
    print("checked voice, rapIntonation, cubic window, threshold and stale curve", measure)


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


def check_window_and_offline_skills(folder: Path, baseline: Path):
    shot_path = folder / "window.png"
    shot = host_window.snapshot(shot_path)
    assert shot["enabled"] is True and shot["otherWindows"] == [], shot
    assert shot_path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"), shot
    assert_no_popups("after host_window")

    all_groups = folder / "all_groups.json"
    all_phones = folder / "all_phones.json"
    project.capture(baseline, all_groups, ["Lead", "Reply"], all_phones)
    audited = kana.audit(project.read(all_groups)["groups"], None)
    assert len(audited) == 2 and {r["track"] for r in audited} == {"Lead", "Reply"}, audited
    lead_row = next(r for r in audited if r["track"] == "Lead")
    assert lead_row["count"] == 5, lead_row

    score_path = SKILLS / "sv-vocal-arrangement/references/example.json"
    score = json.loads(score_path.read_text(encoding="utf-8-sig"), object_pairs_hook=arrange.unique, parse_float=Decimal)
    plan = arrange.arrange(score)
    assert [t["name"] for t in plan["tracks"]] == ["Lead", "Reply"], plan
    assert all(t["groups"] for t in plan["tracks"]), plan
    print("checked host_window PrintWindow screenshot, kana.audit and arrange.arrange")


def check_capture(folder: Path, source: Path) -> tuple[Path, Path]:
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
    return groups, phones


def initialize_phrases(destination: Path):
    # SV1 can populate adjacent tF0 attributes on the first edit of each new group.
    # Establish a stable, reopened baseline without relaxing the neighbor checks.
    def score():
        return call_tool("sv_eval", {"source": """
local rows = {}
for _, pair in ipairs({{"Lead", "Window"}, {"Reply", "Answer"}}) do
    local g = SVMCP.group(pair[1], pair[2]):getTarget()
    for i = 1, g:getNumNotes() do
        local n = g:getNote(i)
        rows[#rows + 1] = {n:getPitch(), n:getOnset(), n:getDuration(), n:getLyrics(), n:getPhonemes()}
    end
end
return rows
"""})

    before = score()
    for track, group in (("Lead", "Window"), ("Reply", "Answer")):
        for pitch in (63, 62):
            apply_note({"field": "pitch", "targets": [{"track": track, "group": group, "index": 2, "value": pitch}]})
    assert score() == before
    call_tool("sv_save_project", {"path": str(destination)})
    call_tool("sv_open_project", {"path": str(destination)})
    wait()
    assert score() == before


def main(folder: Path):
    example = project.read(BUILD / "example.json")
    source = folder / "demo.svp"
    baseline = folder / "baseline.svp"
    with project.session() as pid:
        print("owned host", pid)
        created = project.build(example, source, None)
        assert set(created) == {"path", "groups", "notes", "tracks"}, created
        assert created["tracks"] == ["Lead", "Reply"] and created["notes"] == 7, created
        original = sha256(source.read_bytes()).digest()
        initialize_phrases(baseline)
        digest = sha256(baseline.read_bytes()).digest()
        base_groups, base_phones = check_capture(folder, baseline)
        wait()
        check_parameter_definitions()
        call_tool("sv_open_project", {"path": str(baseline), "discardChanges": True})
        wait()
        check_notes()
        call_tool("sv_open_project", {"path": str(baseline), "discardChanges": True})
        wait()
        check_phones(folder)
        call_tool("sv_open_project", {"path": str(baseline), "discardChanges": True})
        wait()
        check_expression(folder, base_groups, base_phones)
        call_tool("sv_open_project", {"path": str(baseline), "discardChanges": True})
        wait()
        check_pitch_compare(folder, base_groups)
        call_tool("sv_open_project", {"path": str(baseline), "discardChanges": True})
        wait()
        check_window_and_offline_skills(folder, baseline)
        assert sha256(source.read_bytes()).digest() == original
        assert sha256(baseline.read_bytes()).digest() == digest
        print("skill host checks passed, source unchanged")


if __name__ == "__main__":
    with TemporaryDirectory(prefix="sv1-skill-") as temporary:
        main(Path(temporary).resolve())
