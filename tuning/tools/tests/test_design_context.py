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
            for options in ({}, {"availableModes": ["Soft", "Powerful"]}):
                r = self.analyze(dimension=axis, **options)
                self.assertEqual(r["decision"]["status"], "受限")
                self.assertNotIn("transfer", r["decision"])

    def test_missing_mode_list_and_a_claim_in_a_missing_profile_are_not_freezes_or_grants(self):
        self.signal()
        job = dict(dimension="声线", frozen=["score"])
        pin = dict(profile="missing.json", conditions=dict(modes=["Soft"]))
        plain = self.analyze(**job)
        missing = self.analyze(**job, voice=pin)
        self.assertIn("固定修订不可用", vocal_design.show(missing))
        for row in (plain, missing):
            self.assertEqual(row["decision"]["status"], "待测")
            self.assertIn("可用模式", row["decision"]["reason"])
            self.assertFalse(row["blocks"])
            self.assertNotIn("transfer", row["decision"])
            self.assertIsNone(row["decision"]["prediction"])
            self.assertEqual(row["observed"], plain["observed"])
        for category in ("all", "voice", "tone", "modes", "vocalMode", "vocalModeParams"):
            with self.subTest(category=category):
                d = self.analyze(dimension="声线", frozen=[category])["decision"]
                self.assertEqual(d["status"], "受限")
                self.assertNotIn("transfer", d)

    def test_voice_diagnosis_uses_checked_modes_without_a_calibration(self):
        job = dict(dimension="声线", intent="让后半的元音更集中")
        self.signal()
        no_modes = self.analyze(**job, availableModes=[])["decision"]
        self.assertEqual(no_modes["status"], "受限")
        self.assertNotIn("transfer", no_modes)
        one = self.analyze(**job, availableModes=["Soft", "Powerful"], frozen=["vocalMode_Soft"])
        self.assertEqual(one["sources"]["availableModes"], ["Soft", "Powerful"])
        self.assertEqual(one["decision"]["status"], "保留")
        self.assertEqual(one["decision"]["transfer"]["dimension"], "声线")
        self.assertEqual(one["decision"]["transfer"]["cue"], job["intent"])
        self.assertIsNone(one["decision"]["prediction"])
        for frozen in ("vocalMode_Soft", "voice", "all"):
            d = self.analyze(**job, availableModes=["Soft"], frozen=[frozen])["decision"]
            self.assertEqual(d["status"], "受限")
            self.assertNotIn("transfer", d)
        for invalid in ("Soft", [""], ["Soft", "Soft"], None):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.analyze(**job, availableModes=invalid)

    def test_protected_mode_needs_no_profile_to_keep_a_read_only_diagnosis(self):
        self.signal()
        job = dict(dimension="声线", frozen=["vocalMode_Soft"])
        expected = self.analyze()["observed"]
        for options in ({}, {"voice": dict(profile="missing.json", conditions=dict(modes=["Other"]))}):
            r = self.analyze(**job, **options)
            self.assertEqual(r["observed"], expected)
            self.assertEqual(r["emotion"]["frozen"], ["vocalMode_Soft"])
            self.assertEqual(r["decision"]["status"], "待测")
            self.assertNotIn("transfer", r["decision"])
        for dimension in ("F0", "咬字"):
            r = self.analyze(dimension=dimension, frozen=job["frozen"])
            self.assertEqual(r["observed"], expected)
            self.assertIn("可用模式", r["decision"]["reason"])
            self.assertNotIn("transfer", r["decision"])
            self.assertIsNone(r["decision"]["prediction"])
        locked = self.analyze(dimension="声线", frozen=["voice", "vocalMode_Soft"])
        self.assertEqual(locked["decision"]["status"], "受限")
        with self.assertRaisesRegex(ValueError, "未知冻结"):
            self.analyze(**job, availableModes=["Other"])
        for bad in ("vocalMode_", "vocalMode_ ", "vocalModes_Soft"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.analyze(dimension="声线", frozen=[bad])

    def test_declared_modes_must_cover_the_actual_source_for_voice_and_pitch_prediction(self):
        self.response()
        axes = {"Powerful": {"pitch": 50}}
        self.pin["conditions"].update(modes=["Powerful"], modeParams=axes)
        self.g["curves"] = {"vocalMode_Powerful": dict(points=[], samples=[0]*125)}
        active = dict(vocalModeParams=dict(axes, Inactive={"timbre": 0}))
        other = dict(vocalModeParams={"Soft": {"timbre": 60}})
        for inherited in (False, True):
            self.g.update(voice=other if inherited else active, vocalModeInherited=inherited)
            self.doc["tracks"] = [dict(name="Solo", mainVoice=active if inherited else other)]
            self.pin["conditions"]["inherited"] = inherited
            self.row["conditions"].update(self.pin["conditions"])
            self.write_reports()
            self.put("score.json", self.doc)
            good = self.analyze(availableModes=["Powerful"])
            self.assertEqual(good["decision"]["status"], "建议")
            voice = self.analyze(dimension="声线", availableModes=["Powerful"])
            self.assertIn("transfer", voice["decision"])
            for dimension in ("F0", "声线"):
                with self.subTest(inherited=inherited, dimension=dimension):
                    r = self.analyze(dimension=dimension, availableModes=["Soft"])
                    self.assertEqual(r["observed"], good["observed"])
                    self.assertIn("Powerful", r["decision"]["reason"])
                    self.assertIn("可用模式", r["decision"]["reason"])
                    self.assertIsNone(r["decision"]["prediction"])
                    self.assertNotIn("transfer", r["decision"])
                    if dimension == "F0":
                        self.assertEqual(r["decision"]["gap"], good["decision"]["gap"])
            actual = self.analyze(availableModes=["Soft"], goal=dict(metric="endCents", range=[-1, 1]))
            self.assertEqual(actual["decision"]["status"], "保留")
            self.assertEqual(actual["decision"]["gap"], 0)
            uncalibrated = self.analyze(dimension="声线", availableModes=["Soft"], voice=None)
            self.assertNotIn("transfer", uncalibrated["decision"])
            self.assertIsNone(self.analyze(availableModes=[])["decision"]["prediction"])
            self.assertEqual(self.analyze()["decision"]["status"], "建议")
        # Never fall back to the group's inactive settings when the inherited source is missing.
        del self.doc["tracks"][0]["mainVoice"]
        self.put("score.json", self.doc)
        missing = self.analyze(dimension="声线", availableModes=["Soft"])["decision"]
        self.assertIn("继承", missing["reason"])
        self.assertNotIn("transfer", missing)

    def test_active_local_mode_must_exist_on_the_singer_even_if_the_track_is_empty(self):
        self.signal()
        for inherited in (True, False):
            self.g.update(voice={}, vocalModeInherited=inherited)
            self.doc["tracks"] = [dict(name="Solo", mainVoice={})]
            for points, samples, active in (([], [], False), ([[200, 0]], [0]*100, False),
                                            ([[0, 80]], [], True), ([], [0, 0, 1, 0], True)):
                with self.subTest(inherited=inherited, points=points, samples=samples):
                    self.g["curves"] = {"vocalMode_Powerful": dict(points=points, samples=samples)}
                    self.put("score.json", self.doc)
                    decision = self.analyze(dimension="声线", availableModes=["Soft"])["decision"]
                    self.assertEqual("transfer" in decision, not active)
                    if active:
                        self.assertIn("Powerful", decision["reason"])
                    valid = self.analyze(dimension="声线", availableModes=["Powerful"])["decision"]
                    self.assertIn("transfer", valid)

    def test_profile_supports_pitch_but_does_not_replace_the_singer_mode_list(self):
        self.response()
        self.assertEqual(self.analyze()["decision"]["status"], "建议")
        # Even a valid, inactive response is not an empty catalogue.
        d = self.analyze(dimension="声线")["decision"]
        self.assertEqual(d["status"], "待测")
        self.assertNotIn("transfer", d)
        self.assertIsNone(d["prediction"])
        result = self.analyze(dimension="声线", availableModes=["Soft"])
        self.assertEqual(result["decision"]["transfer"]["dimension"], "声线")
        self.assertIn("未验证档案", vocal_design.show(result))
        axes = {"Powerful": {"pitch": 50}}
        self.g.update(voice=dict(vocalModeParams=axes), curves={"vocalMode_Powerful": dict(points=[], samples=[0]*125)})
        self.pin["conditions"].update(modes=["Powerful"], modeParams=axes)
        self.row["conditions"].update(self.pin["conditions"])
        self.write_reports()
        self.put("score.json", self.doc)
        self.assertEqual(self.analyze()["decision"]["status"], "建议")
        self.assertEqual(self.analyze(dimension="声线")["decision"]["status"], "待测")
        self.assertEqual(self.analyze(dimension="声线", availableModes=["Powerful"],
                                      frozen=["vocalMode_Powerful"])["decision"]["status"], "受限")

    def recorded_voice(self):
        plan = cut_plan()
        plan["scope"][0].update(window=self.job["window"], tracks=["Solo"])
        plan["cues"][0]["window"] = [1.35, 2.95]
        plan.update(initial_version="v3", modes=["Soft", "Powerful"])
        plan["sections"][0].update(modes=["Soft"], pilot="word")
        self.put("take.json", plan)
        self.job.update(performance="take.json", phrase="word", dimension="声线")

    def test_current_catalogue_can_narrow_but_not_expand_a_recorded_section(self):
        self.signal()
        self.recorded_voice()
        for opts in ({}, {"availableModes": ["Soft"]}):
            self.assertEqual(self.analyze(**opts)["decision"]["transfer"]["dimension"], "声线")
        for roster in ([], ["Powerful"], ["BrandNew"]):
            d = self.analyze(availableModes=roster)["decision"]
            self.assertEqual(d["status"], "受限")
            self.assertNotIn("transfer", d)

    def test_recorded_roster_checks_inheritance_and_active_modes_even_without_a_fresh_list(self):
        self.signal()
        self.recorded_voice()
        active = dict(vocalModeParams={"Powerful": {"pitch": 50}})
        unknown = dict(vocalModeParams={"Unknown": {"pronunciation": 5}})
        self.g.update(vocalModeInherited=True, voice=unknown)
        self.put("score.json", self.doc)
        missing = self.analyze()["decision"]
        self.assertIn("继承", missing["reason"])
        self.assertNotIn("transfer", missing)
        self.doc["tracks"] = [dict(name="Solo", mainVoice=active)]
        self.put("score.json", self.doc)
        # Powerful is active, although the section only plans to try Soft.
        valid = self.analyze()
        self.assertEqual(valid["decision"]["transfer"]["dimension"], "声线")
        self.assertNotIn("availableModes", valid["sources"])
        narrow = self.analyze(availableModes=["Soft"])["decision"]
        self.assertIn("Powerful", narrow["reason"])
        self.assertNotIn("transfer", narrow)
        for inherited in (False, True):
            self.g.update(vocalModeInherited=inherited, voice=active if inherited else unknown)
            self.doc["tracks"][0]["mainVoice"] = unknown if inherited else active
            self.put("score.json", self.doc)
            r = self.analyze()
            self.assertEqual(r["observed"], valid["observed"])
            self.assertIn("Unknown", r["decision"]["reason"])
            self.assertNotIn("transfer", r["decision"])

    def test_recorded_roster_checks_local_points_and_samples_before_transfer_and_prediction(self):
        self.response()
        self.recorded_voice()
        for points, samples, active in (([], [0], False), ([[0, 10]], [], True), ([], [0, -2], True)):
            self.g["curves"] = {"vocalMode_Unknown": dict(points=points, samples=samples)}
            self.put("score.json", self.doc)
            voice = self.analyze()["decision"]
            pitch = self.analyze(dimension="F0")["decision"]
            self.assertEqual("transfer" in voice, not active)
            self.assertEqual(pitch["prediction"] is not None, not active)
            if active:
                self.assertIn("Unknown", voice["reason"])
                self.assertIn("Unknown", pitch["reason"])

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
