"""Synthetic locked rounds, including a cut inside a parent phrase. No SV2 or audio required."""

import unittest
from copy import deepcopy
from unittest.mock import patch

from tools import performance, production, studio_post
from tools.json_records import read
from tools.production_files import RoundFiles
from tools.project_clock import ProjectClock
from tools.project_diff import Project, QUARTER
from tools.tests.test_production import EXAMPLE, ProductionFixture


def cut_plan():
    plan = read(EXAMPLE / "performance.json")
    plan.update(initial_version="c1", peak="word", scope=[
        {"id": "word", "window": [5, 5.4], "tracks": ["主唱"]}],
        cues=[{"phrase": "word", "window": [4.8, 5.7], "listen_for": "接住前字，保留回答"}])
    plan["sections"][0].update(phrases=["word"], pilot="word")
    return plan


def placement(*groups):
    """Small in-memory Project, using the real timing and placement methods."""
    project = Project.__new__(Project)
    project.clock = ProjectClock.from_doc(dict(quarter=QUARTER, tempo=[dict(position=0, bpm=60)]))
    project.tracks, project.library = {}, {}
    for name, key, starts in groups:
        track = project.tracks.setdefault(name, dict(name=name, mainRef={"isInstrumental": False},
                                                     mainGroup={"notes": []}, mixer=dict(solo=False, mute=False), groups=[]))
        track["groups"].append(dict(groupID=key, blickOffset=0))
        project.library[key] = dict(notes=[dict(onset=t*QUARTER, duration=QUARTER) for t in starts])
    project.data = {"tracks": list(project.tracks.values())}
    return project


class RevisionFixture(ProductionFixture):
    def setUp(self):
        super().setUp()
        self.doc["studio"] = "studio.json"
        self.put("studio.json", read(EXAMPLE / "studio.json"))
        self.parent = self.locked()
        self.before = {p: p.read_bytes() for p in self.root.iterdir()}
        self.main = cut_plan()
        grant = dict(deepcopy(self.main["scope"][0]), parent="P02")
        self.doc = {"title": "一字返工", "brief": self.doc["brief"], "main": "cut.json",
                    "projects": {"c1": "c1.svp"},
                    "rework": {"from": "production.json", "key": self.parent["approved_key"],
                               "reason": "只改主唱中间一个字", "scope": [grant]}}

    def view(self, doc=None, plan=None, name="round2.json"):
        doc = self.doc if doc is None else doc
        self.put(doc["main"], self.main if plan is None else plan)
        return production.production(self.put(name, doc))

    def legacy(self, pid):
        self.main = read(EXAMPLE / "performance.json")
        entries = [p for p in self.main["scope"] if p["id"] == pid]
        self.main.update(initial_version="c1", peak=pid, scope=entries, cues=[])
        self.main["sections"][0].update(phrases=[pid], pilot=pid)
        self.doc["rework"]["scope"] = [pid]

    def group_trial(self, pid, target, candidate="fresh"):
        row = read(self.root / "performance.json")["phrases"]["P02"]
        del row["result"]
        row["gestures"] = [dict(control="paramLoudness", group=target, baseline="c1", candidate=candidate,
                                aim="仅限已授权整组")]
        self.main["phrases"][pid] = row


class HistoricalChild(RevisionFixture):
    def test_old_opaque_approval_still_matches_but_cannot_grant_an_edit(self):
        self.legacy("P02")
        self.doc["comp"] = [dict(take="BASE", phrases=["P02"], why="沿用定稿",
                                 key=self.view()["sources"]["BASE"]["key"])]
        self.perform("cut.json", self.main, "c2")
        self.put("checked.json", {"fixture": "second round"})
        # Immutable historical inputs from the original marker-only fixture.
        self.doc["technical"] = dict(key="44b5ebf4b0e835b926f578a69edca5ad7e1d5ca900d44a1b31c4f41845d48542",
                                     report="checked.json", summary="旧式返工")
        self.doc["lock"] = dict(key="2505aa74164ecf9678d5dbb31e43f1ac5be27442ddea85ff23e1975f7f2730f1",
                                version="c2", user_confirmation="单句确认")
        locked = self.view()
        # Fixed before effective scopes were added. The old approval is still for one phrase only.
        self.assertEqual(locked["approved_key"], "9ed01d353f7b5c82ae3e255edea1f6ff47a2501844c62899f823ba221ef8df14")
        self.assertTrue(locked["materials"]["issues"])
        del self.doc["lock"]
        with self.assertRaisesRegex(ValueError, "实际范围"):
            self.view()


class ParentJoins(unittest.TestCase):
    def test_only_adjacent_edges_not_the_outer_song_boundaries_or_a_whole_long_break(self):
        plan = read(EXAMPLE / "performance.json")
        plan["scope"] = [dict(id="P01", window=[0, .2]), dict(id="P02", window=[.2, .5]),
                         dict(id="P03", window=[10, 11])]
        plan["sections"][0]["phrases"].append("P03")
        plan["cues"] = [dict(phrase="P03", window=[10.8, 11.3], listen_for="外侧收声")]
        self.assertEqual(list(production._parent_joins(plan)), [
            ("P01", "P02", ("P01", "P02", 0, .5)), ("P02", "P01", ("P01", "P02", 0, .5)),
            ("P02", "P03", ("P02", "P03", .2, 1)), ("P03", "P02", ("P02", "P03", 9.5, 10.5))])
        plan["scope"] = [dict(id="P02", window=[.2, .5])]
        plan["sections"][0]["phrases"] = ["P02"]
        plan["cues"] = []
        self.assertEqual(list(production._parent_joins(plan)), [])

    def test_separate_phrases_keep_their_own_parent_cues(self):
        plan = read(EXAMPLE / "performance.json")
        plan["scope"][1]["separate"] = True
        plan["cues"] = [dict(phrase="P01", window=[3.8, 4.1], listen_for="余气"),
                        dict(phrase="P02", window=[4.1, 4.4], listen_for="接话")]
        self.assertEqual(list(production._parent_joins(plan)), [
            ("P01", "P02", ("P01", "余气", 3.8, 4.1)), ("P02", "P01", ("P02", "接话", 4.1, 4.4))])


class LocalRevisions(RevisionFixture):
    scored = True

    def whole_phrase(self, windows):
        self.legacy("P02")
        self.doc["comp"] = [dict(take="BASE", phrases=["P02"], why="沿用定稿",
                                 key=self.view()["sources"]["BASE"]["key"])]
        self.perform("cut.json", self.main, "c2", windows=windows)

    def test_whole_phrase_rework_needs_one_measured_window_over_the_actual_parent_join(self):
        self.whole_phrase([[4.2, 7]])
        mix = self.main["reopened"]["mix"]
        original = mix[0]
        for spans in ([], [[4.2, 7]], [[3.5, 4.2], [4.2, 7]], [[4.1, 7]]):
            with self.subTest(spans=spans):
                mix[:] = [dict(original, window=w) for w in spans]
                state = self.view()
                self.assertFalse(state["measurement_coverage"]["complete"])
                self.assertEqual(state["measurement_coverage"]["joins"], [("P01", "P02", 3.5, 4.7)])
                self.assertNotIn("review_key", state)
        mix[:] = [original, dict(window=[3.5, 4.7], key=original["key"], heard="测试听审")]
        self.assertNotIn("review_key", self.view())
        mix[1]["measured"] = original["measured"]
        state = self.view()
        self.assertIn("review_key", state)
        self.assertEqual(state["measurement_coverage"]["joins"], [])
        self.assertEqual(state["local_scope"][0]["window"], [4.2, 7])
        self.assertEqual(self.cli(self.root / "production.json", "--production"), self.parent)

    def test_whole_phrase_take_must_measure_the_same_parent_join_before_selection(self):
        self.legacy("P02")
        take = deepcopy(self.main)
        self.perform("take.json", take, "c2", windows=[[4.2, 7]])
        self.doc["takes"] = [dict(id="soft", intent="留白", performance="take.json")]
        source = self.view()["sources"]["soft"]
        self.assertIsNone(source["key"])
        self.assertEqual(source["measurement_coverage"]["joins"], [("P01", "P02", 3.5, 4.7)])
        take["reopened"]["mix"][0]["window"] = [3.5, 7]
        self.put("take.json", take)
        self.assertTrue(self.view()["sources"]["soft"]["key"])

    def test_an_unselected_take_does_not_gain_a_key_or_a_veto_when_the_main_is_locked(self):
        self.legacy("P02")
        self.doc["comp"] = [dict(take="BASE", phrases=["P02"], why="独立整合",
                                 key=self.view()["sources"]["BASE"]["key"])]
        self.perform("take.json", deepcopy(self.main), "c2", windows=[[4.2, 7]])
        self.doc["takes"] = [dict(id="soft", intent="试唱", performance="take.json")]
        self.perform("cut.json", self.main, "c3", windows=[[3.5, 7]])
        self.put("checked.json", {"fixture": "new"})
        state = self.view()
        self.assertIsNone(state["sources"]["soft"]["key"])
        self.doc["technical"] = dict(key=state["review_key"], report="checked.json", summary="模拟复核")
        self.doc["lock"] = dict(key=self.view()["lock_key"], version="c3", user_confirmation="模拟确认")
        locked = self.view()
        self.assertIsNone(locked["sources"]["soft"]["key"])
        self.assertFalse(locked["materials"]["issues"])

    def test_previous_whole_phrase_approval_keeps_its_key_but_reports_the_missing_join(self):
        self.whole_phrase([[4.2, 7]])
        self.put("checked.json", {"fixture": "second round"})
        # Signed by the preceding implementation, which checked only the whole phrase.
        self.doc["technical"] = dict(key="73f1fb4a40b1bed0181140bc6916cc7e1afda06953a33d5d683c11202468f1ea",
                                     report="checked.json", summary="旧式返工")
        self.doc["lock"] = dict(key="971d7e0de1a5bd7850e14762d369c967f6e8b681fecb9a2681071367038817b4",
                                version="c2", user_confirmation="单句确认")
        locked = self.view()
        self.assertEqual(locked["stage"], "VOCAL_LOCK")
        self.assertEqual(locked["approved_key"], "ff58c3c85cab351f66cf828cee60ed41c344af9962410cb378f0fe68275d9348")
        self.assertFalse(locked["measurement_coverage"]["complete"])
        self.assertIn("接缝", locked["materials"]["issues"][0])
        history = self.cli(self.root / "round2.json", "--production", "--history")
        self.assertNotIn("approved_key", history)
        self.assertTrue(history["materials"]["issues"])
        next_plan = dict(self.main, initial_version="c2", phrases={})
        del next_plan["version"], next_plan["reopened"]
        next_doc = dict(title="下一轮", brief=self.doc["brief"], main="next.json", projects={"c2": "c2.svp"},
                        rework={"from": "round2.json", "key": locked["approved_key"], "scope": ["P02"], "reason": "重唱"})
        with self.assertRaisesRegex(ValueError, "材料失配"):
            self.view(next_doc, next_plan, "round3.json")
        self.assertEqual(self.cli(self.root / "production.json", "--production"), self.parent)
        del self.doc["lock"]
        with self.assertRaisesRegex(ValueError, "接缝"):
            self.view()

    def test_cut_locks_only_after_the_edges_have_been_measured(self):
        directed = self.view()
        self.assertEqual(directed["local_scope"], self.doc["rework"]["scope"])
        self.doc["comp"] = [dict(take="BASE", phrases=["word"], why="从原定稿起步",
                                 key=directed["sources"]["BASE"]["key"])]
        self.perform("cut.json", self.main, "c2", windows=[[5, 5.4]])
        state = self.view()
        self.assertNotIn("review_key", state)
        self.assertTrue(state["measurement_coverage"]["joins"])
        self.main["reopened"]["mix"][0]["window"] = [4.8, 5.7]
        self.put("checked.json", {"fixture": "second round"})
        self.doc["technical"] = dict(key=self.view()["review_key"], report="checked.json", summary="合成测试")
        self.doc["lock"] = dict(key=self.view()["lock_key"], version="c2", user_confirmation="虚构的单字确认")
        locked = self.view()
        self.assertEqual(locked["stage"], "VOCAL_LOCK")
        self.assertNotEqual(locked["approved_key"], self.parent["approved_key"])
        self.assertEqual(locked["unheard"], ["word"])
        self.assertIn("仅锁定", locked["next"])
        with self.assertRaisesRegex(ValueError, "VOCAL_LOCK"):
            production.check_edit(locked)
        for path, contents in self.before.items():
            self.assertEqual(path.read_bytes(), contents, path)
        self.assertEqual(self.cli(self.root / "production.json", "--production"), self.parent)

        # A new local id cannot revert to the first generation's wider bounds or track roster.
        third = cut_plan()
        third.update(initial_version="c2", peak="vowel")
        third["sections"][0].update(phrases=["vowel"], pilot="vowel")
        third["cues"][0]["phrase"] = "vowel"
        row = dict(id="vowel", window=[5.1, 5.3], tracks=["主唱"])
        third["scope"] = [row]
        link = {"from": "round2.json", "key": locked["approved_key"], "reason": "元音"}
        doc = dict(title="元音", main="third.json", brief=self.doc["brief"], projects={"c2": "c2.svp"}, rework=link)
        for change, issue in (({}, None), ({"window": [4.9, 5.3]}, "超出父句"),
                              ({"tracks": ["回答"]}, "人声轨范围")):
            third["scope"] = [dict(row, **change)]
            link["scope"] = [dict(third["scope"][0], parent="word")]
            if not issue:
                self.assertEqual(self.view(doc, third, "round3.json")["stage"], "DIRECTED")
            else:
                with self.assertRaisesRegex(ValueError, issue):
                    self.view(doc, third, "round3.json")
        downgrade = dict(cut_plan(), initial_version="c2")
        del downgrade["scope"][0]["tracks"]
        link["scope"] = ["word"]
        with self.assertRaisesRegex(ValueError, "声部不符"):
            self.view(doc, downgrade, "round3.json")

    def test_only_explicit_local_grants_with_persistent_protection(self):
        grant = self.doc["rework"]["scope"][0]
        for change, issue in (({"tracks": []}, "获准人声轨"), ({"tracks": ["主唱", "主唱"]}, "重复"),
                              ({"tracks": ["钢琴"]}, "人声轨范围"), ({"tracks": ["其他"]}, "人声轨范围"),
                              ({"tracks": ["mix"]}, "获准人声轨"), ({"window": [3.9, 5.3]}, "超出父句")):
            plan = deepcopy(self.main)
            plan["scope"][0].update(change)
            plan["cues"][0]["window"] = [3.5, 6]
            link = dict(self.doc["rework"], scope=[dict(grant, **change)])
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, issue):
                self.view(dict(self.doc, rework=link), plan)
        for scope in ([], ["word"], [dict(grant, id="other")], [dict(grant, parent="P01")],
                      [dict(grant, window=[5, 5.2])], [dict(grant, tracks=["回答"])], [grant, grant]):
            with self.subTest(scope=scope), self.assertRaises(ValueError):
                self.view(dict(self.doc, rework=dict(self.doc["rework"], scope=scope)))
        for change, issue in (({"frozen": []}, "冻结项"), ({"score_edits": ["pitch"]}, "谱面权限"),
                              ({"cues": []}, "两端接句")):
            with self.assertRaisesRegex(ValueError, issue):
                self.view(plan=dict(self.main, **change))
        with self.assertRaisesRegex(ValueError, "原定稿"):
            self.view({k: v for k, v in self.doc.items() if k != "rework"})
        # A Take may not exchange the granted track for a different singer.
        take = deepcopy(self.main)
        take["scope"][0]["tracks"] = ["回答"]
        self.put("other.json", take)
        with self.assertRaisesRegex(ValueError, "声部不符"):
            self.view(dict(self.doc, takes=[dict(id="t", intent="回答", performance="other.json")]))

    def test_disconnected_cuts_in_one_phrase_do_not_authorize_the_gap(self):
        self.main["scope"].append(dict(id="next", window=[6, 6.3], tracks=["回答"]))
        self.doc["rework"]["scope"].append(dict(self.main["scope"][1], parent="P02"))
        self.main["cues"].append(dict(phrase="next", window=[5.9, 6.4], listen_for="回答入口"))
        self.main["sections"][0]["phrases"].append("next")
        with self.assertRaisesRegex(ValueError, "separate"):
            self.view()
        self.main["scope"][1]["separate"] = True
        authorized = self.view()
        self.doc["comp"] = [dict(take="BASE", phrases=["word", "next"], why="合并",
                                 key=authorized["sources"]["BASE"]["key"])]
        with self.assertRaisesRegex(ValueError, "不能跨过"):
            self.view()

    def test_a_new_studio_cannot_silently_change_the_authorized_singer(self):
        sheet = read(EXAMPLE / "studio.json")
        sheet.pop("mix_plan")
        sheet.update(production="round2.json", cards={"word": sheet["cards"]["P02"]},
                     parts=[dict(sheet["parts"][0], track="另一位", phrases=["word"])])
        self.doc["studio"] = "cut.studio.json"
        self.put("cut.studio.json", sheet)
        with self.assertRaisesRegex(ValueError, "未列入"):
            self.view()
        sheet["parts"][0]["track"] = "主唱"
        self.put("cut.studio.json", sheet)
        self.assertEqual(self.view()["stage"], "DIRECTED")

    def test_split_still_requires_original_contact(self):
        self.main = read(EXAMPLE / "performance.json")
        self.main["initial_version"] = "c1"
        self.main["scope"][1]["separate"] = True
        self.main["cues"] = [dict(phrase="P01", window=[3.8, 4.05], listen_for="P02"),
                             dict(phrase="P02", window=[4.14, 4.4], listen_for="接话")]
        self.doc["rework"]["scope"] = ["P01", "P02"]
        base = self.view()["sources"]["BASE"]["key"]
        self.doc["comp"] = [dict(take="BASE", phrases=[pid], why="沿用定稿", key=base)
                            for pid in ("P01", "P02")]
        self.perform("cut.json", self.main, "c2", windows=[[2, 4.05], [4.14, 7]])
        state = self.view()
        self.assertEqual(state["measurement_coverage"]["joins"], [("P01", "P02", 3.5, 4.7)])
        self.assertNotIn("review_key", state)
        mix = self.main["reopened"]["mix"]
        mix.append(dict(mix[0], window=[3.5, 4.7]))
        self.assertIn("review_key", self.view())

    def test_third_round_does_not_forget_an_omitted_neighbour(self):
        self.whole_phrase([[3.5, 7]])
        self.put("checked.json", {"fixture": "second round"})
        self.doc["technical"] = dict(key=self.view()["review_key"], report="checked.json", summary="接缝已测")
        self.doc["lock"] = dict(key=self.view()["lock_key"], version="c2", user_confirmation="单句确认")
        locked = self.view()
        self.legacy("P02")
        self.main["initial_version"] = "c2"
        self.doc = dict(title="第三轮", brief=self.doc["brief"], main="third.json", projects={"c2": "c2.svp"},
                        rework={"from": "round2.json", "key": locked["approved_key"], "scope": ["P02"], "reason": "末字"})

        def view():
            return self.view(name="round3.json")

        self.doc["comp"] = [dict(take="BASE", phrases=["P02"], why="沿用定稿",
                                 key=view()["sources"]["BASE"]["key"])]
        self.perform("third.json", self.main, "c3", windows=[[4.2, 7]])
        state = view()
        seam = ("P01", "P02", 3.5, 4.7)
        self.assertNotIn("review_key", state)
        self.assertEqual(state["measurement_coverage"]["joins"], [seam])
        self.assertEqual(state["joins"], [seam])
        self.main["reopened"]["mix"][0]["window"] = [3.5, 7]
        state = view()
        self.assertIn("review_key", state)
        self.assertEqual(state["local_scope"][0]["window"], [4.2, 7])
        self.assertEqual(state["joins"], [seam])  # Measuring the join did not amount to hearing it.

    def test_missing_intermediate_roster_does_not_forget_an_older_restriction(self):
        self.legacy("P02")
        self.doc["comp"] = [dict(take="BASE", phrases=["P02"], why="沿用定稿",
                                 key=self.view()["sources"]["BASE"]["key"])]
        self.perform("cut.json", self.main, "c2")
        self.put("checked.json", {"fixture": "second round"})
        self.doc["technical"] = dict(key=self.view()["review_key"], report="checked.json", summary="旧式返工")
        self.doc["lock"] = dict(key=self.view()["lock_key"], version="c2", user_confirmation="单句确认")
        locked = self.view()
        self.assertEqual(locked["local_scope"], [dict(id="P02", parent="P02", window=[4.2, 7], tracks=["主唱", "回答"])])
        self.legacy("P02")
        self.main["initial_version"] = "c2"
        third = dict(title="第三轮", brief=self.doc["brief"], main="third.json", projects={"c2": "c2.svp"},
                     rework={"from": "round2.json", "key": locked["approved_key"], "scope": ["P02"], "reason": "末字"})
        self.assertEqual(self.view(third, self.main, "round3.json")["local_scope"], locked["local_scope"])
        self.group_trial("P02", "主唱/group@0", "s1")
        self.main["phrases"]["P02"]["gestures"][0]["baseline"] = "c2"
        with self.assertRaisesRegex(ValueError, "复用旧轮"):
            self.view(third, self.main, "round3.json")

    def test_standalone_parent_uses_the_actual_project_for_a_new_track_grant(self):
        # Without any studio, take the available voices from the approved project.
        parent = dict(effective_scope=[dict(id="P02", window=[4.2, 7])])
        with patch.object(production, "Project") as reader:
            saved = reader.return_value
            saved.audible.return_value = ["主唱", "钢琴", "另一句"]
            saved.tracks = {n: dict(name=n, mainRef={"isInstrumental": n == "钢琴"})
                            for n in ("主唱", "钢琴", "静音", "另一句")}
            saved.references.side_effect = lambda t: {"v": (dict(blickOffset=2 if t["name"] == "另一句" else 5),
                                                             dict(notes=[dict(onset=0, duration=1)]))}
            saved.seconds.side_effect = float
            rows, limited = production.effective_scope(self.main, None, parent, self.doc["rework"]["scope"],
                                                       self.root / "c1.svp", False)
            self.assertTrue(limited)
            self.assertEqual(rows[0]["tracks"], ["主唱"])
            for name in ("钢琴", "静音", "另一句"):
                self.main["scope"][0]["tracks"] = [name]
                with self.assertRaisesRegex(ValueError, "人声轨范围"):
                    production.effective_scope(self.main, None, parent, self.doc["rework"]["scope"],
                                               self.root / "c1.svp", False)
        # A subsequent candidate is never the fallback for an unavailable original.
        old = dict(scope=parent["effective_scope"])
        with patch.object(production, "Project", side_effect=[ValueError("no roster"), saved]) as load:
            rows, limited = production.effective_scope(old, None, parent, None, self.root / "c1.svp", False)
            self.assertTrue(limited)
            self.assertEqual(rows[0]["tracks"], [])
            with self.assertRaisesRegex(ValueError, "人声轨范围"):
                production.effective_scope(cut_plan(), None, dict(effective_scope=rows), self.doc["rework"]["scope"],
                                           self.root / "c2.svp", False)
            load.assert_called_once_with(self.root / "c1.svp")

    def test_read_only_context_does_not_become_a_new_grant_or_block_the_same_reply(self):
        self.main["scope"][0]["tracks"] = ["回答"]
        self.doc["rework"]["scope"][0]["tracks"] = ["回答"]
        studio = read(EXAMPLE / "studio.json")
        studio.pop("mix_plan")
        studio.update(production="round2.json", cards={"word": studio["cards"]["P02"]})
        for part in studio["parts"]:
            part["phrases"] = ["word"]
        self.doc["studio"] = self.put("reply.studio.json", studio).name
        self.doc["comp"] = [dict(take="BASE", phrases=["word"], why="单独处理回答",
                                 key=self.view()["sources"]["BASE"]["key"])]
        self.perform("cut.json", self.main, "c2")
        self.put("checked.json", {"fixture": "reply"})
        self.doc["technical"] = dict(key=self.view()["review_key"], report="checked.json", summary="回答")
        self.doc["lock"] = dict(key=self.view()["lock_key"], version="c2", user_confirmation="模拟局部批准")
        locked = self.view()
        self.assertEqual(locked["effective_scope"][0]["tracks"], ["回答"])
        studio["production"] = "round3.json"
        self.put("again.studio.json", studio)
        scope = [dict(self.doc["rework"]["scope"][0], parent="word")]
        third = dict(title="再改回答", studio="again.studio.json", brief=self.doc["brief"], main="again.json",
                     projects={"c2": "c2.svp"}, rework={"from": "round2.json", "key": locked["approved_key"],
                                                        "scope": scope, "reason": "回答"})
        plan = dict(cut_plan(), initial_version="c2")
        plan["scope"][0]["tracks"] = ["回答"]
        self.assertEqual(self.view(third, plan, "round3.json")["effective_scope"][0]["tracks"], ["回答"])
        plan["scope"][0]["tracks"] = scope[0]["tracks"] = ["主唱"]
        with self.assertRaisesRegex(ValueError, "人声轨范围"):
            self.view(third, plan, "round3.json")

    def test_next_group_uses_current_version_and_future_action_waits_for_its_own_base(self):
        self.legacy("P02")
        self.doc["comp"] = [dict(take="BASE", phrases=["P02"], why="接着做", key=self.view()["sources"]["BASE"]["key"])]
        self.perform("cut.json", self.main, "c2")
        del self.main["version"], self.main["reopened"], self.main["phrases"]["P02"]["result"]
        gestures = self.main["phrases"]["P02"]["gestures"]
        gestures.extend(dict(control="paramLoudness", group=f"主唱/{g}@0", aim="字腹") for g in ("now", "later"))
        def saved(path):
            return placement(("主唱", "now" if path.stem == "c2" else "old", [5]))
        with patch.object(production, "Project", side_effect=saved):
            state = self.view()
            self.assertEqual(state["current_version"], "c2")
            self.assertEqual([x["group"] for x in state["pending_groups"]], ["主唱/later@0"])
            gestures[-2]["group"] = "主唱/old@0"
            with self.assertRaisesRegex(ValueError, "唯一"):
                self.view()

    def test_legacy_phrase_cannot_introduce_a_new_singer_or_promote_a_studio(self):
        self.legacy("P01")
        self.assertEqual(self.view()["effective_scope"][0]["tracks"], ["主唱"])
        self.group_trial("P01", "回答/group@0")
        with self.assertRaisesRegex(ValueError, "轨道"):
            self.view()
        sheet = read(EXAMPLE / "studio.json")
        sheet.pop("mix_plan")
        sheet.update(production="round2.json", cards={"P01": sheet["cards"]["P02"]},
                     parts=[dict(sheet["parts"][1], role="lead", phrases=["P01"])])
        self.doc["studio"] = "late.json"
        self.put("late.json", sheet)
        with self.assertRaisesRegex(ValueError, "工作室声部"):
            self.view()
        self.cli(self.root / "round2.json", "--production", "--check-edit", error="工作室声部")
        # Reading the old sheet cannot re-enable the conflicting singer.
        replay = self.cli(self.root / "round2.json", "--production", "--history")
        self.assertEqual(replay["effective_scope"][0]["tracks"], [])
        self.assertTrue(replay["history"])

        # Retaining both phrase IDs but dropping the second singer narrows the scope too.
        self.main = dict(read(EXAMPLE / "performance.json"), initial_version="c1")
        self.doc["rework"]["scope"] = ["P01", "P02"]
        late = read(EXAMPLE / "studio.json")
        late.pop("mix_plan")
        late.update(production="round2.json", parts=late["parts"][:1])
        self.put("late.json", late)
        self.assertEqual(self.view()["local_scope"][1]["tracks"], ["主唱"])

    def test_pending_ids_are_reserved_across_ancestor_projects_and_takes(self):
        self.legacy("P01")
        self.group_trial("P01", "主唱/g@0", "s1")
        with self.assertRaisesRegex(ValueError, "复用旧轮"):
            self.view()
        self.put("planned.json", self.main)
        self.legacy("P01")
        self.doc["takes"] = [dict(id="trial", intent="局部", performance="planned.json")]
        with self.assertRaisesRegex(ValueError, "复用旧轮"):
            self.view()

    def test_group_coverage_includes_every_use_of_a_shared_uuid(self):
        # Real Project placement and tempo methods, with no host or on-disk SVP creation.
        project = Project.__new__(Project)
        project.clock = ProjectClock.from_doc(dict(quarter=QUARTER, tempo=[dict(position=0, bpm=60)]))
        group = {"notes": [dict(onset=0, duration=QUARTER)]}
        project.library = {"group": group}
        project.tracks = {name: dict(name=name, mainRef={"isInstrumental": False}, mainGroup={"notes": []},
                                     mixer=dict(solo=False, mute=False), groups=[]) for name in ("主唱", "回答")}
        project.data = {"tracks": list(project.tracks.values())}
        slot = dict(groupID="group", blickOffset=2*QUARTER)
        refs = project.tracks["主唱"]["groups"]
        refs.append(slot)
        selector = f"主唱/group@{2*QUARTER}"
        self.legacy("P01")
        self.group_trial("P01", selector)
        with patch.object(production, "Project", return_value=project):
            allowed = self.view()["local_scope"]
            refs.append(dict(slot))
            with self.assertRaisesRegex(ValueError, "唯一"):
                self.view()
            refs[-1] = dict(slot, blickOffset=5*QUARTER)
            with self.assertRaisesRegex(ValueError, "超出"):
                self.view()
            refs.pop()
            group["notes"].append(dict(onset=QUARTER, duration=QUARTER+1))
            with self.assertRaisesRegex(ValueError, "超出"):
                self.view()
            group["notes"].pop()
            project.tracks["回答"]["groups"].append(dict(slot))
            with self.assertRaisesRegex(ValueError, "轨道"):
                self.view()
            production.check_group_scope(project, selector, [dict(allowed[0], tracks=["主唱", "回答"])])
            with self.assertRaisesRegex(ValueError, "非主组"):
                production.check_group_scope(project, "主唱/main@0", allowed)

    def test_post_cannot_promote_a_local_lock(self):
        # No actual audio needed here. Use an otherwise verified rough report.
        vocal = dict(self.parent, local_scope=self.doc["rework"]["scope"])
        plan = read(EXAMPLE / "studio.json")
        files = {name: dict(path=name, frames=480000, peakDb=-10, audioSha256=name) for name in ("主唱", "钢琴", "mix")}
        plan["parts"] = [dict(plan["parts"][0], phrases=["word"])]
        batch = dict(source="test.json", files=files, mixMinusStems={"peakDb": -70},
                     parts=plan["parts"], scope=self.main["scope"], cues=self.main["cues"])
        windows = [dict(phrase="word", window=row["window"], active=["主唱"],
                        levels=dict(lead={}, allVocals={}, mix={})) for row in batch["scope"] + batch["cues"]]
        self.put("rough.json", dict(batch=batch, windows=windows, warnings=[]))
        plan["rough"] = dict(report="rough.json", review="合成示例", feedback=[],
                             printing={n: dict(kind="unknown", basis="测试") for n in ("主唱", "钢琴")})
        state = dict(vocal=vocal, mix_plan=plan["mix_plan"])
        with patch.object(studio_post, "batch", return_value=batch):
            studio_post.handoff(self.root, plan, self.main, state, RoundFiles())
            self.assertNotIn("handoff_key", state)
            plan["post"] = {"mixes": []}
            with self.assertRaisesRegex(ValueError, "子窗"):
                studio_post.handoff(self.root, plan, self.main, state, RoundFiles())
            # Already recorded historical handoffs are replayable without returning operation keys.
            key = production.revision([vocal["approved_key"], plan["session"], plan["cards"], plan["rough"],
                                       production.digest(self.root / "rough.json"), state["mix_plan"]])
            plan["post"]["mixes"].append(dict(id="m1", source_key=key, file="archived.mix",
                                               changes="历史混音", feedback=[]))
            self.put("archived.mix", {"test": "marker"})
            asset = dict(audioSha256="original_mix", channels=2, frames=480000, sampleRate=48000)
            with patch.object(studio_post, "wav", return_value=asset):
                studio_post.handoff(self.root, plan, self.main, state, RoundFiles(history=True))
            public = production.history_view(state)
            self.assertEqual(public["stage"], "MIXING")
            self.assertTrue(public["history"])
            self.assertFalse(any(k.endswith("_key") for row in (public, public["vocal"]) for k in row))


class ReworkPolicy(ProductionFixture):
    def prepare(self, *, pitch=False, both=False):
        # A standalone approved source, without a studio roster or mandatory experimental pass.
        self.main.update(initial_version="c1", modes=["Soft"], frozen=["score", "pitch"] if pitch else ["score"])
        self.baseline()
        self.select("BASE", "P01", "P02")
        self.perform("performance.json", self.main, "c1", keep=True)
        self.put("technical.json", {"round": 1})
        self.doc["technical"] = dict(key=self.check()["review_key"], report="technical.json", summary="模拟确认")
        self.doc["lock"] = dict(key=self.check()["lock_key"], version="c1", user_confirmation="保留初版")
        approved = self.check()["approved_key"]
        self.main.pop("version")
        self.main.pop("reopened")
        selected = ["P01", "P02"] if both else ["P02"]
        if not both:
            self.main["scope"] = self.main["scope"][1:]
            self.main["sections"][0]["phrases"] = selected
            del self.main["phrases"]["P01"]
        self.doc = dict(title="返工", main="next.json", brief=self.doc["brief"], projects={"c1": "c1.svp"},
                        rework={"from": "production.json", "key": approved, "scope": selected, "reason": "试验"})

    def view(self, history=False):
        self.put("next.json", self.main)
        return production.production(self.put("round2.json", self.doc), records=RoundFiles(history=history))

    def test_new_candidate_cannot_supply_permissions_for_itself_or_its_successor(self):
        self.scored = True
        self.prepare()
        old = placement(("主唱", "g", [2, 5]))
        new = placement(("主唱", "g", [2, 5]), ("新声部", "h", [5]))
        with patch.object(production, "Project", side_effect=lambda path: old if path.stem == "c1" else new):
            self.doc["comp"] = [dict(take="BASE", phrases=["P02"], why="继续",
                                     key=self.view()["sources"]["BASE"]["key"])]
            self.perform("next.json", self.main, "c2")
            pending = deepcopy(self.main)
            row = self.main["phrases"]["P02"]
            del row["result"], self.main["version"], self.main["reopened"]
            row["gestures"].append(dict(control="paramLoudness", group="新声部/h@0", aim="拒绝新声部",
                                        baseline="c2", candidate="c3"))
            with self.assertRaisesRegex(ValueError, "轨道"):
                self.view()
            self.main = pending
            self.put("technical2.json", {"round": 2})
            self.doc["technical"] = dict(key=self.view()["review_key"], report="technical2.json", summary="局部")
            self.doc["lock"] = dict(key=self.view()["lock_key"], version="c2", user_confirmation="模拟局部")
            second = self.view()
            self.assertEqual(second["effective_scope"][0]["tracks"], ["主唱"])
            next_plan = dict(cut_plan(), initial_version="c2", modes=["Soft"])
            next_plan["scope"][0]["tracks"] = ["新声部"]
            self.put("third.json", next_plan)
            third = dict(title="第三轮", main="third.json", brief=self.doc["brief"], projects={"c2": "c2.svp"},
                         rework={"from": "round2.json", "key": second["approved_key"], "reason": "局部",
                                 "scope": [dict(next_plan["scope"][0], parent="P02")]})
            with self.assertRaisesRegex(ValueError, "人声轨范围"):
                production.production(self.put("round3.json", third))

    def test_legacy_mode_is_only_replayable_on_a_rework_or_take(self):
        self.prepare(pitch=True)
        legacy = deepcopy(self.main)
        legacy["sections"][0]["modes"] = ["Soft"]
        row = legacy["phrases"]["P02"]
        del row["result"]
        row["decisions"]["dur"] = row["decisions"].pop("leftOffset")
        row["decisions"]["voice"]["action"] = "test"
        row["gestures"] = [dict(control="vocalMode", mode="Soft", group="主唱/g@0", aim="旧动作",
                                baseline="c1", candidate="c2")]
        with patch.object(production, "Project", return_value=placement(("主唱", "g", [5]))):
            original, self.main = self.main, legacy
            with self.assertRaisesRegex(ValueError, "旧 dur"):
                self.view()
            self.assertEqual(self.view(history=True)["legacy_records"], ["P02"])
            self.main = original
            self.put("take.json", legacy)
            self.doc["takes"] = [dict(id="old", intent="试唱", performance="take.json")]
            with self.assertRaisesRegex(ValueError, "旧 dur"):
                self.view()
            self.assertEqual(self.view(history=True)["sources"]["old"]["legacy_records"], ["P02"])

    def test_a_mode_cannot_cover_an_unplanned_or_blocked_phrase(self):
        self.prepare(both=True)
        first = self.main["sections"][0]
        first.update(phrases=["P01"], pilot=None)
        self.main["sections"].append(dict(first, id="C2", phrases=["P02"], pilot="P02", modes=["Soft"]))
        row = self.main["phrases"]["P02"]
        del row["result"]
        row["decisions"]["voice"]["action"] = "test"
        row["gestures"] = [dict(control="vocalModeParams", mode="Soft", group="主唱/g@0", axis="timbre",
                                aim="只试第二句", baseline="c1", candidate="c2")]
        with patch.object(production, "Project", return_value=placement(("主唱", "g", [2, 5]))):
            with self.assertRaisesRegex(ValueError, "P01"):
                self.view()
            self.main["sections"] = [dict(first, phrases=["P01", "P02"], pilot="P02", modes=["Soft"])]
            with self.assertRaisesRegex(ValueError, "P01"):
                self.view()
        with patch.object(production, "Project", return_value=placement(("主唱", "g", [5]))):
            self.assertEqual(self.view()["stage"], "DIRECTED")
        first_row = self.main["phrases"]["P01"]
        del first_row["result"]
        first_row["decisions"]["voice"]["action"] = "test"
        first_row["gestures"].append(dict(control="vocalMode_Soft", aim="同意试唱"))
        with patch.object(production, "Project", return_value=placement(("主唱", "g", [2, 5]))):
            self.assertEqual(self.view()["stage"], "DIRECTED")


class TrialFreeze(unittest.TestCase):
    def setUp(self):
        self.plan = cut_plan()
        self.first = dict(baseline="c1", candidate="c2", control="loudness", aim="托住字腹",
                          trial_frozen=["pitch"])
        keep = dict(action="keep", why="字头无需调整")
        self.plan["phrases"]["word"] = dict(
            intent="轻起", reference="无参考", gestures=[self.first],
            decisions=dict(entry="松", stress="字腹", exit="收", listen_for="回答",
                           voice=dict(action="blocked", why="无模式"), leftOffset=keep, strength=keep))

    def test_temporary_freeze_participates_in_trial_not_in_next_action(self):
        key = performance.review(self.plan)["trials"]["word"]
        self.assertEqual(performance.pending_freeze(self.plan, "word"), {"pitch"})
        self.first.update(choice="B", evidence=dict(trial=key, measured=dict(report="test", summary="模拟结果")))
        second = dict(baseline="c2", candidate="c3", control="pitchDelta", aim="试收尾", trial_frozen=["dB"])
        self.plan["phrases"]["word"]["gestures"].append(second)
        self.assertTrue(performance.review(self.plan)["trials"]["word"])
        self.assertEqual(performance.pending_freeze(self.plan, "word"), {"dB"})
        self.assertEqual(self.plan["frozen"], ["score"])
        self.plan["scope"][0]["tracks"] = ["回答"]
        with self.assertRaisesRegex(ValueError, "证据不符"):
            performance.review(self.plan)
        self.plan["scope"][0]["tracks"] = ["主唱"]
        del self.first["trial_frozen"]
        with self.assertRaisesRegex(ValueError, "证据不符"):
            performance.review(self.plan)

    def test_unscoped_legacy_mode_is_readable_but_never_takes_new_permissions(self):
        row = self.plan["phrases"]["word"]["decisions"]
        row["dur"] = row.pop("leftOffset")
        row["voice"]["action"] = "test"
        self.plan["modes"] = self.plan["sections"][0]["modes"] = ["Soft"]
        self.first.update(control="vocalMode", mode="Soft", group="主唱/g@0")
        with self.assertRaisesRegex(ValueError, "旧 dur"):
            performance.review(self.plan)
        del self.plan["scope"][0]["tracks"]
        with self.assertRaisesRegex(ValueError, "旧 dur"):
            performance.review(self.plan)
        del self.first["trial_frozen"]
        valid = performance.review(self.plan)
        self.assertEqual(valid["legacy_records"], ["word"])
        self.assertIn("word", valid["trials"])
        self.plan["scope"][0]["tracks"] = ["主唱"]
        with self.assertRaisesRegex(ValueError, "旧 dur"):
            performance.review(self.plan)

    def test_aliases_modes_and_persistent_controls_remain_protected(self):
        for value in (None, [], ["dB"], ["all"], ["paramLoudness"], ["pitch", "pitch"], ["unknown"]):
            self.first["trial_frozen"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                performance.review(self.plan)
        self.first["trial_frozen"] = ["pitch"]
        self.plan["frozen"].append("dB")
        with self.assertRaisesRegex(ValueError, "冻结"):
            performance.review(self.plan)
        self.plan["modes"] = self.plan["sections"][0]["modes"] = ["Soft"]
        self.plan["phrases"]["word"]["decisions"]["strength"] = dict(action="blocked", why="dB 冻结")
        self.plan["phrases"]["word"]["decisions"]["voice"]["action"] = "test"
        self.first.update(control="vocalMode_Soft", trial_frozen=["voice"])
        with self.assertRaisesRegex(ValueError, "冻结"):
            performance.review(self.plan)
        self.first.update(control="vocalModeParams", mode="Soft", group="回答/group@0",
                          axis="timbre", trial_frozen=["pitch"])
        with self.assertRaisesRegex(ValueError, "轨道"):
            performance.review(self.plan)
        self.first["group"] = "主唱/group@0"
        self.assertTrue(performance.review(self.plan)["trials"])
        self.first["axis"] = "all"
        with self.assertRaisesRegex(ValueError, "冻结音高"):
            performance.review(self.plan)
