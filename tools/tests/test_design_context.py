"""A short reply, a protected curve and a scoped trial, on a synthetic score."""

from tools import performance, vocal_design
from tools.json_records import read
from tools.tests.test_production import EXAMPLE
from tools.tests.test_vocal_design import Fixture, table
from tools.tests.test_vocal_revisions import cut_plan


class DesignContext(Fixture):
    def scoped(self, track="Solo", frozen=()):
        self.response()
        plan = cut_plan()
        plan["scope"][0].update(window=self.job["window"], tracks=[track])
        plan.update(initial_version="v3")
        plan["cues"][0]["window"] = [1.35,2.95]
        keep = dict(action="keep", why="先不改")
        gesture = dict(control="loudness", aim="字腹再打开", baseline="v3", candidate="v4")
        if frozen:
            gesture["trial_frozen"] = list(frozen)
        plan["phrases"]["word"] = dict(
            intent="先忍住，再追一句", reference="无参考", gestures=[gesture],
            decisions=dict(entry="接前字", stress="あ", exit="还没说完", listen_for="下一字",
                           voice=dict(action="blocked", why="无模式"), leftOffset=keep, strength=keep))
        performance.review(plan)
        self.job.update(performance="take.json", phrase="word")
        self.put("take.json", plan)
        return plan

    def test_studio_roster_applies_even_before_back_linking(self):
        self.response()
        plan, index = read(EXAMPLE / "performance.json"), read(EXAMPLE / "production.json")
        plan.update(initial_version="v3", scope=[dict(id="P01", window=[0, 1]),
                                                 dict(id="P02", window=self.job["window"])], cues=[])
        self.put("performance.json", plan)
        self.put("studio.json", read(EXAMPLE / "studio.json"))
        self.job.update(studio="studio.json", phrase="P02")
        for linked in (True, False):
            if not linked:
                index.pop("studio")
            self.put("production.json", index)
            for dimension in ("F0", "力度"):
                r = self.analyze(dimension=dimension)
                self.assertIn("recordTracks", r["emotion"], (linked, r["blocks"]))
                self.assertEqual(set(r["emotion"]["recordTracks"]), {"主唱", "回答"})
                self.assertIn("声部", r["decision"]["reason"])
                self.assertNotIn("transfer", r["decision"])
                self.assertIsNone(r["decision"]["prediction"])

    def test_shared_unknown_vowel_cannot_authorize_a_single_note_response(self):
        self.response()
        phones = table(self.g)
        first, second = phones["verse"]
        first["phonemes"].clear()
        second["phonemes"][0].update(start=1.5)
        self.put("phones.json", phones)
        for dimension in ("F0", "咬字", "力度"):
            r = self.analyze(dimension=dimension)
            self.assertIn("归属", r["decision"]["reason"])
            self.assertIsNone(r["decision"]["prediction"])
            self.assertNotIn("transfer", r["decision"])
            self.assertIsNotNone(r["decision"]["current"]["trajectory"])

    def test_profile_cannot_override_recorded_limits(self):
        plan = self.scoped(frozen=["strength"])
        plan["phrases"]["word"]["gestures"][0]["trial_frozen"].append("vocalMode_Soft")
        plan.update(modes=["Soft"])
        plan["phrases"]["word"]["decisions"]["leftOffset"] = dict(action="blocked", why="提前辅音已经够长")
        self.put("take.json", plan)
        performance.review(plan)
        self.pin["conditions"].update(modes=["Powerful"])
        for axis in ("声线", "咬字"):
            r = self.analyze(dimension=axis)
            self.assertEqual(r["decision"]["status"], "受限")
            self.assertNotIn("transfer", r["decision"])

    def test_diction_shows_the_whole_phone_but_keeps_work_inside_the_phrase(self):
        self.response()
        phones = table(self.g)
        first, second = phones["verse"]
        first["phonemes"][0].update(end=1.70)
        second["phonemes"] = [dict(symbol="s", start=1.70, end=1.84),
                              dict(symbol="a", start=1.84, end=2.75)]
        self.put("phones.json", phones)
        for left in (1.5, 1.75):
            r = self.analyze(dimension="咬字", window=[left, 2.75])
            self.assertEqual(r["target"]["window"], [1.84, 2.75])
            transfer = r["decision"]["transfer"]
            self.assertEqual(transfer["window"], [max(1.70, left), 2.75])
            self.assertEqual(transfer["phoneWindow"], [1.70, 2.75])
            self.assertEqual(transfer["contextOnly"], left > 1.70)

    def test_explicit_slice_cannot_be_widened_by_loading_the_record(self):
        self.scoped()
        r = self.analyze(window=[1.75, 2.50])
        self.assertEqual(r["window"],[1.75,2.50])
        self.assertEqual(r["emotion"]["recordWindow"],[1.5,2.75])
        self.assertEqual(r["decision"]["status"],"受限")
        self.assertIsNone(r["decision"]["prediction"])

    def test_record_tracks_apply_to_both_prediction_and_transfer(self):
        self.scoped("Answer")
        for dimension in ("F0", "力度"):
            r = self.analyze(dimension=dimension)
            self.assertEqual(r["decision"]["status"],"受限")
            self.assertIn("声部", r["decision"]["reason"])
            self.assertNotIn("transfer",r["decision"])

    def test_trial_restricts_pitch_only_during_its_lifetime(self):
        plan = self.scoped(frozen=["pitch"])
        r = self.analyze()
        self.assertEqual(r["decision"]["status"],"受限")
        self.assertEqual(r["emotion"]["trialFrozen"],["pitch"])
        self.assertEqual(self.analyze(dimension="力度")["decision"]["transfer"]["dimension"],"力度")
        action = plan["phrases"]["word"]["gestures"][0]
        action.update(choice="A", evidence=dict(trial=performance.review(plan)["trials"]["word"],
                                               measured=dict(report="loud.json", summary="虚构")))
        self.put("loud.json", {"heard":False})
        self.put("take.json", plan)
        r = self.analyze()
        self.assertEqual(r["emotion"]["trialFrozen"],[])
        self.assertEqual(r["decision"]["status"], "建议", r["decision"])

    def test_hand_drawn_pitch_does_not_forbid_diction_or_loudness(self):
        self.response()
        self.g["points"] = [[500,0], [1200,-60], [2000,0]]
        self.put("score.json",self.doc)
        for axis in ("咬字","力度"):
            r = self.analyze(frozen=["pitch"], dimension=axis)
            self.assertEqual(r["decision"]["transfer"]["dimension"], axis)
            self.assertIsNone(r["decision"]["prediction"])
        r = self.analyze()
        self.assertIsNone(r["decision"]["prediction"])
        self.assertIn("已有", r["decision"]["reason"])
        self.assertIn("原曲线", r["decision"]["retract"])
        self.assertTrue(r["observed"]["notes"])

    def test_old_points_have_local_neighbours_and_no_new_pitch_amount(self):
        self.response()
        self.g.update(mode="linear", points=[[800, 0], [1100, -20], [2500, -10], [3150, 0]])
        self.put("score.json", self.doc)
        report = self.analyze()
        self.assertEqual(report["decision"]["pitchContext"],
                         dict(mode="linear", localBlick=[1100, 3100], before=[800, 0], inside=2, after=[3150, 0]))
        self.assertIn("组内 blick", vocal_design.show(report))
        self.assertIsNone(report["decision"]["prediction"])

    def test_same_frames_with_another_declared_origin_are_not_identical_evidence(self):
        self.signal()
        self.put("dry.json", dict(frames=self.rows, sha256="1"*64))
        a = self.analyze()
        self.assertFalse(a["audioBinding"]["matched"])
        self.put("dry.json", dict(frames=self.rows, sha256="2"*64))
        b = self.analyze()
        self.assertNotEqual(a["fingerprint"], b["fingerprint"])
        self.assertEqual(a["observed"], b["observed"])
        self.assertIn("谱面候选", vocal_design.show(b))
        c = self.analyze(words=[dict(onset=3500, stress="重复中第一次承认")])
        self.assertIn("指定重音", vocal_design.show(c))

    def test_consonant_only_neighbour_cannot_assign_a_crossing_vowel_to_one_pitch(self):
        self.response()
        ph = table(self.g)
        ph["verse"][0]["phonemes"] = [dict(symbol="t", start=1.5, end=1.54)]
        ph["verse"][1]["phonemes"][0]["start"] = 1.54
        self.put("phones.json", ph)
        for axis in ("F0", "咬字"):
            r = self.analyze(dimension=axis)
            self.assertTrue(r["target"]["partialVowel"])
            self.assertIsNone(r["decision"]["prediction"])
            self.assertNotIn("transfer", r["decision"])
        # An independently followed vowel beginning slightly ahead of the score
        # is not on its own evidence that two words share the same vowel.
        ph["verse"][0]["phonemes"].append(dict(symbol="o", start=1.54, end=1.72))
        ph["verse"][1]["phonemes"][0]["start"] = 1.72
        self.put("phones.json", ph)
        self.assertFalse(self.analyze()["target"]["partialVowel"])

    def test_continuation_with_its_own_phones_shares_the_word_boundaries(self):
        self.signal()
        self.g["notes"][1]["lyrics"] = "+"
        self.put("score.json", self.doc)
        ph = table(self.g)
        a, b = ph["verse"]
        b["phonemes"] = [dict(symbol="s", start=1.70, end=1.84), dict(symbol="a", start=1.84, end=2.63),
                         dict(symbol="N", start=2.63, end=2.75)]
        for head, start in (([], 1.70), ([dict(symbol="cl", start=1.6, end=1.7)], 1.6)):
            a["phonemes"] = head
            self.put("phones.json", ph)
            d = self.analyze(dimension="咬字")["decision"]
            self.assertEqual(d["transfer"]["window"], [start, 2.75])
            self.assertEqual(d["transfer"]["phoneWindow"], [start, 2.75])

    def test_nearby_platforms_keep_a_slow_glide_out_of_an_automatic_scoop(self):
        self.response()
        for i in range(125):
            self.rows[i][1] = 60 + 5*max(0, min(1, (i-22)/28))
        self.put("dry.json", self.rows)
        entry = self.analyze(goal=dict(metric="startCents", range=[-50, -30]))
        self.assertIn("nearbyPlateaus", entry["observed"]["notes"][1])
        self.assertEqual(entry["decision"]["status"], "待测")
        self.assertIn("归属", entry["decision"]["reason"])
        self.assertIsNone(entry["decision"]["prediction"])
        self.job.pop("goal")
        plain = self.analyze()
        self.assertEqual(plain["decision"]["status"], "保留")
        self.assertIn("上行", vocal_design.show(plain))
        self.assertIn("邻近稳音", vocal_design.show(plain))
        self.assertFalse(plain["observed"]["transitions"]["dry"])

    def short(self):
        self.signal()
        ph = table(self.g)
        ph["verse"][1]["phonemes"] = [dict(symbol="a", start=2., end=2.18)]
        self.put("phones.json", ph)
        self.job["words"] = [dict(onset=3500, stress="这次是反问")]

    def test_shortness_alone_cannot_overrule_a_testable_request(self):
        self.short()
        r = self.analyze(goal=dict(metric="endCents",range=[-60,-40]))
        self.assertTrue(r["target"]["short"])
        self.assertEqual(r["decision"]["status"],"待测")
        self.assertEqual(r["decision"]["gap"],-40)
        self.assertIsNone(r["decision"]["prediction"])
        self.assertEqual(self.analyze(goal=dict(metric="endCents",range=[-1,1]))["decision"]["status"],"保留")

    def test_moving_vowel_narrates_direction_without_inventing_stability(self):
        self.short()
        for i in range(18):
            self.rows[i+50][1] = 65 - i*.18
        self.put("dry.json",self.rows)
        r = self.analyze()
        self.assertIsNone(r["decision"]["current"]["centerCents"])
        self.assertEqual(r["decision"]["status"], "待测")
        self.assertIn("下行",vocal_design.show(r))
        self.assertIn("收",r["decision"]["question"])
        self.assertNotIn("回到本音中心",r["target"]["hold"])
        self.assertIsNone(r["decision"]["prediction"])

    def test_a_different_dimension_does_not_remove_a_persistent_protection(self):
        self.scoped(frozen=["pitch"])
        for frozen in (["dB"], ["loudness"], ["all"]):
            d = self.analyze(dimension="力度", frozen=frozen)["decision"]
            self.assertEqual(d["status"],"受限")
            self.assertNotIn("transfer",d)
