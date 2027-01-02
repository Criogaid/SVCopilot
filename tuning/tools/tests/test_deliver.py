"""Offline delivery checks with small float WAVs and separate working and export sessions."""

import io
import json
import os
from collections.abc import Iterator
from contextlib import contextmanager, redirect_stderr
from functools import cached_property, partial
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from typing import TYPE_CHECKING
from unittest.mock import Mock, call, patch

from tools.tests.audio_fixtures import AUDIO, RATE, AudioCase
from tools.tests.project_fixtures import note, project, track, write_project

if TYPE_CHECKING or AUDIO:
    import numpy as np
    import soundfile as sf

    from tools.audio import deliver
    from tools.host_session import ToolError, at_instance
    from tools.session import Session


class SurveyTests(AudioCase):
    def test_stereo_peaks_silence_and_residual_after_summing_all_stems(self):
        lead = np.zeros((RATE // 2, 2))
        lead[0] = [1, -1]
        lead[RATE // 8, 0] = 1.25
        lead[RATE // 4, 1] = -1.5
        backing = np.full_like(lead, 0.25)
        mix = lead + backing
        mix[3 * RATE // 8, 1] -= 0.125
        vocal = self.wav("主唱.wav", lead)
        report = deliver.survey({
            "mix": self.wav("总混.wav", mix), "主唱": vocal, "伴奏": self.wav("伴奏.wav", backing),
            "静音": self.wav("静音.wav", np.zeros_like(lead)),
        })
        files = report["files"]
        assert isinstance(files, dict)
        self.assertEqual(files["主唱"], {
            "path": str(vocal), "bytes": vocal.stat().st_size, "seconds": 0.5, "sampleRate": 48000,
            "channels": 2, "format": "FLOAT", "peakDb": 3.52, "peakAt": 0.25, "overFullScale": 2,
        })
        self.assertIsNone(files["静音"]["peakDb"])
        self.assertIsNone(files["静音"]["peakAt"])
        self.assertEqual(files["静音"]["overFullScale"], 0)
        self.assertEqual(report["mixMinusStems"], {"peakDb": -18.06, "at": 0.375})

    def test_length_or_channel_mismatch_is_rejected_for_stems_and_mix(self):
        samples = np.zeros((RATE // 4, 2))
        stereo = self.wav("双声道.wav", samples)
        for kind, bad in (("短一帧", samples[:-1]), ("单声道", samples[:, 0])):
            other = self.wav(f"{kind}.wav", bad)
            for name, hint in (("和声", "和声"), ("mix", "总混")):
                with self.subTest(kind=kind, name=name), self.assertRaisesRegex(ValueError, hint):
                    files = {"主唱": stereo, "和声": stereo, "mix": stereo}
                    files[name] = other
                    _ = deliver.survey(files)

    def test_nonfinite_samples_are_rejected_in_either_file(self):
        samples = np.zeros((RATE // 4, 2))
        clean = self.wav("正常.wav", samples)
        for name, value in (("主唱", np.nan), ("mix", np.inf), ("主唱", -np.inf)):
            with self.subTest(name=name, value=value):
                samples[-1, 1] = value
                files = {"主唱": clean, "mix": clean}
                files[name] = self.wav("异常.wav", samples)
                with self.assertRaisesRegex(ValueError, "非有限"):
                    _ = deliver.survey(files)


class ExplainTests(AudioCase):
    def test_two_second_margin_on_both_sides_is_track_specific_except_for_mix(self):
        edits = [
            {"track": "主唱", "group": "歌", "fields": {
                "notes.lyrics": [[7, 8.01]], "pitchDelta": [[12.99, 14]],
                "tension": [[7, 7.99]], "loudness": [[13.01, 14]],
            }},
            {"track": "和声", "group": None, "fields": {"mixer.gain": [[10, 11]]}},
        ]
        sound = {name: {"changes": [{"start": 10, "end": 11}, {"start": 20, "end": 21}]}
                 for name in ("主唱", "和声", "mix")}
        _ = deliver.explain(edits, sound)
        lead, harmony = "歌: notes.lyrics, pitchDelta", "和声: mixer.gain"
        for name, expected in (("主唱", [lead]), ("和声", [harmony]), ("mix", [lead, harmony])):
            with self.subTest(name=name):
                self.assertEqual(sound[name]["changes"], [
                    {"start": 10, "end": 11, "edits": expected}, {"start": 20, "end": 21, "edits": []},
                ])

    def test_silent_edits_require_actual_overlap_on_the_compared_stem_for_each_span(self):
        edits = [
            {"track": "主唱", "group": "歌", "fields": {
                "tension": [[1, 1.5], [3, 3.5], [8, 9]], "pitchDelta": [[1, 1.25]],
            }},
            {"track": "和声", "group": None, "fields": {"mixer.pan": [[1, 2]]}},
            {"track": "未对照", "group": None, "fields": {"database": [[4, 5]]}},
        ]
        sound = {"主唱": {"changes": [{"start": 1.1, "end": 1.3}]}, "和声": {"changes": []},
                 "mix": {"changes": [{"start": 0, "end": 10}]}}
        self.assertEqual(deliver.explain(edits, sound), [
            {"track": "主唱", "group": "歌", "field": "tension", "spans": [[3, 3.5], [8, 9]]},
            {"track": "和声", "group": None, "field": "mixer.pan", "spans": [[1, 2]]},
        ])

    def test_only_the_common_frames_can_support_no_detected_change(self):
        def score(key, pitch):
            notes = [note(str(i), start=i, pitch=pitch) for i in (0, 2, 4)]
            return deliver.Project(write_project(self.root / key, project(track("Solo", *notes))))

        old, new = score("A.svp", 60), score("B.svp", 62)
        full = np.full((3 * RATE, 2), .1)
        for short in ("A", "B"):
            for frames, unchanged, partial, outside in (
                (RATE, [[0., .5]], [], [[1., 1.5], [2., 2.5]]),
                (3 * RATE // 2 - 1, [[0., .5]], [[1., 1.5]], [[2., 2.5]]),
                (3 * RATE // 2, [[0., .5], [1., 1.5]], [], [[2., 2.5]]),
            ):
                with self.subTest(short=short, frames=frames):
                    a = self.wav("A.wav", full[:frames] if short == "A" else full)
                    b = self.wav("B.wav", full[:frames] if short == "B" else full)
                    result = deliver.versus(old, new, {"Solo": a}, {"Solo": b})
                    sound = result["soundChanges"]["Solo"]
                    self.assertEqual(sound["coverage"]["commonFrames"], frames)
                    self.assertEqual(sound["coverage"]["frames"][short], frames)
                    self.assertEqual(sound["coverage"]["sampleRate"], RATE)
                    # The two ends used to display the same 1.500. Preserve their actual difference.
                    stop = sound["seconds"][short][1]
                    self.assertEqual(round(stop, 3), round(frames / RATE, 3))
                    self.assertAlmostEqual(stop, frames / RATE, places=9)
                    for key, spans in (("editsWithoutSoundChange", unchanged),
                                       ("editsPartiallyCompared", partial), ("editsNotCompared", outside)):
                        self.assertEqual(result[key], [
                            {"track": "Solo", "group": None, "field": "notes.pitch", "spans": spans}
                        ] if spans else [])

    def test_partial_changes_stay_partial_and_other_tracks_cannot_fill_coverage(self):
        edits = [
            {"track": "lead", "group": "word", "fields": {
                "level": [[-.2, 0], [-.1, .15], [.5, .6], [.8, 1.2], [1., 1.]],
                "point": [[0., 0.], [.7, .7]]}},
            {"track": "reply", "group": None, "fields": {"mute": [[.1, .4]]}},
        ]
        sound = {"lead": {"coverage": {"commonFrames": RATE, "sampleRate": RATE},
                          "changes": [{"start": 0., "end": .1}, {"start": .8, "end": .9}]},
                 "mix": {"changes": [{"start": 0., "end": 2.}]}}
        extra = {}
        silent = deliver.explain(edits, sound, incomplete=extra)
        self.assertEqual([row["spans"] for row in silent], [[[.5, .6]], [[.7, .7]]])
        self.assertEqual(extra["editsPartiallyCompared"][0]["spans"], [[-.1, .15], [.8, 1.2]])
        self.assertEqual([row["spans"] for row in extra["editsNotCompared"]], [[[-.2, 0], [1., 1.]], [[.1, .4]]])
        self.assertEqual(extra["editsNotCompared"][1]["track"], "reply")

    def test_non_integral_note_end_uses_the_score_time_before_rounding(self):
        def score(key, pitch):
            data = project(track("Solo", note("n", start=1, pitch=pitch)))
            data["time"]["tempo"][0]["bpm"] = 115
            return deliver.Project(write_project(self.root / key, data))

        old, new = score("old.svp", 60), score("new.svp", 62)
        wave = np.full((2 * RATE, 2), .1)
        b = self.wav("new.wav", wave)
        for frames in (50064, 50086, 50087):
            with self.subTest(frames=frames):
                a = self.wav("old.wav", wave[:frames])
                row = deliver.versus(old, new, {"Solo": a}, {"Solo": b})
                stop = row["soundChanges"]["Solo"]["seconds"]["A"][1]
                self.assertEqual(round(stop, 3), 1.043)
                self.assertAlmostEqual(stop, frames / RATE, places=9)
                self.assertEqual(row["projectChanges"]["edits"][0]["fields"]["notes.pitch"],
                                 [[60 / 115, 120 / 115]])
                complete = frames / RATE >= 120 / 115
                self.assertEqual(bool(row["editsWithoutSoundChange"]), complete)
                self.assertEqual(bool(row["editsPartiallyCompared"]), not complete)

    def test_an_interval_shorter_than_one_sample_does_not_become_a_point_edit(self):
        from tools.tests.project_fixtures import Q

        def score(key, pitch, ticks):
            item = {**note("n", start=1, pitch=pitch), "duration": ticks}
            return deliver.Project(write_project(self.root / key, project(track("Solo", item))))

        a, b = [self.wav(k, np.full((RATE, 2), .1)) for k in ("before.wav", "after.wav")]
        period = 2 * Q // RATE  # 120 BPM
        for ticks in (1, period - 1, period):
            with self.subTest(ticks=ticks):
                old, new = score("old.svp", 60, ticks), score("new.svp", 62, ticks)
                row = deliver.versus(old, new, {"Solo": a}, {"Solo": b})
                self.assertEqual(bool(row["editsNotCompared"]), ticks < period)
                self.assertEqual(bool(row["editsWithoutSoundChange"]), ticks == period)

    def test_final_sample_of_a_changed_note_cannot_be_labelled_unchanged(self):
        from tools.tests.project_fixtures import Q

        def score(key, pitch, count):
            item = {**note("n", start=1, pitch=pitch), "duration": count * (2*Q // RATE)}
            return deliver.Project(write_project(self.root / key, project(track("Solo", item))))

        for count in (1, 24):
            with self.subTest(tail=count):
                old, new = score("old.svp", 60, count), score("new.svp", 61, count)
                samples = np.zeros((RATE // 2 + count, 2))
                a = self.wav("a.wav", samples)
                samples[-1, 1] = .25
                b = self.wav("b.wav", samples)
                row = deliver.versus(old, new, {"Solo": a}, {"Solo": b})
                self.assertFalse(row["editsWithoutSoundChange"])
                self.assertFalse(row["editsPartiallyCompared"])
                self.assertFalse(row["editsNotCompared"])
                self.assertGreater(row["soundChanges"]["Solo"]["changes"][0]["end"], .5)

    def test_point_rounded_past_the_final_sample_is_not_evidence_of_no_change(self):
        last = 1 - 1 / RATE
        outside = 1 - .25 / RATE
        sound = {"Solo": {"coverage": {"sampleRate": RATE, "commonFrames": RATE}, "changes": []}}
        edits = [{"track": "Solo", "group": "v", "fields": {"pitchControls": [[last, last], [outside, outside]]}}]
        extra = {}
        silent = deliver.explain(edits, sound, hits={"Solo": set()}, incomplete=extra)
        self.assertEqual(silent[0]["spans"], [[last, last]])
        self.assertEqual(extra["editsNotCompared"][0]["spans"], [[outside, outside]])

    def test_a_display_gap_and_an_unchanged_edge_of_a_bin_do_not_hide_silent_edits(self):
        from tools.tests.project_fixtures import Q

        def score(key, pitch):
            ms = 2 * Q // 1000
            notes = [{**note(str(a), pitch=pitch), "onset": a*ms, "duration": (b-a)*ms}
                     for a, b in ((151, 155), (200, 250), (299, 302))]
            return deliver.Project(write_project(self.root / key, project(track("Solo", *notes))))

        old, new = score("old.svp", 60), score("new.svp", 61)
        samples = np.zeros((RATE, 2))
        a = self.wav("a.wav", samples)
        samples[[7200, 14400], 0] = .25
        b = self.wav("b.wav", samples)
        row = deliver.versus(old, new, {"Solo": a}, {"Solo": b})
        shown, = row["soundChanges"]["Solo"]["changes"]
        self.assertEqual([shown["start"], shown["end"]], [.15, .31])
        unchanged, = row["editsWithoutSoundChange"]
        self.assertEqual(unchanged["spans"], [[.151, .155], [.2, .25]])

    def test_deletion_belongs_to_the_old_vowel_when_the_reference_also_moves(self):
        from tools.tests.project_fixtures import reference

        def score(key, offset, notes):
            lead = track("Solo")
            lead["groups"] = [reference("verse", offset)]
            data = project(lead)
            data["library"] = [{"uuid": "verse", "name": "verse", "notes": notes}]
            return deliver.Project(write_project(self.root / key, data))

        old = score("old.svp", 8, [note("removed", 1), note("other", 3)])
        new = score("new.svp", 0, [note("other", 3)])
        samples = np.zeros((6 * RATE, 2))
        b = self.wav("b.wav", samples)
        samples[9 * RATE // 2:5 * RATE, 0] = .25
        a = self.wav("a.wav", samples)
        row = deliver.versus(old, new, {"Solo": a}, {"Solo": b})
        self.assertEqual(row["projectChanges"]["edits"][0]["fields"]["notes.removed"], [[4.5, 5.]])
        self.assertNotIn("notes.removed", {r["field"] for r in row["editsWithoutSoundChange"]})
        self.assertIn("notes.removed", row["soundChanges"]["Solo"]["changes"][0]["edits"][0])


def song(pitch: int = 60):
    return project(track("Lead Vocal", note("n", pitch=pitch)), track("伴奏", audio="backing.wav"),
                   track("静音", note("m"), mute=True), track("空轨"))


class DeliveryTests(AudioCase):
    @cached_property
    def work(self) -> Path:
        return Path(self.enterContext(TemporaryDirectory(dir=self.root))).resolve()

    @property
    def target(self) -> Path:
        return self.work / "新版.svp"

    @property
    def folder(self) -> Path:
        return self.work / "renders"

    @property
    def export_pid(self) -> Path:
        return self.work / f"host.export-{os.getpid()}.pid"

    @cached_property
    def host(self) -> Mock:
        return self.enterContext(patch.object(deliver.host, "host", spec=True))

    @cached_property
    def create(self) -> Mock:
        return self.enterContext(patch.object(deliver, "Session", autospec=True))

    @property
    def exporter(self) -> Mock:
        return self.create.return_value

    def setUp(self):
        self.identity = deliver.host.Identity(42, 30042, "agent", 42)
        self.process = SimpleNamespace(pid=42, sv_identity=self.identity)
        self.host.at_instance = at_instance
        self.host.ToolError = ToolError
        self.host.start_host.return_value = self.process, {"productVersion": "2.3.1.0"}
        self.host.call_tool.return_value = {"catalog": "ready"}
        self.host.close_owned.return_value = 0
        self.exporter.render.side_effect = self.render

    @cached_property
    def session(self) -> Mock:
        client = Mock(spec=Session, pid_file=self.work / "host.pid", log=self.work / "delivery.jsonl")
        client.save_as.side_effect = partial(write_project, data=song())
        client.open_project.return_value = {"path": str(self.target), "tracks": 4}
        client.overview.return_value = {"tracks": [
            {"name": "Lead Vocal", "instrumental": False},
            {"name": "伴奏", "instrumental": True, "audioPath": str(self.work / "backing.wav"), "audioExists": True},
            {"name": "静音", "instrumental": False}, {"name": "空轨", "instrumental": False},
        ]}
        return client

    def render(self, folder: Path, _name: str, **_options: object):
        self.assertEqual(folder, self.folder)
        self.assertTrue(folder.is_dir())
        lead = np.zeros((RATE // 2, 2))
        lead[RATE // 10:3 * RATE // 10] = 0.25
        backing = np.full_like(lead, 0.125)
        return {
            "Lead Vocal": self.wav(str(folder / "take_2_Lead_Vocal.wav"), lead),
            "伴奏": self.wav(str(folder / "take_2_伴奏.wav"), backing),
            "mix": self.wav(str(folder / "take_2_MixDown.wav"), lead + backing),
        }

    def run_delivery(self, *, save: bool = False, old: Path | None = None):
        return deliver.deliver(self.session, self.target, self.folder, "take 2", save=save, old=old,
                               old_audio=(self.work, "take 1") if old else None)

    def assert_no_export_host(self):
        self.host.start_host.assert_not_called()
        self.host.close_owned.assert_not_called()
        self.create.assert_not_called()

    def assert_delivery_error(self, error: RuntimeError):
        with self.assertRaises(RuntimeError) as caught:
            _ = self.run_delivery(save=True)
        self.assertIs(caught.exception, error)

    def test_working_session_saves_and_reopens_before_export_host_renders_audible_tracks_and_mix(self):
        events = Mock()
        events.attach_mock(self.session, "working")
        events.attach_mock(self.host, "host")
        events.attach_mock(self.create, "Session")
        report = self.run_delivery(save=True)
        self.assertEqual(events.mock_calls, [
            call.working.save_as(self.target), call.working.open_project(self.target), call.working.overview(),
            call.host.start_host(bind=False), call.host.call_tool("sv_list_singers"),
            call.Session(self.export_pid, self.session.log, expected=self.identity),
            call.Session().open_project(self.target),
            call.Session().render(self.folder, "take 2", tracks=["Lead Vocal", "伴奏"], mixdown=True,
                                  bit_depth=32, channels=2, sample_rate=RATE),
            call.host.close_owned(self.process),
        ])
        self.assertEqual(report["project"], str(self.target))
        self.assertEqual(report["binding"]["origin"], 0)
        self.assertEqual(report["binding"]["project"], deliver.digest(self.target))
        self.assertEqual(report["binding"]["files"].keys(), report["files"].keys())
        self.assertEqual(report["opened"], {"tracks": 4})
        self.assertEqual(report["media"], [str(self.work / "backing.wav")])
        self.assertEqual(report["mediaBinding"], "path-only")
        self.assertEqual(report["silencedTracks"], ["静音", "空轨"])
        self.assertEqual(report["mixMinusStems"], {"peakDb": -120, "at": 0})
        self.assertNotIn("versusOld", report)

    def test_open_failure_stops_export_host_before_render(self):
        error = RuntimeError("open failed")
        self.exporter.open_project.side_effect = error
        self.assert_delivery_error(error)
        self.exporter.render.assert_not_called()
        self.host.close_owned.assert_called_once_with(self.process)

    def test_render_failure_is_preserved_even_if_stopping_the_export_host_fails(self):
        error = RuntimeError("render failed")
        self.exporter.render.side_effect = error
        self.host.close_owned.return_value = None
        with redirect_stderr(io.StringIO()) as errors:
            self.assert_delivery_error(error)
        self.host.close_owned.assert_called_once_with(self.process)
        self.assertIn("42", errors.getvalue())
        self.assertEqual(deliver.host.read_identity(self.export_pid), self.identity)

    @contextmanager
    def assert_other_export_untouched(self) -> Iterator[None]:
        other = self.work / f"host.export-{os.getpid() + 1}.pid"
        _ = other.write_bytes(b"41")
        with patch.object(Path, "open", autospec=True, side_effect=Path.open) as opened:
            yield
        self.host.start_host.assert_called_once_with(bind=False)
        self.assertNotIn(other, [entry.args[0] for entry in opened.call_args_list])
        self.assertEqual(other.read_bytes(), b"41")

    def test_successful_export_ignores_another_process_pid_file(self):
        with self.assert_other_export_untouched():
            _ = self.run_delivery(save=True)
        self.create.assert_called_once_with(self.export_pid, self.session.log, expected=self.identity)
        self.host.close_owned.assert_called_once_with(self.process)
        self.assertFalse(self.export_pid.exists())

    def test_start_failure_after_recording_pid_stops_export_host(self):
        error = RuntimeError("catalog timeout")

        self.host.call_tool.side_effect = error
        with self.assert_other_export_untouched():
            self.assert_delivery_error(error)
        self.create.assert_not_called()
        self.host.close_owned.assert_called_once_with(self.process)
        self.assertFalse(self.export_pid.exists())

    def test_start_failure_without_pid_skips_stop(self):
        error = RuntimeError("launch failed")
        self.host.start_host.side_effect = error
        with self.assert_other_export_untouched():
            self.assert_delivery_error(error)
        self.create.assert_not_called()
        self.host.close_owned.assert_not_called()
        self.assertFalse(self.export_pid.exists())

    def test_existing_export_record_does_not_authorize_cleanup(self):
        self.export_pid.write_bytes(b"41")
        with self.assertRaises(FileExistsError):
            self.run_delivery(save=True)
        self.assert_no_export_host()
        self.assertEqual(self.export_pid.read_bytes(), b"41")

    def test_stop_failure_warns_on_stderr_and_returns_the_report(self):
        self.host.close_owned.return_value = None
        with redirect_stderr(io.StringIO()) as errors:
            report = self.run_delivery(save=True)
        self.assertIn("42", errors.getvalue())
        self.assertEqual(deliver.host.read_identity(self.export_pid), self.identity)
        self.assertEqual(report["mixMinusStems"], {"peakDb": -120, "at": 0})

    def test_existing_export_blocks_save_and_render_for_spaces_and_underscores(self):
        self.folder.mkdir()
        for name in ("take 2_Lead Vocal.wav", "take_2_MixDown.wav"):
            with self.subTest(name=name):
                path = self.folder / name
                _ = path.write_bytes(b"preserve")
                with self.assertRaises(FileExistsError):
                    _ = self.run_delivery(save=True)
                self.assertEqual(self.session.method_calls, [])
                self.assert_no_export_host()
                self.assertFalse(self.target.exists())
                self.assertEqual(path.read_bytes(), b"preserve")
                path.unlink()

    def test_missing_old_exports_stop_before_save_even_if_a_similar_prefix_exists(self):
        old = write_project(self.work / "旧版.svp", song())
        (self.work / "take_10_MixDown.wav").touch()
        with self.assertRaisesRegex(ValueError, "take 1"):
            _ = self.run_delivery(save=True, old=old)
        self.assertEqual(self.session.method_calls, [])
        self.assert_no_export_host()

    def test_ambiguous_filenames_never_choose_a_take_by_directory_order(self):
        old = write_project(self.work / "旧版.svp", song())
        (self.work / "take 1_Lead Vocal.wav").write_bytes(b"preserve")
        for name in ("take_1_Lead_Vocal.wav", "TAKE_1_LEAD_Vocal.WAV"):
            other = self.work / name
            other.write_bytes(b"preserve")
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "无法区分"):
                self.run_delivery(save=True, old=old)
            other.unlink()
        self.assertEqual(self.session.method_calls, [])
        self.assert_no_export_host()
        self.assertEqual(deliver.exported(self.work, "take 10"), {})

    def test_old_track_collisions_stop_before_saving_even_if_only_one_file_exists(self):
        self.wav(str(self.work / "take_1_MixDown.wav"), np.zeros((100, 2)))
        for names in (("Lead Vocal", "LEAD_vocal"), ("mixdown",), ("mix",)):
            data = project(*(track(name, note(str(i))) for i, name in enumerate(names)))
            old = write_project(self.work / "before.svp", data)
            with self.subTest(names=names), self.assertRaisesRegex(ValueError, "区分"):
                self.run_delivery(save=True, old=old)
        self.assertFalse(self.target.exists())
        self.assertEqual(self.session.method_calls, [])
        self.assert_no_export_host()

    def test_new_track_collisions_stop_before_export_even_with_a_mock_exporter(self):
        for names in (("Lead Vocal", "lead_Vocal"), ("MIXDOWN",)):
            write_project(self.target, project(*(track(name, note(name)) for name in names)))
            with self.subTest(names=names), self.assertRaisesRegex(ValueError, "区分"):
                self.run_delivery()
        write_project(self.target, project(track("Solo", note("v")), track("mix", note("m"), mute=True)))
        with self.assertRaisesRegex(ValueError, "mix.*区分"):
            self.run_delivery()
        self.assert_no_export_host()
        self.assertFalse(self.folder.exists())

    def test_disk_labels_do_not_expand_distinct_unicode_characters(self):
        for label, different in (("Baß", "Bass"), ("ﬂute", "flute")):
            path = write_project(self.work / "before.svp", project(track(label, note("n"))))
            self.wav(str(self.work / f"take_1_{different}.wav"), np.zeros((100, 2)))
            with self.subTest(label=label), self.assertRaisesRegex(ValueError, "没有与旧工程对应"):
                deliver.old_exports(deliver.Project(path), (self.work, "take 1"), None, {})

    def test_old_disk_labels_match_case_insensitively_without_renaming_project_tracks(self):
        old = deliver.Project(write_project(self.work / "before.svp", project(
            track("Lead Vocal", note("n")), track("Mix", note("m")), track("lead_vocal", mute=True))))
        files = {key: self.wav(str(self.work / name), np.full((100, 2), .25)) for key, name in (
            ("Lead Vocal", "TAKE_1_lead_VOCAL.WAV"), ("Mix", "take_1_MIX.wav"), ("mix", "take 1_mixdown.wav"))}
        found, source = deliver.old_exports(old, (self.work, "take 1"), None, {})
        self.assertEqual(found, files)
        self.assertEqual(source["files"].keys(), files.keys())
        new = deliver.Project(write_project(self.target, project(track("lead vocal", note("n")))))
        after = self.wav(str(self.work / "after.wav"), np.full((100, 2), .125))
        result = deliver.versus(old, new, found, {"lead vocal": after})
        self.assertEqual(result["notCompared"], ["lead vocal"])
        self.assertFalse(result["soundChanges"])

    def test_unreadable_or_empty_matching_old_file_stops_before_save(self):
        old = write_project(self.work / "before.svp", song())
        self.wav(str(self.work / "take_1_MixDown.wav"), np.zeros((100, 2)))
        stem = self.work / "take_1_LEAD_VOCAL.wav"
        stem.touch()
        with self.assertRaisesRegex(ValueError, stem.name):
            self.run_delivery(save=True, old=old)
        self.wav(str(stem), np.zeros((100, 2)))
        with patch.object(sf, "info", side_effect=OSError("offline")), self.assertRaisesRegex(ValueError, "offline"):
            self.run_delivery(save=True, old=old)
        self.assertEqual(self.session.method_calls, [])
        self.assert_no_export_host()

    def test_unrelated_or_aliased_old_stems_stop_before_save(self):
        old = write_project(self.work / "旧版.svp", song())
        (self.work / "take_1_copy_Lead_Vocal.wav").touch()
        with self.assertRaisesRegex(ValueError, "take 1"):
            self.run_delivery(save=True, old=old)
        source = self.work / "take_1_Lead_Vocal.wav"
        source.touch()
        (self.work / "take 1_MixDown.wav").hardlink_to(source)
        with self.assertRaisesRegex(ValueError, "同一份文件"):
            self.run_delivery(save=True, old=old)
        self.assertEqual(self.session.method_calls, [])
        self.assert_no_export_host()

    def test_missing_backing_is_reported_by_track_name_before_render(self):
        _ = write_project(self.target, song())
        self.session.overview.return_value["tracks"][1]["audioExists"] = False
        with self.assertRaisesRegex(FileNotFoundError, "伴奏"):
            _ = self.run_delivery()
        self.assertEqual(self.session.method_calls, [call.open_project(self.target), call.overview()])
        self.assert_no_export_host()

    def test_no_audible_tracks_prevents_render(self):
        _ = write_project(self.target, project(track("静音", note("n"), mute=True), track("空轨")))
        self.session.overview.return_value = {"tracks": [{"instrumental": False}, {"instrumental": False}]}
        with self.assertRaisesRegex(ValueError, "出声"):
            _ = self.run_delivery()
        self.session.render.assert_not_called()
        self.assert_no_export_host()

    def test_old_stems_and_mix_are_matched_and_changes_link_back_to_the_project(self):
        old = write_project(self.work / "旧版.svp", song())
        _ = write_project(self.target, song(pitch=62))
        silent = np.zeros((RATE // 2, 2))
        _ = self.wav(str(self.work / "take_1_Lead Vocal.wav"), silent)
        _ = self.wav(str(self.work / "take 1_MixDown.wav"), silent + 0.125)
        report = self.run_delivery(old=old)
        self.session.save_as.assert_not_called()
        result = report["versusOld"]
        assert isinstance(result, dict)
        self.assertEqual(result["project"], str(old))
        self.assertEqual(result["projectSha256"], deliver.digest(old))
        self.assertEqual(result["source"], "declared")
        self.assertIn("调用者", result["basis"])
        self.assertEqual(result["origin"], 0)
        self.assertNotIn("report", result)
        self.assertEqual(result["files"], {
            key: {"path": str(self.work / name), "sha256": deliver.digest(self.work / name)}
            for key, name in (("Lead Vocal", "take_1_Lead Vocal.wav"), ("mix", "take 1_MixDown.wav"))})
        self.assertEqual(result["notCompared"], ["伴奏"])
        self.assertEqual(result["projectChanges"]["edits"], [
            {"track": "Lead Vocal", "group": None, "fields": {"notes.pitch": [[0, 0.5]]}},
        ])
        self.assertEqual(result["editsWithoutSoundChange"], [])
        self.assertEqual(set(result["soundChanges"]), {"Lead Vocal", "mix"})
        for name in ("Lead Vocal", "mix"):
            row, = result["soundChanges"][name]["changes"]
            self.assertEqual((row["start"], row["end"]), (0.1, 0.3))
            self.assertEqual(row["edits"], ["Lead Vocal: notes.pitch"])
            self.assertGreater(row["levelDb"]["B"], row["levelDb"]["A"])

    def test_renamed_voice_cannot_inherit_a_comparison_from_its_file_label(self):
        old = write_project(self.work / "旧版.svp", song())
        write_project(self.target, project(track("Lead_Vocal", note("n"))))
        for name in ("take_1_Lead Vocal.wav", "take_1_MixDown.wav"):
            self.wav(str(self.work / name), np.zeros((RATE // 2, 2)))

        def renamed(*args, **kwargs):
            tracks = self.render(*args, **kwargs)
            return {"Lead_Vocal": tracks["Lead Vocal"], "mix": tracks["mix"]}

        self.exporter.render.side_effect = renamed
        row = self.run_delivery(old=old)["versusOld"]
        self.assertEqual(row["notCompared"], ["Lead_Vocal"])
        self.assertEqual(set(row["soundChanges"]), {"mix"})
        self.assertEqual(set(row["files"]), {"mix"})

    def test_old_audio_is_protected_from_the_log_and_a_mid_render_replacement(self):
        old = write_project(self.work / "旧版.svp", song())
        path = self.wav(str(self.work / "take_1_Lead_Vocal.wav"), np.zeros((RATE // 2, 2)))
        for alias in (path, old):
            self.session.log = alias
            with self.assertRaisesRegex(ValueError, "日志"):
                self.run_delivery(save=True, old=old)
        self.assertEqual(self.session.method_calls, [])
        self.assert_no_export_host()
        self.session.log = self.work / "log.jsonl"

        def changed(*args, **kwargs):
            self.wav(str(path), np.zeros((RATE, 2)))
            return self.render(*args, **kwargs)

        self.exporter.render.side_effect = changed
        with self.assertRaisesRegex(ValueError, "改变"):
            self.run_delivery(save=True, old=old)

    def test_old_export_at_a_different_sample_rate_cannot_be_compared(self):
        old = write_project(self.work / "旧版.svp", song())
        _ = write_project(self.target, song())
        sf.write(self.work / "take_1_Lead_Vocal.wav", np.zeros((22050, 2)), 44100, subtype="FLOAT")
        with self.assertRaisesRegex(ValueError, "采样率"):
            _ = self.run_delivery(old=old)
        self.assertEqual(self.session.method_calls, [])
        self.assert_no_export_host()

    def old_report(self, *, capture=False):
        for name in ("projects", "checks", "previous"):
            (self.work / name).mkdir()
        old = self.work / "projects" / "before.svp"
        if capture:
            self.capture_project(old)
        else:
            write_project(old, song())
        files = {k: self.wav(str(self.work / "previous" / f"take_{k}.wav"), np.full((RATE // 2, 2), level))
                 for k, level in (("Lead Vocal", .1), ("伴奏", .2), ("mix", .3))}
        data = {"project": str(old), "silencedTracks": ["静音", "空轨"],
                "binding": {"origin": 0, "project": deliver.digest(old),
                            "files": {k: deliver.digest(p) for k, p in files.items()}},
                **deliver.survey(files)}
        if capture:
            tables = self.capture_files(["Lead Vocal"], self.work / "previous" / "A")
            data["capture"] = {"tracks": ["Lead Vocal"]}
            for kind, table in zip(("groups", "phones"), tables, strict=True):
                data["capture"][kind] = {"path": str(table), "sha256": deliver.digest(table)}
        path = self.work / "checks" / "before.deliver.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return old, path, files

    def test_cli_reuses_specific_old_report_without_a_filename_search(self):
        from tools.tests.audio_fixtures import cli

        old, path, files = self.old_report()
        self.create.side_effect = [self.session, self.exporter]
        row = cli(deliver, self.session.pid_file, self.target, self.folder, "take 2", "--save",
                  "--old", old, "--old-report", path)["versusOld"]
        self.assertEqual(row["source"], "deliver")
        self.assertEqual(row["origin"], 0)
        self.assertEqual(row["report"], {"path": str(path), "sha256": deliver.digest(path)})
        self.assertEqual(row["projectSha256"], deliver.digest(old))
        self.assertEqual(row["notCompared"], [])
        self.assertEqual(row["files"], {k: {"path": str(p), "sha256": deliver.digest(p)} for k, p in files.items()})

    def test_explicit_report_does_not_infer_the_mix_from_a_track_suffix(self):
        old, path, files = self.old_report()
        report = json.loads(path.read_text(encoding="utf-8"))
        data = song()

        def update(name):
            data["tracks"][0]["name"] = name
            write_project(old, data)
            report["binding"]["project"] = deliver.digest(old)
            path.write_text(json.dumps(report), encoding="utf-8")

        for rows in (report["files"], report["binding"]["files"]):
            rows["MixDown"] = rows.pop("Lead Vocal")
        update("MixDown")
        found, _ = deliver.old_exports(deliver.Project(old), None, path, {}, self.work)
        self.assertEqual(found["MixDown"], files["Lead Vocal"])
        self.assertEqual(found["mix"], files["mix"])
        # A single entry for both mix and stem cannot prove two files.
        for rows in (report["files"], report["binding"]["files"]):
            del rows["MixDown"]
        update("mix")
        with self.assertRaisesRegex(ValueError, "区分"):
            deliver.deliver(self.session, self.target, self.folder, "take 2", save=True, old=old, old_report=path)
        self.assertEqual(self.session.method_calls, [])
        self.assert_no_export_host()

    def test_sibling_audio_directory_requires_an_explicit_song_root(self):
        from tools.tests.audio_fixtures import cli

        old, report, files = self.old_report(capture=True)
        adjacent = old.with_suffix(".json")
        adjacent.write_bytes(report.read_bytes())
        for wrong in (None, self.work / "previous", Path(self.work.anchor)):
            with self.subTest(root=wrong), self.assertRaises(ValueError):
                deliver.deliver(self.session, self.target, self.folder, "take 2", save=True, old=old,
                                old_report=adjacent, old_root=wrong)
        self.assertEqual(self.session.method_calls, [])
        self.assert_no_export_host()
        self.create.side_effect = [self.session, self.exporter]
        row = cli(deliver, self.session.pid_file, self.target, self.folder, "take 2", "--save",
                  "--old", old, "--old-report", adjacent, "--old-root", self.work)["versusOld"]
        self.assertEqual(row["source"], "deliver")
        self.assertEqual(row["files"]["Lead Vocal"]["sha256"], deliver.digest(files["Lead Vocal"]))

    def test_log_cannot_alias_old_report_or_either_capture_table(self):
        old, report, _ = self.old_report(capture=True)
        for path in (report, self.work / "previous/A.groups.json", self.work / "previous/A.phones.json"):
            alias = path.with_suffix(".jsonl")
            alias.hardlink_to(path)
            original = path.read_bytes()
            for log in (path, alias):
                with self.subTest(log=log), self.assertRaisesRegex(ValueError, "日志"):
                    self.session.log = log
                    deliver.deliver(self.session, self.target, self.folder, "take 2", save=True, old=old,
                                    old_report=report)
            self.assertEqual(path.read_bytes(), original)
        self.assertEqual(self.session.method_calls, [])
        self.assert_no_export_host()

    def test_old_tables_are_stable_before_first_call_and_through_render(self):
        old, report, _ = self.old_report(capture=True)
        verify = deliver.verify_render
        groups = self.work / "previous/A.groups.json"
        phones = self.work / "previous/A.phones.json"
        original = groups.read_bytes()

        def changed_after_verification(*args):
            result = verify(*args)
            groups.write_bytes(original + b" ")
            return result

        with patch.object(deliver, "verify_render", side_effect=changed_after_verification):
            with self.assertRaisesRegex(ValueError, "A.groups.json"):
                deliver.deliver(self.session, self.target, self.folder, "take 2", save=True, old=old, old_report=report)
        self.assertEqual(self.session.method_calls, [])
        self.assert_no_export_host()
        groups.write_bytes(original)

        def changed_in_render(*args, **kwargs):
            phones.write_bytes(phones.read_bytes() + b" ")
            return self.render(*args, **kwargs)

        self.exporter.render.side_effect = changed_in_render
        with self.assertRaisesRegex(ValueError, "A.phones.json"):
            deliver.deliver(self.session, self.target, self.folder, "take 2", save=True, old=old, old_report=report)

    def test_old_report_cannot_rebind_another_project_or_stale_export(self):
        old, path, files = self.old_report()
        different = write_project(self.work / "copy.svp", song())
        original = path.read_text(encoding="utf-8")
        for field in ("project", "origin", "hash", "binding", "missing", "stale"):
            with self.subTest(field=field):
                doc = json.loads(original)
                if field == "project":
                    doc["project"] = str(different)
                elif field == "origin":
                    doc["binding"]["origin"] = 1
                elif field == "hash":
                    doc["binding"]["project"] = "bad"
                elif field == "binding":
                    del doc["binding"]
                elif field == "missing":
                    del doc["binding"]["files"]["Lead Vocal"]
                    del doc["files"]["Lead Vocal"]
                else:
                    self.wav(str(files["Lead Vocal"]), np.full((RATE // 2, 2), .05))
                path.write_text(json.dumps(doc), encoding="utf-8")
                with self.assertRaises(ValueError):
                    deliver.deliver(self.session, self.target, self.folder, "take 2", save=True, old=old, old_report=path)
                self.assertEqual(self.session.method_calls, [])
                self.assert_no_export_host()

    def test_cli_rejects_unpaired_old_inputs_and_existing_output_before_creating_session(self):
        output = self.work / "报告.json"
        _ = output.write_bytes(b"preserve")
        args = (self.work / "host.pid", self.target, self.folder, "take 2")
        self.reject(deliver, *args, "--old", self.work / "旧版.svp", hint="--old-audio")
        self.reject(deliver, *args, "--old-audio", self.work, "take 1", hint="--old")
        self.reject(deliver, *args, "--old-report", "previous.json", hint="--old")
        self.reject(deliver, *args, "--old-root", self.work, hint="--old-report")
        self.reject(deliver, *args, "--old", "previous.svp", "--old-report", "previous.json",
                    "--old-audio", self.work, "take 1", hint="--old-report")
        self.reject(deliver, *args, "-o", output, hint=output.name)
        self.assert_no_export_host()
        self.assertEqual(output.read_bytes(), b"preserve")

    def capture_project(self, target=None):
        from tools.tests.project_fixtures import Q, reference

        lead = track("Lead Vocal")
        lead["groups"] = [reference("empty"), {**reference("verse"), "blickOffset": Q // 4, "pitchOffset": 3}]
        muted = track("静音", mute=True)
        muted["groups"] = [reference("unused")]
        data = project(lead, track("伴奏", audio="backing.wav"), muted, track("空轨"))
        data["library"] = [{"uuid": "verse", "name": "第一句", "notes": [{**note("n", pitch=60), "duration": Q // 2}]},
                           {"uuid": "empty", "name": "空组", "notes": []},
                           {"uuid": "unused", "name": "不采", "notes": [note("m")]}]
        self.prefix = self.work / "take.2"
        target = target or self.target
        self.groups = {"path": str(target), "groups": [
            {"track": "Lead Vocal", "id": "verse", "name": "第一句", "offset": Q // 4, "pitchOffset": 3,
             "notes": [{"onset": Q // 4, "duration": Q // 2, "pitch": 63, "lyrics": "あ", "phonemes": "a"}]}]}
        self.phones = {"第一句": [{"onset": 0, "duration": Q // 2,
                               "phonemes": [{"symbol": "a", "start": .125, "end": .375}]}]}
        self.exporter.capture.side_effect = self.capture_files
        return write_project(target, data)

    def capture_files(self, tracks, prefix):
        self.assertEqual(tracks, ["Lead Vocal"])
        self.assertNotEqual(prefix, self.prefix)
        paths = [prefix.with_name(f"{prefix.name}.{kind}.json") for kind in ("groups", "phones")]
        for path, doc in zip(paths, (self.groups, self.phones), strict=True):
            path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        return tuple(paths)

    def capture_delivery(self, save=False):
        return deliver.deliver(self.session, self.target, self.folder, "take 2", save=save,
                               old=None, old_audio=None, capture=self.prefix)

    def test_capture_runs_in_export_session_between_open_and_render_and_keeps_dots(self):
        self.capture_project()
        report = self.capture_delivery()
        self.session.capture.assert_not_called()
        self.assertEqual([c[0] for c in self.exporter.method_calls], ["open_project", "capture", "render"])
        self.exporter.open_project.assert_called_once_with(self.target)
        self.assertEqual(self.exporter.render.call_args.kwargs["tracks"], ["Lead Vocal", "伴奏"])
        self.assertEqual(report["capture"]["tracks"], ["Lead Vocal"])
        for kind in ("groups", "phones"):
            path = self.work / f"take.2.{kind}.json"
            self.assertEqual(report["capture"][kind], {"path": str(path), "sha256": deliver.digest(path)})
        self.assertEqual(set(report["files"]), {"Lead Vocal", "伴奏", "mix"})
        self.assertEqual(report["binding"]["files"].keys(), report["files"].keys())
        self.host.close_owned.assert_called_once_with(self.process)

    def test_capture_is_opt_in(self):
        self.capture_project()
        self.assertNotIn("capture", self.run_delivery())
        self.exporter.capture.assert_not_called()

    def test_capture_cli_uses_the_requested_prefix(self):
        from tools.tests.audio_fixtures import cli

        self.capture_project()
        self.create.side_effect = [self.session, self.exporter]
        report = cli(deliver, self.session.pid_file, self.target, self.folder, "take 2", "--capture", self.prefix)
        self.assertEqual(report["capture"]["phones"]["path"], str(self.work / "take.2.phones.json"))

    def test_capture_rejects_main_notes_even_with_a_sung_group_and_rejects_instrument_only(self):
        from tools.tests.project_fixtures import reference

        self.capture_project()
        lead = track("Lead Vocal", note("main"))
        lead["groups"] = [reference("verse")]
        both = project(lead)
        both["library"] = [{"uuid": "verse", "name": "第一句", "notes": [note("n")]}]
        for data in (song(), both, project(track("伴奏", audio="backing.wav"), track("空轨"))):
            with self.subTest(data=data):
                write_project(self.target, data)
                with self.assertRaises(ValueError):
                    self.capture_delivery()
                self.assert_no_export_host()

    def test_capture_existing_table_or_log_collision_blocks_save(self):
        self.capture_project()
        for kind in ("groups", "phones"):
            path = self.work / f"take.2.{kind}.json"
            with self.subTest(kind=kind):
                path.write_bytes(b"keep")
                with self.assertRaises(FileExistsError):
                    self.capture_delivery(save=True)
                self.assertEqual(path.read_bytes(), b"keep")
                path.unlink()
        self.session.log = self.work / "take.2.phones.json"
        with self.assertRaises((ValueError, FileExistsError)):
            self.capture_delivery(save=True)
        self.session.save_as.assert_not_called()
        self.assert_no_export_host()

    def test_capture_cli_rejects_report_and_log_aliases_before_session(self):
        from tools.tests.audio_fixtures import cli

        self.capture_project()
        args = (self.session.pid_file, self.target, self.folder, "take 2", "--save", "--capture", self.prefix)
        for option, kind in (("-o", "groups"), ("--log", "phones")):
            path = self.work / f"take.2.{kind}.json"
            with self.subTest(option=option):
                with redirect_stderr(io.StringIO()) as errors, self.assertRaises(SystemExit) as exc:
                    cli(deliver, *args, option, path)
                self.assertNotEqual(exc.exception.code, 0)
                self.assertIn(path.name, errors.getvalue())
                self.assertFalse(path.exists())
                self.assert_no_export_host()

    def test_cli_preserves_log_warning_alongside_the_host_error(self):
        from tools.tests.audio_fixtures import cli

        failure = ToolError("宿主错误")
        failure.add_note("日志写入未确认")
        self.create.side_effect = failure
        with redirect_stderr(io.StringIO()) as errors, self.assertRaises(SystemExit) as stop:
            cli(deliver, self.session.pid_file, self.target, self.folder, "take 2")
        self.assertEqual(stop.exception.code, 1)
        self.assertIn("宿主错误\n日志写入未确认", errors.getvalue())

    def test_capture_failure_aborts_render_and_closes_only_the_export_session(self):
        self.capture_project()
        error = RuntimeError("capture failed")
        self.exporter.capture.side_effect = error
        with self.assertRaises(RuntimeError) as caught:
            self.capture_delivery()
        self.assertIs(caught.exception, error)
        self.exporter.render.assert_not_called()
        self.host.close_owned.assert_called_once_with(self.process)

    def test_capture_rejects_wrong_project_reference_or_incomplete_pair(self):
        changed = {"pitch": 64, "onset": 0, "duration": 1, "lyrics": "い"}
        cases = ("path", "track", "id", "offset", "notes", "group key", "phone count", *changed)
        self.exporter.render.side_effect = AssertionError("invalid capture reached render")
        for field in cases:
            with self.subTest(field=field):
                self.capture_project()
                self.exporter.render.reset_mock()
                self.prefix = self.work / field
                if field == "path":
                    self.groups["path"] = str(self.work / "另一个工程.svp")
                elif field == "group key":
                    self.phones["另一句"] = self.phones.pop("第一句")
                elif field == "phone count":
                    self.phones["第一句"] *= 2
                elif field == "notes":
                    self.groups["groups"][0]["notes"] *= 2
                    self.phones["第一句"] *= 2  # The tables agree with each other but not with the SVP.
                elif field in changed:
                    self.groups["groups"][0]["notes"][0][field] = changed[field]
                else:
                    self.groups["groups"][0][field] = {"track": "静音", "id": "unused", "offset": 0}[field]
                with self.assertRaises((ValueError, RuntimeError)):
                    self.capture_delivery()
                self.exporter.render.assert_not_called()
        self.assertEqual(self.host.close_owned.call_count, len(cases))

    def test_capture_never_runs_when_backing_is_missing(self):
        self.capture_project()
        self.session.overview.return_value["tracks"][1]["audioExists"] = False
        with self.assertRaisesRegex(FileNotFoundError, "伴奏"):
            self.capture_delivery()
        self.exporter.capture.assert_not_called()
        self.assert_no_export_host()

    def test_capture_rejects_a_different_phone_table_even_with_matching_counts(self):
        self.capture_project()
        self.phones["第一句"][0]["phonemes"][0]["symbol"] = "i"
        with self.assertRaisesRegex(ValueError, "发音不匹配"):
            self.capture_delivery()
        self.exporter.render.assert_not_called()

    def test_capture_is_not_published_after_a_failed_render(self):
        self.capture_project()
        self.exporter.render.side_effect = RuntimeError("render failed")
        with self.assertRaisesRegex(RuntimeError, "render failed"):
            self.capture_delivery()
        self.exporter.capture.assert_called_once()
        self.host.close_owned.assert_called_once_with(self.process)
        self.assertFalse(list(self.work.glob("take.2.*.json")))
