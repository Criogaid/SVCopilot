"""Saved synthetic projects through production approval, a local revision and write preflight."""

from copy import deepcopy

from tools.edit_target import check_target
from tools.performance import review
from tools.production import production
from tools.tests.project_fixtures import Q, note, project, reference, track, write_project
from tools.tests.test_production import ProductionFixture
from tools.tests.test_vocal_revisions import cut_plan


# At 120 BPM the group starts at 4 s. Local tenths 10..14 are project seconds 5..5.4.
T = Q // 5


def original():
    lead = track("主唱")
    lead["groups"] = [reference("g", 8)]
    answer = track("回答", note("answer", 10))
    data = project(lead, answer)
    data["library"] = [dict(
        uuid="g", name="Verse",
        notes=[note("before", 1), dict(note("word", 2), duration=4*T), note("next", 3)],
        parameters={"pitchDelta": dict(mode="linear", points=[5*T, -10, 15*T, 10])},
    )]
    return data


def local_bend(data):
    # At the two new boundary knots the old slope reads 0 and 8 cents respectively.
    candidate = deepcopy(data)
    candidate["library"][0]["parameters"]["pitchDelta"]["points"] = [
        5*T, -10, 10*T, 0, 12*T, 35, 14*T, 8, 15*T, 10,
    ]
    return candidate


class SavedScope(ProductionFixture):
    def prepare(self, base=None):
        self.base = original() if base is None else base
        self.parent = self.root / "production.json"
        self.main["initial_version"] = "c1"
        self.doc["projects"] = {"c1": "c1.svp"}
        write_project(self.root / "c1.svp", self.base)
        self.put(self.doc["main"], self.main)

        def parent():
            return production(self.put(self.parent.name, self.doc))

        self.doc["comp"] = [dict(take="BASE", phrases=["P01", "P02"], why="沿用",
                                 key=parent()["sources"]["BASE"]["key"])]
        self.perform(self.doc["main"], self.main, "c1", keep=True)
        self.put("parent-check.json", {"fixture": "original"})
        self.doc["technical"] = dict(key=parent()["review_key"], report="parent-check.json", summary="测试原版")
        self.doc["lock"] = dict(key=parent()["lock_key"], version="c1", user_confirmation="模拟原版批准")
        self.lock = parent()
        self.row = self.main["phrases"]["P02"]
        self.main = cut_plan()
        grant = dict(self.main["scope"][0], parent="P02")
        self.doc = dict(title="单字", brief=self.doc["brief"], main="cut.json", projects={"c1": "c1.svp"},
                        rework={"from": self.parent.name, "key": self.lock["approved_key"],
                                "scope": [grant], "reason": "只改主唱一个字"})
        self.put("cut.json", self.main)
        self.index = self.put("production.r02.json", self.doc)
        self.key = production(self.index)["sources"]["BASE"]["key"]

    def submit(self, *trials, take=False):
        """Sign the actual test plan, including each trial and the selected version's two edges."""
        plan, doc = deepcopy(self.main), deepcopy(self.doc)
        row = plan["phrases"]["word"] = deepcopy(self.row)
        del row["result"]
        self.put("new-check.json", {"fixture": "trial"})
        measured = dict(report="new-check.json", summary="合成夹具")
        for number, (data, choice) in enumerate(trials, 2):
            version = f"c{number}"
            doc["projects"][version] = version + ".svp"
            write_project(self.root / doc["projects"][version], data)
            gesture = dict(baseline=review(plan)["current_version"], candidate=version,
                           control="pitchDelta", aim="只试字腹", trial_frozen=["dB"])
            row["gestures"].append(gesture)
            key = review(plan)["trials"]["word"]
            gesture.update(choice=choice, evidence=dict(trial=key, measured=measured))
        row["result"] = "按本轮选择"
        plan["version"] = review(plan)["current_version"]
        plan["reopened"] = dict(version=plan["version"], mix=[
            dict(key=review(plan)["mix_key"], window=[4.8, 5.7], measured=measured)])
        if take:
            doc["takes"] = [dict(id="hold", performance="hold.json", intent="试字腹")]
            self.put("hold.json", plan)
        else:
            doc["comp"] = [dict(take="BASE", phrases=["word"], why="重唱", key=self.key)]
            self.put("cut.json", plan)
        self.put(self.index.name, doc)
        return doc

    def test_reanchored_slope_and_save_as_metadata_can_pass_and_lock_only_the_cut(self):
        self.prepare()
        candidate = local_bend(self.base)
        lead = candidate["tracks"][0]
        lead["mainGroup"]["uuid"] = "new-empty"
        lead["mainRef"].update(groupID="new-empty", uuid="new-ref", timestampLMR=42)
        lead["groups"][0]["timestampLRSR"] = 82
        doc = self.submit((candidate, "B"))
        result = check_target(self.index, target=self.root / "c2.svp")
        self.assertEqual(result["edit_check"]["scope"], doc["rework"]["scope"])
        self.put("technical.json", {"fixture": "second"})
        doc["technical"] = dict(key=result["review_key"], report="technical.json", summary="仅限单字")
        key = production(self.put(self.index.name, doc))["lock_key"]
        doc["lock"] = dict(key=key, version="c2", user_confirmation="模拟单字确认")
        child = production(self.put(self.index.name, doc))
        self.assertEqual(child["stage"], "VOCAL_LOCK")
        self.assertEqual(child["local_scope"], doc["rework"]["scope"])
        self.assertEqual(production(self.parent), self.lock)

    def test_a_bad_b_can_be_rejected_then_replaced_from_the_original(self):
        self.prepare()
        bad = local_bend(self.base)
        bad["tracks"][1]["mainGroup"]["notes"][0]["pitch"] += 1
        self.submit((bad, "A"))
        kept = production(self.index)
        self.assertEqual(kept["current_version"], "c1")
        self.assertIn("review_key", kept)
        self.submit((bad, "A"), (local_bend(self.base), "B"))
        self.assertEqual(check_target(self.index, target=self.root / "c3.svp")["current_version"], "c3")
        self.assertEqual(production(self.parent), self.lock)

    def test_actual_scope_is_checked_before_review_and_write_preflight(self):
        self.prepare()
        for case in ("other track", "next note", "frozen score", "trial level", "whole voice",
                     "mixer", "tempo", "removed track", "point outside", "metadata only", "unreadable"):
            with self.subTest(case=case):
                data = local_bend(self.base)
                group = data["library"][0]
                if case == "other track":
                    # Same control and same seconds on the wrong track. The main group starts at 0.
                    data["tracks"][1]["mainGroup"]["parameters"] = {
                        "pitchDelta": dict(mode="linear", points=[50*T, 0, 52*T, 35, 54*T, 0])}
                elif case == "next note":
                    group["parameters"]["pitchDelta"]["points"].extend([16*T, 35, 18*T, 10])
                elif case == "frozen score":
                    group["notes"][1]["pitch"] += 1
                elif case == "trial level":
                    group["parameters"]["loudness"] = dict(mode="linear", points=[10*T, 0, 12*T, 2, 14*T, 0])
                elif case == "whole voice":
                    data["tracks"][0]["groups"][0]["voice"] = dict(paramTension=.25)
                elif case == "mixer":
                    data["projectMixer"] = dict(gain=-3)
                elif case == "tempo":
                    data["time"]["tempo"][0]["bpm"] = 130
                elif case == "removed track":
                    data["tracks"].pop()
                elif case == "point outside":
                    group["pitchControls"] = [dict(type="point", pos=16*T, pitch=63)]
                elif case == "metadata only":
                    data = deepcopy(self.base)
                    data["tracks"][0]["mainRef"]["timestampLMR"] = 99
                elif case == "unreadable":
                    data = {}
                self.submit((data, "B"))
                with self.assertRaisesRegex(ValueError, "返工|范围"):
                    production(self.index)
                with self.assertRaisesRegex(ValueError, "返工|范围"):
                    check_target(self.index, target=self.root / "c2.svp")

    def test_exact_edges_do_not_grant_a_blick_on_either_side_or_the_listening_cue(self):
        self.prepare()
        for index, offset in ((2, -1), (6, 1), (6, T//2)):
            with self.subTest(index=index, offset=offset):
                data = local_bend(self.base)
                data["library"][0]["parameters"]["pitchDelta"]["points"][index] += offset
                self.submit((data, "B"))
                with self.assertRaisesRegex(ValueError, "返工|范围"):
                    production(self.index)

    def test_a_single_interior_point_can_pull_the_slope_outside_the_grant(self):
        self.prepare()
        data = deepcopy(self.base)
        data["library"][0]["parameters"]["pitchDelta"]["points"][2:2] = [12*T, 35]
        self.submit((data, "B"))
        with self.assertRaisesRegex(ValueError, "返工|范围"):
            production(self.index)

    def test_first_bend_on_an_empty_lane_can_be_bounded_locally(self):
        base = original()
        base["library"][0]["parameters"]["pitchDelta"] = dict(mode="cubic", points=[])
        self.prepare(base)
        data = deepcopy(base)
        data["library"][0]["parameters"]["pitchDelta"] = dict(mode="linear", points=[10*T, 0, 12*T, 35, 14*T, 0])
        self.submit((data, "B"))
        self.assertIn("review_key", production(self.index))

    def test_the_same_automation_affects_both_placements(self):
        base = original()
        base["tracks"][1]["groups"].append(reference("g", 8))
        self.prepare(base)
        self.submit((local_bend(base), "B"))
        with self.assertRaisesRegex(ValueError, "返工|范围"):
            production(self.index)

    def test_take_and_intermediate_b_must_also_fit(self):
        self.prepare()
        bad = local_bend(self.base)
        bad["library"][0]["parameters"]["pitchDelta"]["points"][2] -= T
        self.submit((local_bend(self.base), "B"), take=True)
        self.assertTrue(production(self.index)["sources"]["hold"]["key"])
        with self.subTest(branch="take"):
            self.submit((bad, "B"), take=True)
            with self.assertRaisesRegex(ValueError, "返工|范围"):
                production(self.index)
        with self.subTest(branch="main"):
            # A final-vs-parent comparison alone would miss the selected intermediate version.
            self.submit((bad, "B"), (local_bend(self.base), "B"))
            with self.assertRaisesRegex(ValueError, "返工|范围"):
                production(self.index)
