"""用新开的专用宿主和示例计划验收工具脚本。需要星尘和 AVER AI 2，拒绝复用已有宿主。"""

import wave
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from tools import project
from tools.host_session import ToolError, call_tool
from tools.phrase_review import read


def wait():
    result = call_tool("sv_render", {"action": "waitSynthesis"})
    assert result["ready"] and result["synthesisJobs"] == 0


def notes(args):
    return project.lua("notes.lua", args)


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
    lyric = {"field": "lyrics", "targets": [{**first, "value": "她"}, {**second, "value": "它"}]}
    snapshot = notes(lyric)
    other = {"field": "pitch", "targets": [{**second, "value": 63}]}
    apply_note(other)
    refusal(lambda: notes({**lyric, "apply": True, "expected": snapshot}), "stale preview")
    reread = notes(lyric)
    assert reread["edits"][0]["before"] == snapshot["edits"][0]["before"]
    assert reread["edits"][1]["before"]["pitch"] == 63
    apply_note(lyric)
    assert notes({"field": "lyrics", "targets": [{**first, "value": "又"}]})["edits"][0]["before"]["lyrics"] == "她"
    call_tool(
        "sv_eval",
        {
            "source": """
local ref = SVMCP.group("Lead", "Window")
local p = SV:getProject()
p:newUndoRecord()
ref:setTimeRange(ref:getOnset() + SV.QUARTER, ref:getDuration() - SV.QUARTER)
"""
        },
    )
    refusal(lambda: notes({"field": "pitch", "targets": [{**first, "value": 62}]}), "outside the reference")
    print("checked stale second target, pitch, lyrics and clipped notes")


def check_phones(folder: Path):
    def render(tag):
        job = call_tool(
            "sv_render",
            {
                "action": "start",
                "destination": str(folder),
                "filename": tag,
                "mixdown": False,
                "tracks": ["Reply"],
                "range": [2.6, 5.05],
                "channels": 1,
                "sampleRate": 48000,
                "bitDepth": 16,
            },
        )
        result = call_tool("sv_render", {"action": "wait"})
        assert result["state"] == "idle" and result["lastExport"]["files"][0]["written"], result
        with wave.open(job["files"][0], "rb") as audio:
            return audio.readframes(audio.getnframes())

    target = {"track": "Reply", "group": "Answer", "index": 2, "slot": 1, "symbol": "ts"}
    plan = {"field": "leftOffset", "targets": [{**target, "value": -0.025}]}
    invalid = {**plan, "targets": [{**target, "value": -0.025, "symbol": "s"}]}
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

    def difference(a, b):
        x = memoryview(a).cast("h")
        y = memoryview(b).cast("h")
        return sum((i - j) ** 2 for i, j in zip(x, y, strict=True))

    print("consonant: squared PCM residual, A/A and A/B", difference(initial, control), difference(initial, changed))
    assert difference(initial, changed) > difference(initial, control)
    after = timing()
    result = notes({"field": "strength", "targets": [{**target, "value": 0.1}]})
    assert result["edits"][0]["previous"] == preview["edits"][0]["previous"]
    assert result["edits"][0]["following"] == preview["edits"][0]["following"]
    assert before[1]["start"] == after[1]["start"]
    print("Japanese boundary before / after", before[1]["phonemes"], after[1]["phonemes"])
    print("preceding vowel before / after", before[0]["phonemes"][-1], after[0]["phonemes"][-1])
    apply_note({"field": "strength", "targets": [{**target, "value": 0.1}]})
    changed_lyric = {"field": "lyrics", "targets": [{"track": "Reply", "group": "Answer", "index": 2, "value": "あ"}]}
    refusal(lambda: notes(changed_lyric), "per-phone edits")
    first = {"track": "Lead", "group": "Window", "index": 1}
    refusal(lambda: notes({"field": "glide", "targets": [{**first, "slot": 2, "symbol": "ia"}]}), "Set X-SAMPA")
    apply_note({"field": "xsampa", "targets": [first]})
    view = notes({"field": "phonemes", "targets": [{**first, "value": "j a"}]})
    print("Mandarin stored and computed", view["edits"][0])
    glide = {"field": "glide", "targets": [{**first, "slot": 2, "symbol": "xsampa:ia"}]}
    proposed = apply_note(glide)["edits"][0]["value"]
    observed = notes({"field": "phonemes", "targets": [{**first, "value": "j a"}]})["edits"][0]
    print("Mandarin result", proposed, observed["phones"])
    assert observed["before"]["override"] == proposed
    assert " ".join(p["symbol"].removeprefix("xsampa:") for p in observed["phones"]) == proposed


def check_expression(folder: Path):
    def edit(request):
        if request["field"] == "vocalModeParams":
            request = {**request, "project": call_tool("sv_host_info")["project"]}
        return project.lua("expression.lua", request)

    voice = {"track": "Reply", "group": "Answer", "field": "paramLoudness", "value": -3}
    preview = edit(voice)
    applied = edit({**voice, "apply": True, "expected": preview})
    assert applied["value"] == -3
    # Mode edits check the saved reference against the live one. Keep demo.svp unchanged.
    call_tool("sv_save_project", {"path": str(folder / "expression.svp")})
    catalog = call_tool("sv_list_singers")
    singer = next(s for s in catalog["installed"] if s["name"] == "AVER AI 2")
    request = {**voice, "field": "vocalModeParams", "mode": "Powerful", "value": 50, "singer": singer}
    refusal(lambda: edit({**request, "mode": "Unknown Mode"}), "absent from the supplied singer")
    refusal(lambda: edit(request), "detach=true")
    for mode, strength, detach in (("Powerful", 50, True), ("Soft", 20, False), ("Soft", 0, False)):
        one = {**request, "mode": mode, "value": strength, "detach": detach}
        prior = edit(one)
        # Inheritance changes take effect after the previous Lua call returns.
        assert prior["inherited"] is detach, prior
        update = edit({**one, "apply": True, "expected": prior})
        assert update["detachRequested"] is detach, update
        assert update["value"] == {"pitch": strength, "timbre": strength, "pronunciation": strength}, update
        call_tool("sv_save_project")
    final = edit({**request, "value": 80})
    assert set(final["voice"]["vocalModeParams"]["Powerful"].values()) == {50}
    assert final["voice"]["paramLoudness"] == -3 and not final["inherited"]
    print("checked singer catalog, strength, inheritance and preserved prior mode")
    quarter = 705600000
    target = {"track": "Reply", "group": "Answer", "field": "loudness", "first": 0, "last": 3 * quarter}
    window = {**target, "points": [[quarter, 3], [2 * quarter, 3]], "newLinear": True}
    call_tool(
        "sv_eval",
        {
            "source": """
local curve = SVMCP.group("Reply", "Answer"):getTarget():getParameter("loudness")
SV:getProject():newUndoRecord()
curve:setInterpolationMethod("Linear")
assert(curve:getInterpolationMethod() == "linear" and #curve:getAllPoints() == 0)
"""
        },
    )
    refusal(lambda: edit({**target, "points": window["points"]}), "newLinear=true")
    refusal(lambda: edit({**window, "points": [[quarter, 999]]}), "outside parameter range")
    other = {**window, "points": [[quarter, 1], [2 * quarter, 1]]}
    stale = edit(other)
    preview = edit(window)
    result = edit({**window, "apply": True, "expected": preview})
    assert result["count"] == 4 and result["mode"] == "linear", result
    measure = edit({**target, "threshold": 1.5})
    # This group begins on beat 6, with a tempo change on beat 8.
    assert abs(measure["secondsAbove"] - (1.5 * 60 / 121 + 0.5 * 60 / 114)) < 1e-6, measure
    assert edit({**target, "threshold": 3})["secondsAbove"] == 0
    refusal(lambda: edit(window), "No value changes")
    refusal(lambda: edit({**other, "apply": True, "expected": stale}), "refresh the complete preview")
    print("checked voice, linear window, threshold and stale curve", measure)


def check_group_and_curve():
    group = project.lua("add_group.lua", {
        "track": "Reply", "name": "Coda",
        "notes": [{"start": 6.0, "end": 6.5, "pitch": 62, "lyrics": "あ"}],
    })
    assert group["track"] == "Reply" and group["group"] == "Coda" and group["notes"] == 1, group
    target = {"track": "Reply", "group": "Coda", "param": "loudness"}
    written = project.lua("write_curve.lua", {**target, "points": [[6.0, -3], [6.4, 0]]})
    assert written["points"] == 2 and written["interpolation"] == "linear", written
    cleared = project.lua("write_curve.lua", {**target, "points": []})
    assert cleared["replaced"] == 2 and cleared["points"] == 0, cleared
    print("checked group creation and curve replacement")


def check_bake(folder, source):
    def bake(request):
        return project.lua("bake.lua", request)

    transfer = folder / "transfer.svp"
    call_tool("sv_save_project", {"path": str(transfer)})
    wait()
    targets = [{"track": "Lead", "group": "Window"}, {"track": "Reply", "group": "Answer"}]
    plan = {"targets": targets}
    refusal(lambda: bake({"targets": [targets[0], targets[0]]}), "duplicate target")
    prior = bake(plan)
    request = {
        **plan,
        "apply": True,
        "expected": prior,
        "sourcePath": str(source),
        "copyPath": str(transfer),
        "confirmTransferOnly": True,
    }
    refusal(lambda: bake({**request, "sourcePath": str(transfer)}), "separately saved")
    refusal(lambda: bake({**request, "expected": {}}), "stale pitch")
    baked = bake(request)
    assert baked["groups"] == 2 and baked["points"] == sum(len(t["points"]) for t in prior["groups"])
    wait()
    refusal(lambda: bake(plan), "Existing pitchDelta")
    call_tool("sv_save_project")
    call_tool("sv_open_project", {"path": str(transfer)})
    wait()
    observed = call_tool(
        "sv_eval",
        {
            "source": """
local result = {}
for _, t in ipairs(SVMCP.args.targets) do
    local g = SVMCP.group(t.track, t.group):getTarget()
    result[#result+1] = g:getParameter("pitchDelta"):getAllPoints()
end
return result
""",
            "args": plan,
        },
    )
    for expected, actual in zip(prior["groups"], observed, strict=True):
        for (b, cents), (pos, delta) in zip(expected["points"], actual, strict=True):
            assert b == pos and abs(cents - delta) < 0.001
    print("checked transfer copy after reopening", baked["points"])


def check_capture(folder: Path, source: Path):
    groups = folder / "groups.json"
    phones = folder / "phones.json"
    result = project.capture(source, groups, ["Reply"], phones)
    assert isinstance(result["phones"], dict)
    assert result["notes"] == result["phones"]["notes"] == 3
    snapshot = read(groups)
    assert [m["bpm"] for m in snapshot["tempo"]] == [121, 114]
    (group,) = snapshot["groups"]
    assert group["name"] == "Answer"
    timing = read(phones)["Answer"]
    for n, t in zip(group["notes"], timing, strict=True):
        assert n["startSeconds"] == t["scoreStart"] and n["endSeconds"] == t["scoreEnd"]
    assert timing[1]["phonemes"][0]["symbol"] == "ts"
    assert abs(timing[1]["scoreEnd"] - 8 * 60 / 121) < 1e-6
    assert abs(timing[2]["scoreEnd"] - (8 * 60 / 121 + 2 * 60 / 114)) < 1e-6
    assert abs(timing[1]["end"] - timing[1]["scoreEnd"]) > 0.0001
    print("checked reopened tempo map, Japanese phones and independent score and synthesis times")


def main(folder: Path):
    example = read(Path(__file__).resolve().parents[1] / "examples/project.json")
    # Exercise the optional Mandarin branch alongside the default Japanese reply.
    example["tracks"][0]["language"] = "mandarin"
    for note, lyric in zip(example["tracks"][0]["groups"][0]["notes"], "家花开了", strict=True):
        note["lyrics"] = lyric
    baseline = folder / "demo.svp"
    with project.session() as pid:
        print("owned host", pid)
        created = project.build(example, baseline, None)
        assert created["tracks"] == ["Lead", "Reply"] and created["notes"] == 7, created
        digest = sha256(baseline.read_bytes()).digest()
        check_capture(folder, baseline)
        wait()
        check_notes()
        call_tool("sv_open_project", {"path": str(baseline), "discardChanges": True})
        wait()
        check_phones(folder)
        call_tool("sv_open_project", {"path": str(baseline), "discardChanges": True})
        wait()
        check_expression(folder)
        check_group_and_curve()
        call_tool("sv_open_project", {"path": str(baseline), "discardChanges": True})
        wait()
        check_bake(folder, baseline)
        assert sha256(baseline.read_bytes()).digest() == digest
        print("tool host checks passed, source unchanged")


if __name__ == "__main__":
    with TemporaryDirectory(prefix="sv2-tools-") as temporary:
        main(Path(temporary).resolve())
