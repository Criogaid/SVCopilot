"""声库扫描的设置、谱面和导出流程。只用临时目录和假宿主。"""

import io
import json
import sys
import unittest
from contextlib import redirect_stderr
from functools import cached_property
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, call, patch

from tools import voice_sweep as sweep
from tools.tests.audio_fixtures import cli
from tools.tests.project_fixtures import run_lua_test

NAME = "歌手"
MODES = ["Soft", "强声"]
SINGER: dict[str, object] = {"name": NAME, "backendType": "AI", "version": "2", "vocalModes": MODES}
TRACKS = ["sweep", "holdout", "combined"]


def plan_tracks(modes: list[str], registers: tuple[int, ...] = (60,)):
    tracks = sweep.make_plan({**SINGER, "vocalModes": modes}, "japanese", registers)["tracks"]
    assert isinstance(tracks, list)
    return tracks


class SettingsTests(unittest.TestCase):
    def test_each_parameter_has_the_requested_steps_and_only_one_write_target(self):
        fields = {"loudness": "paramLoudness", "tension": "paramTension", "breathiness": "paramBreathiness",
                  "gender": "paramGender", "toneShift": "paramToneShift"}
        for holdout, steps in ((False, sweep.SWEEP), (True, sweep.HOLDOUT)):
            rows = sweep.settings([], holdout)
            self.assertEqual({r["control"] for r in rows if r["control"]}, {*fields, "mouthOpening", "voicing"})
            for control, values in steps.items():
                with self.subTest(holdout=holdout, control=control):
                    selected = [r for r in rows if r["control"] == control]
                    groups = [(r["value"], r["voice"]) for r in selected if r["scope"] == "group"]
                    curves = [(r["value"], r["curves"]) for r in selected if r["scope"] == "curve"]
                    expected = [(v, {fields[control]: v}) for v in values] if control in fields else []
                    self.assertCountEqual(groups, expected)
                    levels = values
                    if control in fields:
                        levels = () if holdout else values[-1:]
                    self.assertCountEqual(curves, [(v, {control: v}) for v in levels])
                    self.assertEqual(len(selected), len(groups) + len(curves))
                    for row in selected:
                        self.assertEqual(sum(bool(row[k]) for k in ("voice", "modes", "curves")), 1)

    def test_modes_scan_all_axes_together_and_separately(self):
        axes = ("pitch", "timbre", "pronunciation")
        for holdout in (False, True):
            rows = sweep.settings(MODES, holdout)
            for mode in MODES:
                with self.subTest(holdout=holdout, mode=mode):
                    selected = [r for r in rows if r["mode"] == mode]
                    expected = [("group", 75, None)] if holdout else [
                        ("group", 50, None), ("group", 100, None), ("curve", 100, None),
                        *(("group", 100, axis) for axis in axes)]
                    self.assertCountEqual([(r["scope"], r["value"], r["axis"]) for r in selected], expected)
                    for row in selected:
                        self.assertEqual(row["control"], "vocalMode")
                        self.assertEqual(row["voice"], {})
                        if row["scope"] == "curve":
                            self.assertEqual(row["curves"], {f"vocalMode_{mode}": 100})
                            self.assertEqual(row["modes"], {})
                        else:
                            values = {axis: row["value"] if row["axis"] in (axis, None) else 0 for axis in axes}
                            self.assertEqual(row["modes"], {mode: values})
                            self.assertEqual(row["curves"], {})

    def test_unique_group_names_and_unmodified_baselines_across_each_track(self):
        for track in plan_tracks(MODES) + plan_tracks([]):
            rows = track["settings"]
            self.assertEqual(len({r["id"] for r in rows}), len(rows))
            bases = [i for i, row in enumerate(rows) if row["control"] is None]
            self.assertEqual(bases[0], 0)
            self.assertGreaterEqual(len(bases), 4)
            self.assertGreater(bases[-1], len(rows) // 2)
            for i in bases:
                self.assertFalse(any(rows[i][key] for key in ("voice", "modes", "curves")))
                self.assertNotIn("parts", rows[i])
                self.assertNotIn("same", rows[i])
                self.assertIsNotNone(rows[i + 1]["control"])

    def test_combined_prediction_sources_exist_in_the_sweep(self):
        for modes in ([], MODES):
            with self.subTest(modes=modes):
                scan, _, combined = plan_tracks(modes)
                ids = {r["id"] for r in scan["settings"] if r["control"] is not None}
                rows = [r for r in combined["settings"] if r["control"] is not None]
                parts = {part for r in rows if r["same"] is None for part in r["parts"]}
                equivalents = {r["same"] for r in rows if r["same"] is not None}
                self.assertEqual((parts | equivalents) - ids, set())

    def test_combined_includes_each_pair_and_the_full_group_with_and_without_modes(self):
        for modes in ([], MODES):
            with self.subTest(modes=modes):
                tracks = plan_tracks(modes)
                self.assertEqual([t["name"] for t in tracks], TRACKS)
                controls = [sweep.setting(c, sweep.STACK[c], "group")["id"] for c in sweep.VOICE]
                voices = [sweep.setting("vocalMode", 50, "group", m)["id"] for m in modes]
                rows = [r for r in tracks[2]["settings"] if r["control"] is not None]
                pairs = [list(pair) for pair in combinations(controls + voices, 2)]
                self.assertEqual([r["parts"] for r in rows if r["same"] is None],
                                 [*pairs, controls, *([*controls, mode] for mode in voices)])
                self.assertEqual([r["parts"][0] for r in rows if r["same"] is not None], controls + voices)

    def test_combined_merges_each_part_and_matches_the_equivalent_group_value(self):
        scan, _, combined = plan_tracks(MODES)
        singles = {r["id"]: r for r in scan["settings"]}
        for row in combined["settings"]:
            if row["control"] is None:
                continue
            with self.subTest(setting=row["id"]):
                self.assertEqual(row["control"], "combined")
                self.assertEqual(row["id"], " + ".join(row["parts"]))
                if row["same"] is None:
                    parts = [singles[name] for name in row["parts"]]
                else:
                    group_id, curve_id = row["parts"]
                    group = singles[group_id]
                    curve = sweep.setting(group["control"], group["value"], "curve", group["mode"])
                    self.assertEqual(curve_id, curve["id"])
                    curve_value, = row["curves"].values()
                    total = group["value"] + curve_value
                    self.assertEqual(singles[row["same"]], sweep.setting(group["control"], total, "group", group["mode"]))
                    parts = [group, curve]
                for field in ("voice", "modes", "curves"):
                    merged = {}
                    for part in parts:
                        values = part[field]
                        assert isinstance(values, dict)
                        merged.update(values)
                    self.assertEqual(row[field], merged)

    def test_phrase_repeats_the_contour_with_a_long_final_note_and_a_rest(self):
        notes = sweep.phrase(["そ", "ら"], [57, 66], [0, 2])
        self.assertEqual([(n["lyrics"], n["pitch"], n["onset"], n["duration"], n["register"]) for n in notes],
                         [("そ", 57, 0, 1, 57), ("ら", 59, 1, 2, 57), ("そ", 66, 4, 1, 66), ("ら", 68, 5, 2, 66)])

    def test_holdout_uses_adjacent_midpoints_or_the_only_register(self):
        for registers, expected in [((57, 66, 75), [62, 70]), ((52, 58, 72, 76), [55, 65, 74]), ((63,), [63])]:
            scan, hold, combined = plan_tracks(MODES, registers)
            self.assertEqual(combined["phrase"], scan["phrase"])
            self.assertEqual(combined["length"], scan["length"])
            for track, places, words in ((scan, registers, "かみすての"), (hold, expected, "そらにゆめを")):
                self.assertEqual([n["register"] for n in track["phrase"]], [p for p in places for _ in words])
                self.assertEqual("".join(n["lyrics"] for n in track["phrase"]), words * len(places))
                self.assertEqual(track["length"], (len(words) + 2) * len(places))
            self.assertEqual([n["pitch"] - n["register"] for n in hold["phrase"][:6]], [0, 2, 4, 2, 0, -1])


class SweepTests(unittest.TestCase):
    inherit_on: str | None = None

    @cached_property
    def folder(self) -> Path:
        return Path(self.enterContext(TemporaryDirectory())).resolve() / "扫描"

    @property
    def pid(self) -> Path:
        return self.folder.parent / "host.pid"

    @cached_property
    def factory(self) -> Mock:
        return self.enterContext(patch.object(sweep, "Session", autospec=True))

    @property
    def session(self) -> Mock:
        return self.factory.return_value

    def setUp(self):
        self.session.check_host.return_value = {"project": {"fileName": "", "modified": False}, "productVersion": "2.3.1.0"}
        self.session.singers.return_value = [SINGER, {"name": "备选"}]
        self.session.render.return_value = {t: self.folder / f"干声 {t}.wav" for t in TRACKS}
        self.session.lua.side_effect = self.lua

    def lua(self, script, args):
        self.assertEqual(script, sweep.SCRIPT)
        self.session.check_host.assert_called_once_with()
        if "names" in args:
            self.assertEqual(args["names"], TRACKS)
            return len(TRACKS)
        groups = [{"track": t["name"], "name": r["id"], "vocalModeInherited": t["name"] == self.inherit_on or not r["modes"]}
                  for t in args["tracks"] for r in t["settings"]]
        capture = self.folder / "take.groups.json"
        capture.write_text(json.dumps({"groups": groups}), encoding="utf-8")
        self.session.capture.return_value = (capture, self.folder / "take.phones.json")
        return [[{"voice": {"observed": f"{t['name']} {i}"}} for i, _ in enumerate(t["settings"])]
                for t in args["tracks"]]

    def scan(self):
        return sweep.run(self.pid, self.folder, NAME, "japanese", (60,))

    def test_default_scan_saves_each_readback_and_dry_filename(self):
        result = cli(sweep, self.pid, self.folder, NAME)
        plan = json.loads((self.folder / "plan.json").read_text(encoding="utf-8"))
        self.assertEqual(plan["schema"], "sv2-voice-sweep/v1")
        self.assertEqual(plan["registers"], [57, 66, 75])
        self.assertEqual(plan["host"], "2.3.1.0")
        self.assertEqual(plan["singer"], {k: SINGER[k] for k in ("name", "version", "backendType")})
        self.assertEqual(plan["audio"], {t: f"干声 {t}.wav" for t in TRACKS})
        self.assertEqual([t["name"] for t in plan["tracks"]], TRACKS)
        self.assertEqual(self.session.lua.call_args_list[0], call(sweep.SCRIPT, {"names": TRACKS}))
        singers = [call(i, NAME, "japanese") for i in range(1, len(TRACKS) + 1)]
        self.assertEqual(self.session.set_singer.call_args_list, singers)
        self.session.save_as.assert_called_once_with(self.folder / "sweep.svp")
        self.session.assert_has_calls([call.wait_synthesis(300),
                                       call.capture(TRACKS, self.folder / "take", params=(), step_seconds=0.05)])
        self.session.render.assert_called_once_with(self.folder, "take", tracks=TRACKS, mixdown=False,
                                                    bit_depth=32, channels=1, sample_rate=48000)
        for track in plan["tracks"]:
            name = track["name"]
            self.assertEqual(result["groups"][name], len(track["settings"]))
            for i, row in enumerate(track["settings"]):
                self.assertEqual(row["readback"], {"voice": {"observed": f"{name} {i}"}})

    def test_existing_folder_is_refused_before_connecting(self):
        self.folder.mkdir()
        with self.assertRaises(FileExistsError):
            self.scan()
        self.factory.assert_not_called()
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_cli_preserves_log_warning_alongside_the_host_error(self):
        failure = RuntimeError("宿主错误")
        failure.add_note("日志写入未确认")
        self.session.check_host.side_effect = failure
        with redirect_stderr(io.StringIO()) as errors, self.assertRaises(SystemExit) as stop:
            cli(sweep, self.pid, self.folder, NAME)
        self.assertEqual(stop.exception.code, 2)
        self.assertIn("宿主错误\n日志写入未确认", errors.getvalue())

    def test_named_or_modified_projects_are_refused_before_editing(self):
        for name, modified in [("原曲.svp", False), ("", True)]:
            with self.subTest(name=name, modified=modified):
                self.session.check_host.return_value["project"] = {"fileName": name, "modified": modified}
                with self.assertRaisesRegex(RuntimeError, "空白工程"):
                    sweep.run(self.pid, self.folder / str(modified), "歌手", "japanese", (60,))
        self.session.lua.assert_not_called()
        self.session.set_singer.assert_not_called()

    def test_missing_singer_lists_available_names(self):
        with self.assertRaisesRegex(ValueError, "未安装.*歌手.*备选"):
            sweep.run(self.pid, self.folder, "未安装", "japanese", (60,))
        self.session.lua.assert_not_called()

    def test_inherited_group_mode_stops_before_rendering(self):
        for name in TRACKS:
            with self.subTest(track=name):
                self.session.reset_mock()
                self.inherit_on = name
                with self.assertRaisesRegex(RuntimeError, "继承"):
                    _ = sweep.run(self.pid, self.folder / name, NAME, "japanese", (60,))
                self.session.render.assert_not_called()
                self.assertFalse((self.folder / name / "plan.json").exists())

    def test_registers_must_be_increasing_and_unique(self):
        for registers in (["66", "57"], ["57", "57"]):
            argv = ["voice_sweep", str(self.pid), str(self.folder), "歌手", "--registers", *registers]
            errors = io.StringIO()
            with self.subTest(registers=registers), patch.object(sys, "argv", argv), redirect_stderr(errors):
                with self.assertRaises(SystemExit) as stop:
                    sweep.main()
                self.assertEqual(stop.exception.code, 2)
                self.assertIn("--registers", errors.getvalue().splitlines()[-1])
        self.factory.assert_not_called()


class LuaSweepTests(unittest.TestCase):
    def test_real_wrapper_with_fake_project(self):
        plan = sweep.make_plan(SINGER, "japanese", (60,))
        run_lua_test(Path(__file__).with_suffix(".lua"), sweep.SCRIPT.read_text(encoding="utf-8"),
                     json.dumps({"names": TRACKS}), json.dumps(plan, ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
