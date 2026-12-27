"""A measurement, hearing one reply and approving an edit are different records."""

import shutil
from copy import deepcopy
from unittest.mock import patch

from tools import performance, production
from tools.production_files import RoundFiles
from tools.render_evidence import wav
from tools.tests.test_production import ProductionFixture
from tools.tests.test_render_evidence import RenderFixture, tone_marker


class DualEvidence(ProductionFixture):
    def setUp(self):
        super().setUp()
        self.comp()
        self.perform(self.doc["main"], self.main, "c1")
        self.action = self.main["phrases"]["P02"]["gestures"][0]

    def attach_hearing(self):
        evidence = self.action["evidence"]
        original = deepcopy(evidence["measured"])
        evidence["heard"] = "用户逐项 A/B，B 保留了末字。"
        final = self.main.pop("reopened")
        mix = performance.review(self.main)["mix_key"]
        self.assertNotEqual(final["mix"][0]["key"], mix)
        final["mix"][0].update(key=mix)
        self.main["reopened"] = final
        self.assertEqual(evidence["measured"], original)

    def test_same_trial_and_mix_can_keep_both_records(self):
        self.assertTrue(performance.review(self.main)["measured_trials"])
        self.attach_hearing()
        self.main["reopened"]["mix"][0].update(heard="用户另听了整个接句。")
        state = performance.review(self.main)
        self.assertTrue(state["measurement_coverage"]["complete"])
        self.assertEqual(state["unheard"], [])
        self.assertTrue(state["complete"])
        self.assertFalse(state["measured_trials"])
        self.put(self.doc["main"], self.main)
        self.assertEqual(self.check()["stage"], "COMPED")
        self.action["evidence"]["measured"]["summary"] = " "
        with self.assertRaises(ValueError):
            performance.review(self.main)

    def test_same_trial_does_not_lend_coverage_to_reopened_mix(self):
        self.attach_hearing()
        trial = self.action["evidence"]
        view = performance.review(self.main)
        self.assertFalse(view["complete"])
        self.assertEqual(view["unheard"], ["P01", "P02"])
        for fault in (dict(heard=" ", measured=trial["measured"]), dict(), dict(feedback="好")):
            self.action["evidence"] = dict(trial=trial["trial"], **fault)
            with self.assertRaises(ValueError):
                performance.review(self.main)


class Supplement(RenderFixture):
    def setUp(self):
        super().setUp()
        self.before = self.locked()
        self.index = self.root / "production.json"
        self.note = "production.observations.json"

    def test_feedback_on_a_rejected_take_cannot_become_a_current_listening_or_approval(self):
        row = self.cli(self.index, "--production", "--note-for", "s1")
        row["feedback"].append(dict(quote="末字像要哭出来", window=[4.25, 4.8]))
        self.put(self.note, [row])
        after = self.check()
        self.assertEqual(after["approved_key"], self.before["approved_key"])
        self.assertEqual(after["unheard"], self.before["unheard"])
        self.assertEqual(after["observations"]["feedback"][0]["version"], "s1")
        self.assertEqual(after["observations"]["heard"], [])
        row["version"] = "c1"
        self.put(self.note, [row])
        bad = self.check()["observations"]
        self.assertTrue(bad["issues"])
        self.assertEqual(bad["feedback"], [])

    def test_reference_claim_is_not_a_bound_batch_and_cannot_cover_a_full_phrase(self):
        path = self.root / "clip.wav"
        tone_marker(path, 24000)
        row = self.cli(self.index, "--production", "--note-for", "c1", "--wav", "clip.wav", "4.25", "mix")
        self.assertEqual(row["heard"], [])
        heard = dict(listener="model", track="mix", window=[4.32, 4.61], question="咬字顶住了吗", finding="合成记录示例")
        row["heard"].append(heard)
        row["feedback"].append(dict(quote="就这半句"))
        self.put(self.note, [row])
        after = self.check()
        self.assertEqual(after["approved_key"], self.before["approved_key"])
        notes = after["observations"]
        self.assertEqual(notes["heard"][0]["basis"], "declared")
        self.assertEqual(notes["feedback"][0]["quote"], "就这半句")
        self.assertEqual(after["unheard"], ["P01", "P02"])
        tone_marker(path, 25000)
        self.assertTrue(self.check()["observations"]["issues"])
        self.assertFalse(self.check()["observations"]["heard"])

    def test_verified_render_validates_individual_spans_tracks_and_actor(self):
        batch = self.batch()
        self.put("delivered.json", batch)
        row = self.cli(self.index, "--production", "--note-for", "c1", "--render", "delivered.json")
        heard = dict(listener="user", track="Solo", window=[4.2, 4.5], question="接话是否过早", finding="虚构用例")
        row["heard"] = [heard, dict(heard, listener="maybe"), dict(heard, track="Copy"),
                        dict(heard, window=[7.25, 8.01])]
        self.put(self.note, [row])
        notes = self.check()["observations"]
        self.assertEqual(len(notes["heard"]), 1)
        self.assertEqual(notes["heard"][0]["basis"], "render")
        self.assertEqual(len(notes["issues"]), 3)
        self.assertFalse(notes["feedback"])
        tone_marker(self.root/"c1-Solo.wav", 1000)
        view = self.check()
        self.assertTrue(view["observations"]["issues"])
        self.assertFalse(view["observations"]["heard"])
        self.assertEqual(view["approved_key"], self.before["approved_key"])

    def test_observation_identity_is_excluded_from_signed_reports(self):
        doc = deepcopy(self.doc)
        doc.pop("lock")
        source = self.put(self.note, [dict(version="c1", feedback=[{"quote": "很好"}])])
        alias = self.root / "as-review.json"
        alias.hardlink_to(source)
        copy = self.root / "foreign" / source.name
        copy.parent.mkdir()
        shutil.copyfile(source, copy)
        for path in (source, alias, copy.relative_to(self.root)):
            doc["technical"]["report"] = str(path)
            with self.assertRaisesRegex(ValueError, "旁注"):
                production.production(self.put("production.json", doc))
        doc.pop("technical")
        self.main["reopened"]["mix"][0]["measured"] = dict(report=alias.name, summary="误填")
        self.put(self.doc["main"], self.main)
        with self.assertRaisesRegex(ValueError, "旁注"):
            production.production(self.put("production.json", doc))

    def test_end_sample_and_absolute_input_paths_survive_archive(self):
        wav_path = self.root / "part.wav"
        tone_marker(wav_path, 14400)
        row = self.cli(self.index, "--production", "--note-for", "c1", "--wav", str(wav_path), "4.1", "mix")
        self.assertEqual(row["source"]["audio"], "part.wav")
        ok = dict(listener="user", track="mix", window=[4.2, 4.4], question="例", finding="例")
        row["heard"] = [ok, dict(ok, window=[4.2, 4.4+1/48000])]
        self.put(self.note, [row])
        notes = self.check()["observations"]
        self.assertEqual(len(notes["heard"]), 1)
        self.assertEqual(len(notes["issues"]), 1)

    def test_invalid_audio_report_does_not_break_the_project_view(self):
        source = self.put("extra.json", self.batch())
        row = self.cli(self.index, "--production", "--note-for", "c1", "--render", str(source))
        self.assertEqual(row["source"]["render"], "extra.json")
        row["feedback"] = [{"quote": "例"}]
        self.put(self.note, [row])
        source.write_bytes(source.read_bytes().replace(b'"peakDb": -6', b'"peakDb": 1e500'))
        records = RoundFiles()
        view = production.production(self.index, records=records)
        self.assertTrue(view["observations"]["issues"])
        self.assertEqual(view["approved_key"], self.before["approved_key"])
        self.assertTrue(records.fingerprint())

    def test_mistyped_feedback_does_not_hide_a_valid_listen_or_poison_design(self):
        self.put("delivered.json", self.batch())
        row = self.cli(self.index, "--production", "--note-for", "c1", "--render", "delivered.json")
        row.update(feedback=dict(quote="一条"), heard=[
            dict(listener="model", track="mix", window=[4.1, 4.45], question="虚构", finding="虚构")])
        bad = dict(row, heard=[], feedback=[dict(quote="坏窗", window=[0, "bad-end"])])
        path = self.put(self.note, [row, bad])
        path.write_bytes(path.read_bytes().replace(b'"bad-end"', b"1e500"))
        records = RoundFiles()
        result = production.production(self.index, records=records)
        notes = result["observations"]
        self.assertEqual(len(notes["issues"]), 2)
        self.assertEqual(len(notes["heard"]), 1)
        self.assertEqual(result["approved_key"], self.before["approved_key"])
        self.assertTrue(records.fingerprint())

    def test_archive_uses_its_own_render_and_reuses_verification_per_call(self):
        self.put("delivered.json", self.batch())
        row = self.cli(self.index, "--production", "--note-for", "c1", "--render", "delivered.json")
        row["heard"] = [dict(listener="user", track="mix", window=[4, 5], question="虚构", finding="虚构")]
        self.put(self.note, [row, row, row])
        archive = self.root / "05_VocalLock" / "c1"
        archive.mkdir(parents=True)
        for path in self.root.iterdir():
            if path.is_file():
                shutil.copyfile(path, archive / path.name)
        (self.root/"c1-mix.wav").unlink()
        with patch("tools.render_evidence.wav", wraps=wav) as reads:
            view = production.production(archive / self.index.name)
            self.assertFalse(view["observations"]["issues"])
            self.assertEqual(reads.call_count, 2)
        self.assertEqual(view["approved_key"], self.before["approved_key"])

    def test_feedback_remains_readable_when_the_record_is_incomplete(self):
        row = self.cli(self.index, "--production", "--note-for", "c1")
        row["feedback"] = [{"quote": "先放着"}]
        self.put(self.note, [row, dict(row, approval="yes")])
        view = self.check()
        self.assertTrue(view["observations"]["issues"])
        self.assertEqual(len(view["observations"]["feedback"]), 1)
        self.assertEqual(view["approved_key"], self.before["approved_key"])
        self.assertNotIn("observations", self.cli(self.index, "--production", "--history"))
