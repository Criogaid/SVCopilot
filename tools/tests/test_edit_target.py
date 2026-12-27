"""Disk-only protection for an explicit current project. No host, locks or songs from output/."""

from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from tools.edit_target import check_target
from tools.json_records import read
from tools.performance import review
from tools.production import production
from tools.production_files import RoundFiles
from tools.tests.project_fixtures import note, project, reference, track, write_project
from tools.tests.test_production import EXAMPLE, ProductionFixture


class EditTarget(ProductionFixture):
    def setUp(self):
        super().setUp()
        self.index = self.root / "production.json"
        self.base = self.root / "r00.svp"

    def save_baseline(self):
        self.baseline()
        self.put(self.index.name, self.doc)

    def branch(self, filename, *, approved=None):
        plan = read(EXAMPLE / "performance.json")
        plan["initial_version"] = "c1"
        self.put("branch-main.json", plan)
        doc = dict(title="另一轮", brief=self.doc["brief"], main="branch-main.json", projects={"c1": filename})
        if approved:
            doc["rework"] = dict(reason="模拟获准", scope=["P01", "P02"], key=approved, **{"from": self.index.name})
        return self.put("branch.json", doc)

    def lock_at(self, index, project_path, data=None):
        """A valid lock whose index and project may be in different directories."""
        with patch.object(self, "root", index.parent):
            self.main["initial_version"] = "c1"
            self.put(self.doc["main"], self.main)
            self.doc["projects"] = {"c1": str(project_path.relative_to(index.parent))}
            write_project(project_path, data or project(track("声", note("n")), track("空轨")))

            def state():
                return production(self.put(index.name, self.doc))

            key = state()["sources"]["BASE"]["key"]
            self.doc["comp"] = [dict(phrases=["P01", "P02"], take="BASE", key=key, why="保留原版")]
            self.perform(self.doc["main"], self.main, "c1", keep=True)
            self.put("technical.json", {"fixture": True})
            self.doc["technical"] = dict(key=state()["review_key"], report="technical.json", summary="虚构实测")
            self.doc["lock"] = dict(key=state()["lock_key"], version="c1", user_confirmation="模拟确认")
            approved = state()
            self.assertEqual(approved["stage"], "VOCAL_LOCK")
            return approved

    def test_only_the_explicit_target_checks_a_file_and_cli_stays_read_only(self):
        self.save_baseline()
        before = {p: p.read_bytes() for p in self.root.iterdir()}
        flags = ("--production", "--check-edit")
        status = self.cli(self.index, *flags)
        self.assertEqual(status["edit_check"]["kind"], "round_only")
        self.assertIsNone(status["edit_check"]["target"])
        self.assertNotIn("edit_check", self.cli(self.index, "--production"))
        checked = self.cli(self.index, *flags, "--target", self.base)
        proof = checked["edit_check"]
        self.assertEqual((proof["kind"], proof["version"], Path(proof["target"])),
                         ("current_project", "r00", self.base))
        self.assertEqual(proof["source_sha256"], proof["target_sha256"])
        self.cli(self.index, "--production", "--target", self.base, error="--check-edit")
        self.cli(self.index, *flags, "--history", "--target", self.base, error="不能用于")
        self.cli(self.index, *flags, "--take", "x", error="需要 --target")
        self.cli(self.index, *flags, "--copy-of", self.base, error="需要 --target")
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.iterdir()})

    def test_selected_take_and_pending_candidates_are_not_interchangeable(self):
        self.comp()
        self.project("pending")
        self.put(self.index.name, self.doc)
        take = self.root / "s1.svp"
        self.assertEqual(check_target(self.index, target=self.base)["edit_check"]["version"], "r00")
        verified = self.cli(self.index, "--production", "--check-edit", "--take", "soft", "--target", take)
        self.assertEqual(verified["edit_check"]["version"], "s1")
        for target, name in ((self.base, "soft"), (take, None), (self.base, "BASE"), (self.base, "unknown"),
                             (self.root / "pending.svp", None)):
            with self.subTest(take=name), self.assertRaises(ValueError):
                check_target(self.index, take=name, target=target)
        with self.assertRaisesRegex(ValueError, "未登记"):
            check_target(self.index, target=take, copy_of=self.base)
        with self.assertRaisesRegex(ValueError, "来源"):
            check_target(self.index, target=take, copy_of=take)

    def test_take_shows_only_its_own_scope_and_protection_on_a_shared_baseline(self):
        self.doc["studio"] = "studio.json"
        self.put("studio.json", read(EXAMPLE / "studio.json"))
        self.main.update(frozen=[], score_edits=["pitch", "timing"])
        self.baseline()
        take = self.take("precise")
        take.update(frozen=["pitch"], score_edits=["timing"])
        self.perform("precise.json", take, "r00", keep=True)
        del take["version"], take["reopened"], take["phrases"]["P02"]["result"]
        take["phrases"]["P02"]["gestures"] = [dict(control="loudness", aim="推迟重心",
                                                    baseline="r00", candidate="fresh", trial_frozen=["tone"])]
        self.put("precise.json", take)
        self.put(self.index.name, self.doc)
        state = check_target(self.index, take="precise", target=self.base)
        checked = state["edit_check"]
        self.assertEqual(checked["performance"], "precise.json")
        self.assertEqual(checked["scope"], [dict(id="P02", window=[4.2, 7], tracks=["主唱", "回答"])])
        self.assertEqual(checked["frozen"], ["pitch"])
        self.assertEqual(checked["trial_frozen"], {"P02": ["tone"]})
        self.assertEqual(checked["score_edits"], ["timing"])
        self.assertEqual(state["direction"]["frozen"], [])
        main = check_target(self.index, target=self.base)["edit_check"]
        self.assertEqual(main["scope"], state["effective_scope"])
        self.assertEqual(main["trial_frozen"], {})
        self.assertEqual(main["score_edits"], ["pitch", "timing"])

    def test_take_score_exceptions_respect_the_current_trial_and_release_after_choice(self):
        self.main.update(frozen=[], score_edits=["pitch", "timing"])
        self.baseline()
        take = self.take("test")
        self.perform("test.json", take, "r00", keep=True)
        del take["version"], take["reopened"], take["phrases"]["P02"]["result"]
        gesture = dict(control="loudness", aim="留住节奏", baseline="r00", candidate="fresh", trial_frozen=["score"])
        take["phrases"]["P02"]["gestures"] = [gesture]
        self.project("fresh")
        self.put(self.index.name, self.doc)

        def current():
            self.put("test.json", take)
            return self.cli(self.index, "--production", "--check-edit", "--take", "test",
                            "--target", self.base)["edit_check"]

        checked = current()
        self.assertEqual(checked["trial_frozen"], {"P02": ["score"]})
        self.assertEqual(checked["score_edits"], [])
        self.assertEqual(checked["chain_score_edits"], ["pitch", "timing"])
        self.assertEqual(checked["trial_score_edits"], {"P02": []})
        gesture["trial_frozen"] = ["pitch"]
        self.assertEqual(current()["trial_score_edits"], {"P02": ["timing"]})
        key = review(take)["trials"]["P02"]
        gesture.update(choice="A", evidence=dict(trial=key, measured=dict(report="r00.txt", summary="沿用 A")))
        finished = current()
        self.assertEqual(finished["score_edits"], ["pitch", "timing"])
        self.assertEqual(finished["trial_score_edits"], {})

    def test_exported_song_with_arbitrary_edit_folder_checks_its_direct_parent(self):
        folder = self.root / "edits"
        folder.mkdir()
        final = folder / "c1.svp"
        self.lock_at(self.index, final)
        with patch.object(self, "root", folder):
            alternate = self.branch(final.name)
        with self.assertRaisesRegex(ValueError, "上级目录"):
            check_target(alternate, target=final)
        self.put("production.r01.json", self.doc)
        self.index.unlink()
        with self.assertRaisesRegex(ValueError, "production.r01.json"):
            check_target(alternate, target=final)

    def test_new_index_in_project_directory_cannot_hide_a_parent_lock(self):
        folder = self.root / "projects"
        folder.mkdir()
        original = self.root / "production.r01.json"
        final = folder / "c1.svp"
        lock = self.lock_at(original, final)
        with patch.object(self, "root", folder):
            branch = self.branch(final.name)
            alternate = self.put("production.json", read(branch))
            branch.unlink()
        self.assertEqual(production(alternate)["stage"], "DIRECTED")
        with self.assertRaisesRegex(ValueError, "production.r01.json"):
            check_target(alternate, target=final)
        self.assertEqual(production(original), lock)

    def test_parent_index_cannot_hide_a_lock_along_the_target_or_source_path(self):
        folder = self.root / "projects"
        folder.mkdir()
        final = folder / "c1.svp"
        original = folder / "production.json"
        lock = self.lock_at(original, final)
        alternate = self.branch("projects/c1.svp")
        self.assertEqual(production(alternate)["stage"], "DIRECTED")
        with self.assertRaisesRegex(ValueError, "production.json"):
            check_target(alternate, target=final)
        work = self.root / "temp.svp"
        work.write_bytes(final.read_bytes())
        with self.assertRaisesRegex(ValueError, "production.json"):
            check_target(alternate, target=work, copy_of=final)
        self.assertEqual(production(original), lock)

    def test_unrelated_directories_and_ancestors_are_not_searched(self):
        song = self.root / "output/song"
        projects = song / "projects"
        research = song / "research"
        projects.mkdir(parents=True)
        research.mkdir()
        for folder in (self.root, song.parent, research):
            (folder / "production.json").write_text('{"lock":', encoding="utf-8")
        with patch.object(self, "root", song):
            self.put(self.doc["main"], self.main)
            current = projects / "r00.svp"
            current.write_bytes(b"own baseline")
            self.doc["projects"] = {"r00": "projects/r00.svp"}
            index = self.put("production.json", self.doc)
            check_target(index, target=current)

    def test_save_as_metadata_cannot_relabel_the_lock_as_an_independent_production(self):
        final = self.root / "c1.svp"
        lock = self.lock_at(self.index, final)
        candidate = read(final)
        independent = self.root / "independent.svp"
        other = self.branch(independent.name)
        candidate["tracks"][0]["mainRef"]["timestampLMR"] = 1234
        write_project(independent, candidate)
        with self.assertRaisesRegex(ValueError, "已锁"):
            check_target(other, target=independent)
        empty = candidate["tracks"][1]
        empty["mainGroup"]["uuid"] = "new-empty"
        empty["mainRef"].update(groupID="new-empty", uuid="new-ref", timestampLRSR=50)
        write_project(independent, candidate)
        with self.assertRaisesRegex(ValueError, "已锁"):
            check_target(other, target=independent)
        rework = self.branch(final.name, approved=lock["approved_key"])
        checked = check_target(rework, target=independent, copy_of=final)
        self.assertEqual(checked["edit_check"]["kind"], "working_copy")
        other = self.branch(independent.name)
        candidate["tracks"][0]["mainGroup"]["notes"][0]["pitch"] += 1
        write_project(independent, candidate)
        self.assertEqual(check_target(other, target=independent)["edit_check"]["version"], "c1")

    def test_export_destination_cannot_relabel_a_lock_or_count_as_a_clean_work_copy(self):
        final = self.root / "c1.svp"
        data = project(track("主唱", note("word", 10)))
        config = data["renderConfig"] = dict(filename="final", destination="exports", channels=2)
        lock = self.lock_at(self.index, final, data)
        work = self.root / "working.svp"
        for change in (dict(filename="new"), dict(destination="other"), dict(filename="v2", destination="r02")):
            with self.subTest(change=change):
                write_project(work, dict(data, renderConfig={**config, **change}))
                with self.assertRaisesRegex(ValueError, "已锁"):
                    check_target(self.branch(work.name), target=work)
                rework = self.branch(final.name, approved=lock["approved_key"])
                with self.assertRaisesRegex(ValueError, "工程差异"):
                    check_target(rework, target=work, copy_of=final)
        # A different render setting is not a filename rewrite.
        write_project(work, dict(data, renderConfig=dict(config, channels=1)))
        check_target(self.branch(work.name), target=work)
        self.assertEqual(production(self.index), lock)

    def test_export_name_added_to_a_project_without_render_config_is_still_the_lock(self):
        final = self.root / "c1.svp"
        self.lock_at(self.index, final)
        data = dict(read(final), renderConfig=dict(filename="new", destination="exports"))
        copy = write_project(self.root / "new.svp", data)
        with self.assertRaisesRegex(ValueError, "已锁"):
            check_target(self.branch(copy.name), target=copy)

    def test_unplaced_material_cannot_relabel_a_lock_and_must_survive_working_copies(self):
        final, work = self.root / "c1.svp", self.root / "work.svp"
        data = project(track("主唱"), track("和声", mute=True))
        lead = dict(uuid="lead", notes=[note("a")])
        spare = dict(uuid="spare", name="Alternate", notes=[note("b")])
        muted = dict(uuid="muted", notes=[note("c")])
        data["library"] = [lead, spare, muted]
        data["tracks"][0]["groups"].append(reference("lead"))
        data["tracks"][1]["groups"].append(reference("muted"))
        lock = self.lock_at(self.index, final, data)
        for change, groups in (("pruned", [lead, muted]),
                               ("changed", [lead, dict(spare, notes=[note("b", pitch=61)]), muted]),
                               ("reordered", [spare, lead, muted])):
            with self.subTest(change=change):
                write_project(work, dict(data, library=groups))
                with self.assertRaisesRegex(ValueError, "已锁.*未挂轨"):
                    check_target(self.branch(work.name), target=work)
                rework = self.branch(final.name, approved=lock["approved_key"])
                with self.assertRaisesRegex(ValueError, "工程差异"):
                    check_target(rework, target=work, copy_of=final)
        # A legitimate Save As keeps the spare and every muted placement.
        data["tracks"][0]["mainRef"]["timestampLMR"] = 5
        write_project(work, data)
        rework = self.branch(final.name, approved=lock["approved_key"])
        checked = check_target(rework, target=work, copy_of=final)["edit_check"]
        self.assertEqual(checked["unplacedGroups"], [dict(uuid="spare", name="Alternate", notes=1)])
        muted["notes"][0]["pitch"] += 1
        write_project(work, data)
        check_target(self.branch(work.name), target=work)
        self.assertEqual(production(self.index), lock)

    def test_unresolved_lock_version_still_protects_a_pruned_save_as(self):
        final, work = self.root / "c1.svp", self.root / "work.svp"
        data = project(track("主唱", note("line")))
        data["library"].append(dict(uuid="spare", notes=[note("alt")]))
        self.lock_at(self.index, final, data)
        other = self.branch(work.name)
        earlier = project(track("主唱", note("line", pitch=61)))
        self.doc["projects"]["earlier"] = write_project(self.root / "earlier.svp", earlier).name
        self.put(self.index.name, self.doc)
        # With a known endpoint the extra comparison stays limited to the final.
        earlier["tracks"][0]["mainRef"]["timestampLMR"] = 5
        write_project(work, earlier)
        check_target(other, target=work)
        for lock in (None, {}, {"version": "unknown"}, {"version": ["c1"]}):
            with self.subTest(lock=lock):
                self.put(self.index.name, dict(self.doc, lock=lock))
                write_project(work, dict(data, library=[]))
                with self.assertRaisesRegex(ValueError, "已锁.*未挂轨"):
                    check_target(other, target=work)
                write_project(work, earlier)
                with self.assertRaisesRegex(ValueError, "已锁"):
                    check_target(other, target=work)
                write_project(work, project(track("主唱", note("line", pitch=62))))
                check_target(other, target=work)

    def test_duplicate_vocal_names_do_not_remove_locked_identity(self):
        # Separate main groups and notes, identical display names.
        second = track("second", note("b"))
        second["name"] = "声"
        data = project(track("声", note("a")), second)
        self.lock_at(self.index, self.root / "c1.svp", data)
        other = self.branch("other.svp")
        second["mainRef"]["timestampLMR"] = 4
        clone = write_project(self.root / "other.svp", data)
        with self.assertRaisesRegex(ValueError, "已锁"):
            check_target(other, target=clone)
        second["mainGroup"]["notes"][0]["pitch"] += 1
        write_project(clone, data)
        check_target(other, target=clone)

    def test_duplicate_vocal_names_do_not_disable_relative_backing_checks(self):
        self.save_baseline()
        second = track("second", note("b"))
        second["name"] = "声"
        backing = track("伴奏", audio="in.wav")
        data = project(track("声", note("a")), second, backing)
        write_project(self.base, data)
        raw = self.base.read_text(encoding="utf-8")
        self.base.write_text(raw + "\0", encoding="utf-8-sig")
        work = self.root / "edits/work.svp"
        work.parent.mkdir()
        work.write_bytes(self.base.read_bytes())
        with self.assertRaisesRegex(ValueError, "工程差异"):
            check_target(self.index, target=work, copy_of=self.base)
        backing["mainRef"]["audio"]["filename"] = "../in.wav"
        write_project(work, data)
        check_target(self.index, target=work, copy_of=self.base)
        data["tracks"][0]["mainGroup"]["notes"][0]["pitch"] -= 1
        write_project(work, data)
        with self.assertRaisesRegex(ValueError, "工程差异"):
            check_target(self.index, target=work, copy_of=self.base)

    def test_opaque_history_only_needs_file_identity(self):
        self.locked()
        alternate = self.branch("fresh.svp")
        fresh = self.root / "fresh.svp"
        fresh.write_bytes(b"a different opaque project")
        self.assertEqual(check_target(alternate, target=fresh)["edit_check"]["version"], "c1")
        copy = self.root / "copy.svp"
        copy.write_bytes(fresh.read_bytes())
        check_target(alternate, target=copy, copy_of=fresh)
        moved = self.root / "edits/copy.svp"
        moved.parent.mkdir()
        moved.write_bytes(fresh.read_bytes())
        with self.assertRaisesRegex(ValueError, "无法核实"):
            check_target(alternate, target=moved, copy_of=fresh)

    def test_a_second_index_cannot_make_a_locked_file_editable(self):
        self.locked()
        final = self.root / "c1.svp"
        before = final.read_bytes()
        self.cli(self.index, "--production", "--check-edit", "--target", final, error="VOCAL_LOCK")
        # The other round has no lock and even the same version string. A read is still fine.
        other = self.branch(final.name)
        self.assertEqual(self.cli(other, "--production")["stage"], "DIRECTED")
        self.cli(other, "--production", "--check-edit", "--target", final, error="production.json")
        working = self.root / "copy.svp"
        working.write_bytes(before)
        with self.assertRaisesRegex(ValueError, "已锁"):
            check_target(other, target=working, copy_of=final)
        with self.assertRaisesRegex(ValueError, "已锁"):
            check_target(self.branch(working.name), target=working)
        # A locked round's shared starting point and rejected or selected Takes must survive too.
        for name in ("r00.svp", "s1.svp"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "production.json"):
                check_target(self.branch(name), target=self.root / name)
        self.assertEqual(final.read_bytes(), before)

    def test_only_a_verified_rework_can_use_the_lock_as_a_read_only_source(self):
        lock = self.locked()
        before = {p: p.read_bytes() for p in self.root.iterdir()}
        final = self.root / "c1.svp"
        work = self.root / "new.svp"
        work.write_bytes(final.read_bytes())
        branch = self.branch(final.name, approved=lock["approved_key"])
        flags = ("--production", "--check-edit", "--target")
        self.cli(branch, *flags, final, error="不得就地")
        self.cli(branch, *flags, work, error="--copy-of")
        checked = self.cli(branch, *flags, work, "--copy-of", final)["edit_check"]
        self.assertEqual(checked["kind"], "working_copy")
        self.assertEqual(Path(checked["source"]), final)
        self.assertEqual(Path(checked["target"]), work)
        # A legacy link is not allowed to authorize even an independent copy.
        branch = self.branch(final.name, approved=lock["lock_key"])
        self.cli(branch, *flags, work, "--copy-of", final, error="--history")
        self.assertTrue(self.cli(branch, "--production", "--history")["history"])
        self.assertEqual(before, {p: p.read_bytes() for p in before})

    def test_rework_continues_on_a_newly_selected_candidate(self):
        self.scored = True
        lock = self.locked()
        branch = self.branch("c1.svp", approved=lock["approved_key"])
        state = check_target(branch)
        self.doc = read(branch)
        self.doc["comp"] = [dict(phrases=["P01", "P02"], take="BASE", why="试新收尾",
                                 key=state["sources"]["BASE"]["key"])]
        self.perform(self.doc["main"], read(self.root / self.doc["main"]), "fresh")
        self.put(branch.name, self.doc)
        checked = check_target(branch, target=self.root / "fresh.svp")
        self.assertEqual(checked["edit_check"]["version"], "fresh")
        with self.assertRaisesRegex(ValueError, "原定稿"):
            check_target(branch, target=self.root / "c1.svp")
        self.assertEqual(lock, self.cli(self.index, "--production"))

    def test_alternate_names_studio_links_and_broken_approvals_still_protect(self):
        self.locked()
        del self.doc["lock"]["key"]
        other = self.branch("s1.svp")
        self.index.unlink()
        for name in ("旧轮.json", "round.old"):
            path = self.put(name, self.doc)
            if path.suffix == ".old":
                self.put("studio.json", {"production": name})
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, name):
                check_target(other, target=self.root / "s1.svp")
            path.unlink()

    def test_no_hidden_archive_or_hard_link_aliases(self):
        archive = self.root / "05_VocalLock/selected/projects"
        archive.mkdir(parents=True)
        self.save_baseline()
        original = archive / "saved.svp"
        original.write_bytes(self.base.read_bytes())
        with self.assertRaisesRegex(ValueError, "保全"):
            check_target(self.index, target=original, copy_of=self.base)
        alias = self.root / "alias.svp"
        alias.hardlink_to(original)
        with self.assertRaisesRegex(ValueError, "别名"):
            check_target(self.index, target=alias, copy_of=self.base)

    def test_archive_along_source_path_cannot_become_an_unapproved_baseline(self):
        original = self.root / "previous/05_VocalLock/v1/original.svp"
        original.parent.mkdir(parents=True)
        original.write_bytes(b"archived")
        work = self.root / "work.svp"
        work.write_bytes(original.read_bytes())
        alternate = self.branch(str(original.relative_to(self.root)))
        with self.assertRaisesRegex(ValueError, "保全"):
            check_target(alternate, target=work, copy_of=original)

    def test_redirected_directory_into_archive(self):
        self.save_baseline()
        original = self.root / "05_VocalLock/saved.svp"
        original.parent.mkdir()
        original.write_bytes(self.base.read_bytes())
        link = self.root / "redirect"
        try:
            link.symlink_to(original.parent, target_is_directory=True)
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
            # Windows without symbolic-link privileges can still redirect a directory.
            from _winapi import CreateJunction
            CreateJunction(str(original.parent), str(link))
        alias = link / original.name
        self.assertEqual(alias.resolve(strict=True), original)
        with self.assertRaisesRegex(ValueError, "保全"):
            check_target(self.index, target=alias, copy_of=self.base)

    def test_preflight_skips_unlinked_arrays_but_observes_them_and_reads_explicit_links(self):
        self.save_baseline()
        table = self.root / "frames.json"
        table.write_text(" "*9000+"[1,2,3]", encoding="utf-8-sig")
        notes = self.root / "production.observations.json"
        notes.write_text('[{"heard":', encoding="utf-8")
        read_record = RoundFiles.read
        seen = []

        def tracked(records, path):
            seen.append(path)
            return read_record(records, path)

        with patch.object(RoundFiles, "read", tracked):
            state = check_target(self.index, target=self.base)
        self.assertTrue(state["observations"]["issues"])
        self.assertEqual(state["edit_check"]["kind"], "current_project")
        self.assertNotIn(table, seen)
        self.assertNotIn(notes, seen)
        self.put("other-studio.json", dict(production=notes.name))
        with self.assertRaisesRegex(ValueError, "observations"):
            check_target(self.index, target=self.base)

    def test_explicit_link_to_non_object_cannot_depend_on_directory_order(self):
        self.save_baseline()
        studio = self.put("other-studio.json", dict(production="ref.json"))
        for value in (None, "placeholder", [], 42):
            ref = self.put("ref.json", value)
            for listing in ([studio, ref], [ref, studio]):
                with self.subTest(value=value, first=listing[0]), patch.object(Path, "iterdir", return_value=listing):
                    with self.assertRaisesRegex(ValueError, "ref.json"):
                        check_target(self.index, target=self.base)

    def test_sidecar_name_does_not_hide_a_possible_lock(self):
        self.save_baseline()
        path = self.root / "production.observations.json"
        for invalid in ('{"lock":', "", " " * 10000+"{"):
            path.write_text(invalid, encoding="utf-8")
            with self.subTest(size=len(invalid)), self.assertRaisesRegex(ValueError, "observations"):
                check_target(self.index, target=self.base)

    def test_ambiguous_root_and_unknown_projects_are_not_a_pass(self):
        self.save_baseline()
        sub = self.root / "projects"
        sub.mkdir()
        self.put("projects/bad.json", None).write_text("{", encoding="utf-8")
        self.put("report.json", {"unrelated": True})
        check_target(self.index, target=self.base)
        self.put("projects/performance.json", self.main)
        (sub / "r00.svp").write_bytes(self.base.read_bytes())
        nested = self.put("projects/production.json", self.doc)
        with self.assertRaisesRegex(ValueError, "上级目录"):
            check_target(nested, target=sub / "r00.svp")
        self.put("VOCAL_LOCK.md", "human note")
        with self.assertRaisesRegex(ValueError, "VOCAL_LOCK.md"):
            check_target(self.index, target=self.base)
        (self.root / "broken.json").write_text('{"lock":', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "broken.json"):
            check_target(self.index, target=self.base)

    def test_no_target_inference_from_a_title_or_a_filename(self):
        self.base.write_bytes(b"test")
        for doc in ({"title": "起步"}, self.doc):
            self.put("performance.json", self.main)
            with self.assertRaisesRegex(ValueError, "登记"):
                check_target(self.put(self.index.name, doc), target=self.base)
        self.save_baseline()
        for target in (self.root / "not_saved.svp", self.root / "performance.json", EXAMPLE / "production.json"):
            with self.subTest(name=target.name), self.assertRaises(ValueError):
                check_target(self.index, target=target)

    def test_save_as_metadata_and_unsolicited_changes_are_distinct(self):
        self.save_baseline()
        doc = project(track("声", note("n")))
        write_project(self.base, doc)
        work = self.root / "working.svp"
        candidate = deepcopy(doc)
        candidate["tracks"][0]["mainRef"]["timestampLMR"] = 33
        write_project(work, candidate)
        result = check_target(self.index, target=work, copy_of=self.base)["edit_check"]
        self.assertNotEqual(result["target_sha256"], result["source_sha256"])
        candidate["tracks"][0]["mainGroup"]["notes"][0]["pitch"] += 1
        write_project(work, candidate)
        with self.assertRaisesRegex(ValueError, "工程差异"):
            check_target(self.index, target=work, copy_of=self.base)

    def test_preflight_lists_only_groups_without_references_and_protects_their_content(self):
        self.save_baseline()
        data = project(track("声", note("n")))
        unused = dict(uuid="spare", name="Alternate", notes=[note("alt")])
        data["library"].append(unused)
        write_project(self.base, data)
        state = check_target(self.index, target=self.base)
        self.assertEqual(state["edit_check"]["unplacedGroups"], [
            dict(uuid="spare", name="Alternate", notes=1)])
        data["library"].clear()
        work = write_project(self.root / "pruned.svp", data)
        with self.assertRaisesRegex(ValueError, "工程差异"):
            check_target(self.index, target=work, copy_of=self.base)

    def test_work_copy_may_rebase_media_but_not_replace_ids_in_sung_material(self):
        self.save_baseline()
        doc = project(track("声", note("n")), track("伴奏", audio="input.wav"))
        write_project(self.base, doc)
        work = self.root / "projects/work.svp"
        work.parent.mkdir()
        write_project(work, doc)
        with self.assertRaisesRegex(ValueError, "工程差异"):
            check_target(self.index, target=work, copy_of=self.base)
        doc["tracks"][1]["mainRef"]["audio"]["filename"] = "../input.wav"
        write_project(work, doc)
        self.assertEqual(check_target(self.index, target=work, copy_of=self.base)["edit_check"]["kind"], "working_copy")
        doc["tracks"][0]["mainGroup"]["notes"][0]["uuid"] = "replaced"
        write_project(work, doc)
        with self.assertRaisesRegex(ValueError, "工程差异"):
            check_target(self.index, target=work, copy_of=self.base)

    def test_target_replaced_during_check(self):
        self.save_baseline()
        work = self.root / "new.svp"
        work.write_bytes(self.base.read_bytes())
        original = RoundFiles.digest

        def race(records, path):
            result = original(records, path)
            if path == work:
                work.write_bytes(b"different size")
            return result

        with patch.object(RoundFiles, "digest", race), self.assertRaisesRegex(ValueError, "改变"):
            check_target(self.index, target=work, copy_of=self.base)

    def test_nested_take_record_replaced_after_review_cannot_supply_the_old_scope(self):
        self.baseline()
        plan = self.take("soft")
        (self.root / "takes").mkdir()
        self.doc["takes"][0]["performance"] = "takes/soft.json"
        path = self.put("takes/soft.json", plan)
        self.put(self.index.name, self.doc)
        original = RoundFiles.read

        def race(records, file):
            result = original(records, file)
            if file == path:
                self.put(path, dict(plan, frozen=["score", "tone"]))
            return result

        with patch.object(RoundFiles, "read", race), self.assertRaisesRegex(ValueError, "改变"):
            check_target(self.index, target=self.base, take="soft")
