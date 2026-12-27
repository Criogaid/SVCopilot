"""The producer CLI is read-only and reuses real performance validation, without SV2."""

import json
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from tools.tests.project_fixtures import Q, note, project, track, write_project

ROOT = Path(__file__).resolve().parents[2]
TUNING = ROOT / ".agents/skills/sv-vocal-tuning"
EXAMPLE = ROOT / "tools/examples/production"


class ProductionFixture(unittest.TestCase):
    scored = False

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.doc = json.loads((EXAMPLE / "production.json").read_text(encoding="utf-8"))
        self.doc.pop("studio")  # Standalone vocal rounds need no workspace record.
        self.main = json.loads((EXAMPLE / "performance.json").read_text(encoding="utf-8"))

    def put(self, name, doc):
        path = self.root / name
        path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        return path

    def cli(self, path, *flags, error=None):
        run = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", TUNING / "scripts/review.py", *flags, path],
            cwd=self.root, capture_output=True, encoding="utf-8",
        )
        if error:
            self.assertEqual(run.returncode, 2, run.stderr)
            self.assertIn(error, run.stderr)
            return
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def check(self, error=None):
        return self.cli(self.put("production.json", self.doc), "--production", error=error)

    def project(self, version):
        name = version + ".svp"
        self.doc.setdefault("projects", {})[version] = name
        if not self.scored or version not in ("c1", "c2", "fresh", "c3"):
            # Historical opaque identity markers. Never a valid new scoped edit.
            (self.root / name).write_bytes(b"TEST MARKER " + version.encode())
            return
        data = project(*(track(t, note(t + "1", 5), note(t + "2", 10)) for t in ("主唱", "回答")))
        if version != "c1":
            grant = self.doc["rework"]["scope"][0]
            voice = grant["tracks"][0] if isinstance(grant, dict) else "主唱"
            group = next(t["mainGroup"] for t in data["tracks"] if t["name"] == voice)
            points = [10*Q, 0, 10*Q+Q//4, 22 if version == "c3" else 15, 10*Q+Q//2, 0]
            group["parameters"] = {"pitchDelta": dict(mode="linear", points=points)}
        write_project(self.root / name, data)

    def baseline(self):
        self.put(self.doc["main"], self.main)
        self.project(self.main["initial_version"])

    def take(self, name, intent="收尾松开"):
        record = deepcopy(self.main)
        record["scope"] = record["scope"][1:]
        record["sections"][0]["phrases"] = ["P02"]
        record["sections"][0]["intent"] = intent
        filename = name + ".json"
        self.doc.setdefault("takes", []).append({"id": name, "intent": intent, "performance": filename})
        self.put(filename, record)
        return record

    def perform(self, filename, plan, version, *, windows=None, keep=False):
        """Use real trial and mix keys; no fabricated listening credits."""
        choice = {"action": "keep", "why": "保护原有落点"}
        for entry in plan["scope"]:
            plan["phrases"][entry["id"]] = {
                "intent": "留住余气", "reference": "无参考",
                "decisions": {"entry": "轻", "stress": "元音", "exit": "留白", "listen_for": "回答",
                              "voice": {"action": "blocked", "why": "本例无可用声线模式"},
                              "leftOffset": choice, "strength": choice},
                "gestures": [], "result": "保持原有气口",
            }
        report = version + ".txt"
        (self.root / report).write_text("test: " + version, encoding="utf-8")
        measured = {"report": report, "summary": "虚构技术用例"}
        pid = plan["peak"]
        if not keep:
            self.project(version)
            row = plan["phrases"][pid]
            del row["result"]
            gesture = {"baseline": plan["initial_version"], "candidate": version,
                       "control": "pitchDelta", "aim": "收尾是否留白"}
            row["gestures"].append(gesture)
            key = self.cli(self.put(filename, plan))["trials"][pid]
            gesture.update(choice="B", evidence={"trial": key, "measured": measured})
            row["result"] = "采用新收尾"
        plan["version"] = version
        key = self.cli(self.put(filename, plan))["mix_key"]
        if windows is None:
            windows = [[1, 8]]
        plan["reopened"] = {"version": version, "mix": [
            {"key": key, "window": window, "measured": measured} for window in windows
        ]}
        self.put(filename, plan)

    def select(self, source, *phrases):
        key = self.check()["sources"][source]["key"]
        self.doc.setdefault("comp", []).append(
            {"take": source, "key": key, "phrases": list(phrases), "why": "给回答留足位置"}
        )

    def comp(self):
        self.baseline()
        self.perform("soft.json", self.take("soft"), "s1")
        self.select("BASE", "P01")
        self.select("soft", "P02")

    def edited(self):
        self.comp()
        self.perform(self.doc["main"], self.main, "c1")
        result = self.check()
        self.assertEqual(result["stage"], "COMPED")
        self.put("review.json", {"example": "虚构整合复核"})
        self.doc["technical"] = {"key": result["review_key"], "report": "review.json",
                                 "summary": "本例含两句、接缝和回答；演绎待确认"}

    def locked(self):
        self.edited()
        self.doc["lock"] = {"version": "c1", "key": self.check()["lock_key"],
                            "user_confirmation": "模拟确认：本轮 c1 人声定稿"}
        locked = self.check()
        self.assertEqual(locked["stage"], "VOCAL_LOCK")
        return locked


class ProductionTests(ProductionFixture):
    def test_original_contract(self):
        result = self.cli(TUNING / "references/example.json")
        self.assertEqual((result["current_version"], result["next"]), ("r00", "P01"))
        self.assertNotIn("stage", result)

    def test_draft_and_directed_are_read_only(self):
        path = self.put("草案.json", {"title": "第一遍"})
        before = path.read_bytes()
        self.assertEqual(self.cli(path, "--production")["stage"], "DRAFT")
        result = self.cli(EXAMPLE / "production.json", "--production")
        self.assertEqual(result["stage"], "DIRECTED")
        self.assertEqual(result["direction"]["peak"], "P02")
        self.assertEqual(result["direction"]["pilots"][0]["phrase"], "P02")
        self.assertEqual(result["direction"]["protect"], self.doc["brief"]["protect"])
        self.assertEqual(list(self.root.iterdir()), [path])
        self.assertEqual(path.read_bytes(), before)

    def test_no_path_escape_or_manual_stage(self):
        self.doc["main"] = str(EXAMPLE / "performance.json")
        self.check("越出制作目录")
        self.doc["stage"] = "VOCAL_LOCK"
        self.check("需要字段")

    def test_independent_local_takes_and_main(self):
        self.baseline()
        self.perform("soft.json", self.take("soft"), "s1")
        self.perform("firm.json", self.take("firm", "站稳再收"), "f1")
        result = self.check()
        self.assertEqual(result["stage"], "TAKES")
        self.assertEqual(result["current_version"], "r00")
        self.assertEqual(result["sources"]["firm"]["version"], "f1")
        self.assertEqual(result["sources"]["soft"]["unheard"], ["P02"])
        self.select("BASE", "P01")
        self.assertEqual(self.check()["unselected"], ["P02"])
        self.select("soft", "P02")
        result = self.check()
        self.assertEqual(result["stage"], "COMPED")
        self.assertFalse(result["measurement_coverage"]["complete"])

    def test_shared_base_not_shared_candidates_or_files(self):
        self.baseline()
        self.perform("first.json", self.take("first"), "s1")
        other = self.take("second", "站稳")
        other["initial_version"] = "s1"
        self.put("second.json", other)
        self.check("共同基线")
        other["initial_version"] = "r00"
        self.perform("second.json", other, "s1")
        self.check("跨链复用候选")
        self.doc["projects"]["s1"] = "r00.svp"
        self.check("同一工程文件")

    def test_take_cannot_expand_permissions_or_change_windows(self):
        self.baseline()
        take = self.take("local")
        for key, value, error in [
            ("scope", [{"id": "P02", "window": [4.1, 7]}], "工程秒不符"),
            ("frozen", [], "冻结项"), ("score_edits", ["timing"], "谱面权限"),
        ]:
            self.put("local.json", {**take, key: value})
            self.check(error)

    def test_take_copy_and_reused_measurements_are_not_independent(self):
        self.baseline()
        self.perform("soft.json", self.take("soft"), "s1")
        self.perform("firm.json", self.take("firm", "站稳"), "f1")
        copied = self.root / "f1.svp"
        copied.write_bytes((self.root / "s1.svp").read_bytes())
        self.check("候选内容相同")
        self.project("f1")
        (self.root / "f1.txt").write_bytes((self.root / "s1.txt").read_bytes())
        self.check("复用同一份实测报告")

    def test_rejected_candidate_cannot_be_another_take(self):
        self.baseline()
        plan = self.take("soft")
        self.perform("soft.json", plan, "s1")
        plan.pop("version")
        plan.pop("reopened")
        plan["phrases"]["P02"]["gestures"][0]["choice"] = "A"
        self.put("soft.json", plan)
        self.perform("firm.json", self.take("firm", "站稳"), "f1")
        (self.root / "f1.svp").write_bytes((self.root / "s1.svp").read_bytes())
        self.check("候选内容相同")

    def test_replaced_intermediate_candidate_invalidates_selection(self):
        self.baseline()
        plan = self.take("soft")
        self.perform("soft.json", plan, "s1")
        plan.pop("version")
        plan.pop("reopened")
        row = plan["phrases"]["P02"]
        row.pop("result")
        step = {"control": "pitchDelta", "aim": "收尾回稳", "baseline": "s1", "candidate": "s2"}
        row["gestures"].append(step)
        self.project("s2")
        key = self.cli(self.put("soft.json", plan))["trials"]["P02"]
        measured = {"report": "s2.txt", "summary": "第二次虚构技术复核"}
        (self.root / "s2.txt").write_text("test: s2", encoding="utf-8")
        step.update(choice="B", evidence={"trial": key, "measured": measured})
        row["result"] = "采用第二版"
        plan["version"] = "s2"
        key = self.cli(self.put("soft.json", plan))["mix_key"]
        plan["reopened"] = {"version": "s2", "mix": [{"window": [1, 8], "key": key, "measured": measured}]}
        self.put("soft.json", plan)
        self.select("BASE", "P01")
        self.select("soft", "P02")
        self.assertEqual(self.check()["stage"], "COMPED")
        (self.root / "s1.svp").write_bytes(b"replacement of intermediate test marker")
        self.check("来源有变化")

    def test_third_round_cannot_revive_first_round_asset(self):
        self.scored = True
        approved = self.locked()["approved_key"]
        self.put("round1.json", self.doc)
        for n in (2, 3):
            base = f"c{n-1}"
            self.main.update(initial_version=base, phrases={})
            self.main.pop("version")
            self.main.pop("reopened")
            self.doc = {"title": f"返工 {n}", "brief": self.doc["brief"], "main": f"main{n}.json",
                        "projects": {base: base + ".svp"},
                        "rework": {"from": f"round{n-1}.json", "key": approved,
                                   "reason": "重唱两句", "scope": ["P01", "P02"]}}
            self.put(self.doc["main"], self.main)
            if n == 2:
                self.select("BASE", "P01", "P02")
                self.perform("main2.json", self.main, "c2")
                self.put("second-report.json", {"round": 2})
                self.doc["technical"] = {"key": self.check()["review_key"], "report": "second-report.json",
                                         "summary": "模拟第二轮"}
                self.doc["lock"] = {"key": self.check()["lock_key"], "version": "c2",
                                    "user_confirmation": "模拟确认"}
                approved = self.check()["approved_key"]
                self.put("round2.json", self.doc)
        self.assertEqual(self.check()["stage"], "DIRECTED")
        self.doc["projects"]["new"] = "s1.svp"
        self.check("复用旧轮其他版本")
        self.doc["projects"].pop("new")
        self.select("BASE", "P01", "P02")
        self.perform(self.doc["main"], self.main, "c3")
        (self.root / "c3.txt").write_bytes((self.root / "s1.txt").read_bytes())
        self.check("新的演唱记录和报告")

    def test_unfinished_take_and_stale_selections(self):
        self.baseline()
        self.take("hold")
        self.select("hold", "P02")
        self.check("未完成独立复核")
        self.doc.pop("comp")
        self.doc.pop("takes")
        self.comp()
        self.doc["comp"][1]["phrases"] = ["P01"]
        self.check("不含乐句")
        self.doc["comp"][1] = self.doc["comp"][0]
        self.check("重复选段")
        self.doc["comp"].pop()
        self.select("soft", "P02")
        (self.root / "s1.svp").write_bytes(b"other marker")
        self.check("来源有变化")

    def test_cannot_comp_across_unauthorized_gap(self):
        self.main["scope"][1]["separate"] = True
        self.main["cues"].extend([
            {"phrase": "P01", "window": [3.9, 4.1], "listen_for": "收"},
            {"phrase": "P02", "window": [4.1, 4.4], "listen_for": "起"},
        ])
        self.baseline()
        self.select("BASE", "P01", "P02")
        self.check("不能跨过")

    def test_whole_sentences_do_not_cover_a_join(self):
        self.comp()
        self.perform(self.doc["main"], self.main, "c1", windows=[[1, 4], [4.2, 8]])
        state = self.check()
        self.assertNotIn("review_key", state)
        self.assertEqual(state["measurement_coverage"]["missing"], [])
        self.assertEqual(state["measurement_coverage"]["joins"][0][:2], ["P01", "P02"])
        self.doc["lock"] = {}
        self.check("接缝实测尚未覆盖")

    def test_picking_a_take_cannot_promote_the_unchanged_base(self):
        self.comp()
        self.perform(self.doc["main"], self.main, "r00", keep=True)
        self.check("整合工程仍为基线")

    def test_keep_the_baseline_requires_explicit_complete_selection(self):
        self.baseline()
        self.select("BASE", "P01", "P02")
        self.perform(self.doc["main"], self.main, "r00", keep=True)
        state = self.check()
        self.assertIn("review_key", state)
        self.assertNotIn("lock_key", state)
        self.doc["comp"][0]["phrases"].pop()
        self.check("整合版的选段来源")

    def test_measurement_is_not_approval_or_listening(self):
        self.edited()
        result = self.check()
        self.assertTrue(result["measurement_coverage"]["complete"])
        self.assertEqual(result["stage"], "EDITED")
        self.assertEqual(result["unheard"], ["P01", "P02"])
        key = result["lock_key"]
        self.doc["lock"] = {"key": key, "version": "s1", "user_confirmation": "确认的是试唱"}
        self.check("定稿确认与当前版本")
        self.doc["lock"]["version"] = "c1"
        self.doc["lock"]["user_confirmation"] = " "
        self.check("非空文本")
        self.doc.pop("technical")
        self.check("跳过技术复核")

    def test_locked_preflight_and_stale_approvals(self):
        self.locked()
        path = self.root / "production.json"
        before = path.read_bytes()
        self.cli(path, "--production", "--check-edit", error="VOCAL_LOCK")
        state = self.cli(path, "--production")
        self.assertEqual(state["unheard"], ["P01", "P02"])
        self.assertIn("P02", state["measured_trials"])
        self.assertEqual(path.read_bytes(), before)
        for filename, error in [("review.json", "定稿确认"), ("c1.svp", "重新技术复核"),
                                ("c1.txt", "重新技术复核"), ("s1.txt", "来源有变化")]:
            asset = self.root / filename
            original = asset.read_bytes()
            asset.write_bytes(b"modified test marker")
            self.cli(path, "--production", "--check-edit", error=error)
            asset.write_bytes(original)
        self.doc["comp"][0]["why"] = "重新解释"
        self.check("重新技术复核")
        self.doc.pop("comp")
        self.check("选段未完成")

    def test_rework_preserves_previous_lock_and_restricts_scope(self):
        approved = self.locked()["approved_key"]
        old = self.root / "production.json"
        original = old.read_bytes()
        rework = {"from": old.name, "key": approved, "reason": "只重唱挽留", "scope": ["P02"]}
        new = {"title": "第二轮", "brief": self.doc["brief"], "main": "round2.json",
               "projects": {"c1": "c1.svp"}, "rework": rework}
        plan = json.loads((self.root / "soft.json").read_text(encoding="utf-8"))
        plan.pop("version")
        plan.pop("reopened")
        plan.update(initial_version="c1", phrases={})
        self.put("round2.json", plan)
        path = self.put("production.r02.json", new)
        state = self.cli(path, "--production", "--check-edit")
        self.assertEqual((state["stage"], state["current_version"]), ("DIRECTED", "c1"))
        self.assertNotIn("lock_key", state)
        for k, value, error in [("from", path.name, "不得循环"), ("scope", ["P01"], "获准返工范围"),
                                ("key", "invalid", "指定定稿"), ("reason", "", "非空文本")]:
            invalid = {**new, "rework": {**rework, k: value}}
            self.cli(self.put(path.name, invalid), "--production", "--check-edit", error=error)
        new["projects"]["alias"] = "s1.svp"
        self.cli(self.put(path.name, new), "--production", "--check-edit", error="复用旧轮其他版本")
        self.assertEqual(old.read_bytes(), original)
        self.assertEqual(self.cli(old, "--production")["stage"], "VOCAL_LOCK")
