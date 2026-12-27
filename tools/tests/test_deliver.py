"""Offline delivery checks with small float WAVs and separate working and export sessions."""

import io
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

    def test_old_export_at_a_different_sample_rate_cannot_be_compared(self):
        old = write_project(self.work / "旧版.svp", song())
        _ = write_project(self.target, song())
        sf.write(self.work / "take_1_Lead_Vocal.wav", np.zeros((22050, 2)), 44100, subtype="FLOAT")
        with self.assertRaisesRegex(ValueError, "采样率"):
            _ = self.run_delivery(old=old)

    def test_cli_rejects_unpaired_old_inputs_and_existing_output_before_creating_session(self):
        output = self.work / "报告.json"
        _ = output.write_bytes(b"preserve")
        args = (self.work / "host.pid", self.target, self.folder, "take 2")
        self.reject(deliver, *args, "--old", self.work / "旧版.svp", hint="--old-audio")
        self.reject(deliver, *args, "--old-audio", self.work, "take 1", hint="--old")
        self.reject(deliver, *args, "-o", output, hint=output.name)
        self.assert_no_export_host()
        self.assertEqual(output.read_bytes(), b"preserve")

    def capture_project(self):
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
        self.groups = {"path": str(self.target), "groups": [
            {"track": "Lead Vocal", "id": "verse", "name": "第一句", "offset": Q // 4, "pitchOffset": 3,
             "notes": [{"onset": Q // 4, "duration": Q // 2, "pitch": 63, "lyrics": "あ", "phonemes": "a"}]}]}
        self.phones = {"第一句": [{"onset": 0, "duration": Q // 2,
                               "phonemes": [{"symbol": "a", "start": .125, "end": .375}]}]}
        self.exporter.capture.side_effect = self.capture_files
        return write_project(self.target, data)

    def capture_files(self, tracks, prefix):
        import json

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

    def test_capture_is_not_published_after_a_failed_render(self):
        self.capture_project()
        self.exporter.render.side_effect = RuntimeError("render failed")
        with self.assertRaisesRegex(RuntimeError, "render failed"):
            self.capture_delivery()
        self.exporter.capture.assert_called_once()
        self.host.close_owned.assert_called_once_with(self.process)
        self.assertFalse(list(self.work.glob("take.2.*.json")))
