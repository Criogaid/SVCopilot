"""Local identities travel together. Fixtures contain no host project or recorded performance."""

import shutil
import struct
from pathlib import Path
from unittest.mock import patch

from tools import production
from tools.performance import review
from tools.production_files import RoundFiles, digest
from tools.render_evidence import material_status, verify_render, wav
from tools.tests import project_fixtures as synth
from tools.tests.test_production import EXAMPLE, ProductionFixture
from tools.tests.test_vocal_design import capture, table
from tools.tests.test_vocal_revisions import placement


def tone_marker(path, frames):
    # A non-silent format marker, deliberately one frame shorter in some tests.
    data = struct.pack("<ff", .5, -.5) + bytes((frames - 1) * 8)
    path.write_bytes(struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", 36+len(data), b"WAVE", b"fmt ",
                                 16, 3, 2, 48000, 384000, 8, 32, b"data", len(data)) + data)


class RenderFixture(ProductionFixture):
    def project(self, version):
        super().project(version)
        studio = getattr(self, "studio", {})
        names = [r["track"] for r in studio.get("parts", [])] or ["Solo"]
        backing = [synth.track(r["track"], audio="input.wav") for r in studio.get("backing", [])]
        vocals = [synth.track(name, synth.note(version+name)) for name in names]
        synth.write_project(self.root / self.doc["projects"][version], synth.project(*vocals, *backing))

    def batch(self, version="c1", frames=8*48000, part="Solo"):
        project = self.root / self.doc["projects"][version]
        files, hashes = {}, {}
        for name in (part, "mix"):
            path = self.root / f"{version}-{name}.wav"
            tone_marker(path, frames)
            files[name] = dict(path=str(path), bytes=path.stat().st_size, seconds=round(frames/48000, 3),
                               sampleRate=48000, channels=2, format="FLOAT", peakDb=-6, peakAt=0,
                               overFullScale=0)
            hashes[name] = digest(path)
        return dict(project=str(project), binding=dict(project=digest(project), origin=0, files=hashes),
                    files=files, silencedTracks=[], mixMinusStems={})


class RenderEvidence(RenderFixture):
    def request(self, doc=None):
        return production.production(self.put("production.json", self.doc if doc is None else doc))

    def reopened(self):
        self.comp()
        self.perform(self.doc["main"], self.main, "c1")
        self.main["reopened"]["mix"][0]["measured"] = dict(report="delivery.json", summary="重开核对")
        self.put(self.doc["main"], self.main)

    def test_reopened_batch_is_checked_on_the_selected_chain_and_unrounded_clock(self):
        self.reopened()
        for report, reason in ((self.batch("s1"), "工程"), (self.batch(frames=8*48000-1), "实际导出帧数")):
            self.put("delivery.json", report)
            with self.assertRaisesRegex(ValueError, reason):
                self.request()
        self.put("delivery.json", self.batch())
        state = self.request()
        self.assertIn("review_key", state)
        self.assertEqual(state["materials"]["verified"], ["delivery.json"])
        self.assertEqual(sorted(state["materials"]["declared"]), ["c1.txt", "s1.txt"])
        self.assertEqual(state["unheard"], ["P01", "P02"])

    def test_technical_cannot_substitute_another_selected_take(self):
        self.edited()
        self.put("review.json", self.batch("s1"))
        with self.assertRaisesRegex(ValueError, "工程"):
            self.request()

    def test_locked_round_retains_its_decision_but_not_live_evidence_after_wav_change(self):
        self.edited()
        self.put("review.json", self.batch())
        self.doc["lock"] = dict(version="c1", key=self.request()["lock_key"], user_confirmation="测试确认")
        before = self.request()
        (self.root / "c1-mix.wav").write_bytes(b"shortened")
        after = self.request()
        self.assertEqual(after["stage"], "VOCAL_LOCK")
        self.assertEqual(after["approved_key"], before["approved_key"])
        self.assertTrue(after["materials"]["issues"])
        self.assertNotIn("交接条件齐", after["next"])
        with self.assertRaisesRegex(ValueError, "VOCAL_LOCK"):
            production.check_edit(after)

    def test_same_report_checked_once_per_project_but_at_every_claimed_window(self):
        self.reopened()
        self.put("delivery.json", self.batch())
        clips = self.main["reopened"]["mix"]
        clips.append(dict(clips[0], window=[2, 8.001]))
        self.put(self.doc["main"], self.main)
        with self.assertRaisesRegex(ValueError, "实际导出帧数"):
            self.request()

    def test_rejected_candidate_keeps_its_own_measurement(self):
        self.baseline()
        self.perform("soft.json", self.take("soft"), "s1")
        plan = production.read(self.root / "soft.json")
        action = plan["phrases"]["P02"]["gestures"][0]
        action["choice"] = "A"
        action["evidence"]["measured"]["report"] = "wrong.json"
        plan["version"] = "r00"
        plan.pop("reopened")
        review(plan)
        self.put("soft.json", plan)
        self.put("wrong.json", self.batch("r00"))
        with self.assertRaisesRegex(ValueError, "工程"):
            self.request()

    def test_archive_rebases_every_source_without_borrowing_an_original(self):
        self.reopened()
        report = self.batch()
        copy = self.root / "05_VocalLock" / "c1"
        copy.mkdir(parents=True)
        for f in self.root.glob("c1*"):
            shutil.copyfile(f, copy / f.name)
        project = copy / "c1.svp"
        with self.assertRaisesRegex(ValueError, "越出"):
            verify_render(copy, report, project, RoundFiles())
        paths = verify_render(copy, report, project, RoundFiles(), archived=True).paths
        self.assertTrue(all(p.parent == copy for p in paths.values()))
        paths["Solo"].unlink()
        with self.assertRaisesRegex(ValueError, "不存在"):
            verify_render(copy, report, project, RoundFiles(), archived=True)

    def test_project_must_be_readable_when_registering_a_verified_render(self):
        self.reopened()
        project = self.root / "c1.svp"
        project.write_bytes(b"not a project")
        self.put("delivery.json", self.batch())
        with self.assertRaisesRegex(ValueError, "材料不符"):
            self.request()

    def test_shared_backing_cannot_stand_in_for_a_cross_take_vocal(self):
        self.reopened()
        data = self.batch(part="Bed")
        project = self.root / "c1.svp"
        synth.write_project(project, synth.project(synth.track("Bed", audio="input.wav")))
        data["binding"]["project"] = digest(project)
        self.put("delivery.json", data)
        with self.assertRaisesRegex(ValueError, "人声"):
            self.request()

    def test_studio_scope_and_clip_coverage_follow_effective_voices(self):
        self.reopened()
        self.put("delivery.json", self.batch())
        self.doc.update(studio="studio.json")
        self.put("studio.json", production.read(EXAMPLE / "studio.json"))
        with self.assertRaisesRegex(ValueError, "人声"):
            self.request()

    def test_indented_report_cannot_downgrade_a_real_batch_to_a_free_note(self):
        self.reopened()
        path = self.put("delivery.json", self.batch("s1"))
        path.write_bytes(b" "*8000 + path.read_bytes())
        with self.assertRaisesRegex(ValueError, "工程"):
            self.request()

    def test_real_project_roster_precedes_matching_claims_in_both_reports(self):
        self.reopened()
        project = self.root / "c1.svp"
        data = self.batch(part="wrong")
        with patch("tools.render_evidence.Project", return_value=placement(("Solo", "A", [0]))):
            with self.assertRaisesRegex(ValueError, "轨道"):
                verify_render(self.root, data, project, RoundFiles())

    def test_one_mix_entry_cannot_cover_both_a_track_and_the_total(self):
        self.doc["projects"] = {"c1": "c1.svp"}
        project = synth.write_project(self.root / "c1.svp", synth.project(
            synth.track("Solo", synth.note("one")), synth.track("mix", synth.note("two"))))
        report = self.batch(frames=48000)
        with self.assertRaisesRegex(ValueError, "mix.*区分"):
            verify_render(self.root, report, project, RoundFiles())

    def pair(self, old_frames=8*48000, new_frames=8*48000):
        self.reopened()
        new, old = self.batch(frames=new_frames), self.batch("r00", frames=old_frames)
        previous = self.put("old.json", old)
        compared = {k: dict(coverage=dict(sampleRate=48000, frames={"A": old_frames, "B": new_frames},
                                         commonFrames=min(old_frames, new_frames))) for k in old["files"]}
        new["versusOld"] = dict(project=old["project"], source="deliver", origin=0,
                                 projectSha256=old["binding"]["project"],
                                 report=dict(path=str(previous), sha256=digest(previous)),
                                 files={k: dict(path=row["path"], sha256=old["binding"]["files"][k])
                                        for k, row in old["files"].items()},
                                 soundChanges=compared, notCompared=[])
        return new

    def check_pair(self, report, *windows):
        self.put("pair.json", report)
        checks = [("pair.json", "c1", w, "r00", ["Solo"]) for w in windows]
        projects = production.projects(self.root, self.doc["projects"])
        return material_status(self.root, checks, projects, RoundFiles())

    def test_both_sides_must_cover_each_window_and_reuse_one_file_read(self):
        data = self.pair(48000, 96000)
        with patch("tools.render_evidence.wav", wraps=wav) as measured:
            status = self.check_pair(data, [.1, .25], [.3, .75])
            self.assertEqual(status["verified"], ["pair.json"])
            self.assertEqual(measured.call_count, 4)
        status = self.check_pair(data, [.1, .25], [.3, 1.00001])
        self.assertEqual(status["verified"], [])
        self.assertIn("实际导出帧数", status["issues"][0])

    def test_comparison_cannot_skip_a_voice_or_invent_common_coverage(self):
        data = self.pair()
        old = data["versusOld"]
        old["soundChanges"]["Solo"]["coverage"]["commonFrames"] -= 1
        self.assertTrue(self.check_pair(data, [.1, .2])["issues"])
        del old["soundChanges"]["Solo"]
        old["notCompared"] = ["Solo"]
        self.assertTrue(self.check_pair(data, [.1, .2])["issues"])
        del old["soundChanges"]
        self.assertTrue(self.check_pair(data, [.1, .2])["issues"])

    def test_distinct_identical_waves_are_allowed_but_one_file_is_not_a_repeat(self):
        data = self.pair()
        self.assertFalse(self.check_pair(data, [.1, .2])["issues"])
        data["files"]["Solo"]["path"] = data["versusOld"]["files"]["Solo"]["path"]
        self.assertTrue(self.check_pair(data, [.1, .2])["issues"])

    def test_historical_parent_issues_are_visible_downstream(self):
        self.edited()
        self.put("review.json", self.batch())
        self.doc["lock"] = dict(version="c1", key=self.request()["lock_key"], user_confirmation="模拟确认")
        key = self.request()["approved_key"]
        plan = production.read(EXAMPLE / "performance.json")
        plan["initial_version"] = "c1"
        self.put("next.json", plan)
        doc = dict(title="新轮", brief=self.doc["brief"], projects={"c1": "c1.svp"}, main="next.json",
                   rework=dict(scope=["P01", "P02"], reason="重看", key=key, **{"from": "production.json"}))
        index = self.put("r02.json", doc)
        self.assertEqual(production.production(index)["current_version"], "c1")
        (self.root / "c1-Solo.wav").write_bytes(b"bad")
        with self.assertRaisesRegex(ValueError, "来源材料失配"):
            production.production(index)
        history = production.production(index, records=RoundFiles(history=True))
        self.assertIn("production.json", history["materials"]["issues"][0])
        self.assertNotIn("approved_key", history)

    def test_optional_capture_must_belong_to_the_same_project_and_table(self):
        self.reopened()
        report = self.batch()
        project = Path(report["project"])
        doc = capture([(0, 2000, 60, "な")])
        doc["path"] = str(project)
        timing = table(doc["groups"][0])
        report["capture"] = {"tracks": ["Solo"]}
        for name, data in [("groups", doc), ("phones", timing)]:
            path = self.put(name+".json", data)
            report["capture"][name] = {"path": str(path), "sha256": digest(path)}
        fake = placement(("Solo", "A", [0]))
        with patch("tools.render_evidence.Project", return_value=fake), \
                patch("tools.render_evidence.check_capture_score", return_value=None):
            verify_render(self.root, report, project, RoundFiles())
            # A single early consonant is legal, but a claimed full-track export
            # needs some acoustic support during the actual file.
            for start, end in ((-10.5, -10), (0, 0)):
                timing["verse"][0]["phonemes"] = [dict(symbol="a", start=start, end=end)]
                report["capture"]["phones"]["sha256"] = digest(self.put("phones.json", timing))
                with self.assertRaisesRegex(ValueError, "音素"):
                    verify_render(self.root, report, project, RoundFiles())
            timing = table(doc["groups"][0])
            timing["verse"][0]["phonemes"][0]["start"] += .04
            self.put("phones.json", timing)
            with self.assertRaisesRegex(ValueError, "phones"):
                verify_render(self.root, report, project, RoundFiles())
            timing["verse"][0]["scoreStart"] += .04
            report["capture"]["phones"]["sha256"] = digest(self.put("phones.json", timing))
            with self.assertRaisesRegex(ValueError, "秒"):
                verify_render(self.root, report, project, RoundFiles())
