"""Same synthetic round through the CLI, production review and read-only design."""

from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from tools import performance, production, vocal_design
from tools.json_records import read
from tools.tests.test_production import EXAMPLE, TUNING, ProductionFixture


class ReviewMatrix(ProductionFixture):
    def design(self, version, *, source="production", **kwargs):
        job = {source: source + ".json", "phrase": "P02", "version": version, **kwargs}
        blocks = []
        window, info = vocal_design.context(self.root, job, blocks)
        self.assertEqual(window, [4.2, 7])
        return info, "；".join(blocks)

    def test_selected_main_without_comp_or_projects_is_not_a_current_version(self):
        self.baseline()
        self.perform(self.doc["main"], self.main, "c1")
        for projects, reason in ((self.doc["projects"], "选段还未完成"), (None, "主记录已有选定版")):
            doc = {**self.doc, "projects": projects}
            if projects is None:
                del doc["projects"]
            path = self.put("production.json", doc)
            self.cli(path, "--production", error=reason)
            self.cli(path, "--production", "--check-edit", error=reason)
            info, blocked = self.design("c1", locked=False)
            self.assertIn(reason, blocked)
            self.assertNotIn("currentVersion", info)

    def test_rejected_trial_also_needs_a_registered_project(self):
        self.baseline()
        self.perform(self.doc["main"], self.main, "c1")
        self.main.pop("version")
        self.main.pop("reopened")
        self.main["phrases"]["P02"]["gestures"][0]["choice"] = "A"
        self.put(self.doc["main"], self.main)
        self.doc.pop("projects")
        self.check("试唱取舍")
        self.assertIn("试唱取舍", self.design("r00")[1])

    def test_standalone_design_checks_measurement_files_without_changing_trial_keys(self):
        self.comp()
        self.perform(self.doc["main"], self.main, "c1")
        before = performance.review(self.main)
        first, problem = self.design("c1", source="performance")
        self.assertFalse(problem)
        self.assertTrue(first["measurement_coverage"]["complete"])
        self.assertEqual(first["unheard"], ["P01", "P02"])
        self.assertFalse(before["complete"])
        self.assertNotIn("vocalApproved", first)
        (self.root / "c1.txt").write_bytes(b"new measurements")
        second, _ = self.design("c1", source="performance")
        self.assertNotEqual(first["recordKey"], second["recordKey"])
        (self.root / "c1.txt").unlink()
        self.assertIn("不存在", self.design("c1", source="performance")[1])
        self.assertEqual(before, performance.review(self.main))

    def test_one_read_of_each_record_per_studio_design_and_no_skill_loader(self):
        self.doc["studio"] = "studio.json"
        self.put("studio.json", read(EXAMPLE / "studio.json"))
        self.baseline()
        self.check()
        # Count actual file opens, including any reader outside the shared round.
        with (patch.object(Path, "open", autospec=True, side_effect=Path.open) as opened,
              patch("runpy.run_path", side_effect=AssertionError("not a module import"))):
            info, blocked = self.design("r00", source="studio")
        self.assertEqual(info["studioStage"], "DIRECTED")
        self.assertFalse(blocked)
        self.assertCountEqual([c.args[0].name for c in opened.call_args_list],
                              ["production.json", "performance.json", "studio.json", "r00.svp"])

    def test_selected_take_is_not_the_main_version(self):
        self.comp()
        self.assertEqual(self.check()["stage"], "COMPED")
        main, blocked = self.design("s1")
        self.assertIn("r00", blocked)
        self.assertEqual(main["currentVersion"], "r00")
        selected, blocked = self.design("s1", take="soft", frozen=["pitchDelta"])
        self.assertFalse(blocked)
        self.assertEqual(selected["currentVersion"], "s1")
        self.assertEqual(selected["frozen"], ["pitchDelta", "score"])
        self.assertIn("s1", self.design("r00", take="soft")[1])
        for kwargs in ({"take": "missing"}, {"take": "soft", "phrase": "P01"}):
            with self.subTest(**kwargs), self.assertRaises(ValueError):
                self.design("s1", **kwargs)

    def test_technical_is_not_approval_and_source_replacement_invalidates_all_views(self):
        self.edited()
        state = self.check()
        self.assertIn("lock_key", state)
        self.assertNotIn("approved_key", state)
        info, blocked = self.design("c1")
        self.assertFalse(blocked)
        self.assertEqual(info["vocalStage"], "EDITED")
        self.assertFalse(info["vocalApproved"])
        self.assertEqual(info["unheard"], ["P01", "P02"])
        for file, reason in (("s1.txt", "来源有变化"), ("c1.svp", "重新技术复核"), ("c1.txt", "重新技术复核")):
            with self.subTest(file=file):
                path = self.root / file
                original = path.read_bytes()
                path.write_bytes(b"changed marker")
                self.check(error=reason)
                self.assertIn(reason, self.design("c1", locked=False)[1])
                path.write_bytes(original)

    def test_legacy_keys_are_fixed_values_not_generated_by_the_new_reviewer(self):
        sample = self.cli(TUNING / "references/example.json")
        self.assertEqual(sample["trials"]["P01"], "2377af6dfaa7fcdc065e6534c36c0b46b056116e4e1b0c1904483977c5a8b7ff")
        self.edited()
        state = self.check()
        self.assertEqual(self.cli(self.root / self.doc["main"])["mix_key"],
                         "b0bfdcc3aea9683eed9a6d287a1ce321c91c6ec23b0ea564d17c8632541cbe01")
        self.assertEqual(state["sources"]["BASE"]["key"],
                         "7aec823be505a1859a02752cfefa76689a00875c9a2e69a35d26d1c0ba854092")
        self.assertEqual(state["sources"]["soft"]["key"],
                         "f449852dda6a05edb0477f13f8b1e697fa73df62cb3809281641b7db2d0f2bc3")
        self.assertEqual(state["review_key"], "b34b39f879c290204e05e10501d35e4849cffc884b94a1064cc5ae299683e676")
        self.assertEqual(state["lock_key"], "b635439523d58e485f0cb63319fec7c0646a50cd8ba81f574243d3faedde1352")

    def test_studio_design_checks_the_arrangement_and_never_unlocks_on_failure(self):
        self.doc["studio"] = "studio.json"
        doc = read(EXAMPLE / "studio.json")
        path = self.put("studio.json", doc)
        self.locked()
        result = self.cli(path, "--studio")
        self.assertEqual(result["stage"], "VOCAL_LOCK")
        before = {p: p.read_bytes() for p in self.root.iterdir()}
        info, blocked = self.design("c1", source="studio", locked=False)
        self.assertIn("VOCAL_LOCK", blocked)
        self.assertTrue(info["vocalApproved"])
        self.assertEqual(info["unheard"], ["P01", "P02"])
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.iterdir()})
        doc["cards"]["P02"]["cue"] += " changed"
        self.put("studio.json", doc)
        self.cli(path, "--studio", error="重新技术复核")
        for source in ("studio", "production"):
            info, blocked = self.design("c1", source=source, locked=False)
            self.assertIn("重新技术复核", blocked)
            self.assertNotIn("currentVersion", info)

    def test_design_binding_tracks_selected_files_even_before_technical(self):
        self.comp()
        self.perform(self.doc["main"], self.main, "c1")
        self.check()
        before, blocked = self.design("c1")
        self.assertFalse(blocked)
        (self.root / "c1.svp").write_bytes(b"changed marker")
        after, blocked = self.design("c1")
        self.assertFalse(blocked)
        self.assertNotEqual(before["recordKey"], after["recordKey"])

    def test_confirmation_bound_rework_is_not_a_permission_to_edit_the_original(self):
        self.locked()
        approved = self.check()
        self.assertNotEqual(approved["lock_key"], approved["approved_key"])
        base = deepcopy(self.main)
        for name in ("version", "reopened"):
            base.pop(name)
        base.update(initial_version="c1", phrases={})
        self.put("next.json", base)
        new = {"title": "r2", "brief": self.doc["brief"], "main": "next.json", "projects": {"c1": "c1.svp"},
               "rework": {"from": "production.json", "key": approved["approved_key"],
                          "reason": "test: both phrases", "scope": ["P01", "P02"]}}
        task = self.put("r2.json", new)
        self.assertEqual(self.cli(task, "--production", "--check-edit")["stage"], "DIRECTED")
        self.assertIn("VOCAL_LOCK", self.design("c1", take="soft")[1])
        self.doc["lock"]["user_confirmation"] += " revised"
        changed = self.check()
        self.assertEqual(approved["lock_key"], changed["lock_key"])
        self.assertNotEqual(approved["approved_key"], changed["approved_key"])
        self.cli(task, "--production", "--check-edit", error="指定定稿")
        new["rework"]["key"] = approved["lock_key"]
        task = self.put("r2.json", new)
        self.cli(task, "--production", "--check-edit", error="--history")
        self.cli(task, "--production", "--history", "--check-edit", error="不能用于")
        replay = self.cli(task, "--production", "--history")
        self.assertEqual(replay["stage"], "DIRECTED")
        self.assertTrue(replay["history"])
        self.assertIsNone(replay["sources"]["BASE"]["key"])
        with self.assertRaisesRegex(ValueError, "历史回放"):
            production.check_edit(replay)
        new["rework"]["scope"] = ["P01"]
        self.cli(self.put("r2.json", new), "--production", "--history", error="获准返工范围")

    def test_blind_pack_cannot_supply_technical_evidence(self):
        self.edited()
        public = self.root / "pack/public"
        public.mkdir(parents=True)
        self.put("pack/key.json", {"sample": "test"})
        (public / "1.wav").write_bytes(b"not a measurement")
        for filename in ("pack/public/1.wav", "pack/key.json"):
            self.doc["technical"]["report"] = filename
            self.check(error="盲听")
            self.assertIn("盲听", self.design("c1")[1])
        self.doc.pop("technical")
        clip = self.main["reopened"]["mix"][0]
        clip["measured"] = dict(clip["measured"], report="pack/key.json")
        self.put(self.doc["main"], self.main)
        self.check(error="盲听")
        self.assertIn("盲听", self.design("c1", source="performance")[1])
