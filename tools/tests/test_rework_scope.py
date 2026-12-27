"""Scoped controls as stored in saved projects. Pure synthetic data, no installed singer."""

import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.production import check_group_scope
from tools.project_diff import Project, control_span
from tools.rework_scope import verify_trial, vocal_tracks
from tools.tests.project_fixtures import Q, note, project, reference, track, write_project


class TrialChecks(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        lead = track("Part")
        lead["groups"].append(reference("g", 4))
        self.old = project(lead)
        self.old["library"] = [dict(uuid="g", notes=[note("n", 2)])]
        self.old["time"]["tempo"].append(dict(position=6*Q, bpm=60))
        self.new = deepcopy(self.old)
        self.target = dict(id="W", window=[3, 4], tracks=["Part"])
        self.group = self.new["library"][0]
        self.r = self.new["tracks"][0]["groups"][0]
        self.n = self.group["notes"][0]

    def trial(self, control, **extra):
        x, y = (Project(write_project(self.root / name, data), normalize=True)
                for name, data in (("old.svp", self.old), ("new.svp", self.new)))
        if "group" in extra:
            check_group_scope(x, extra["group"], [self.target], phrase="W")
        verify_trial(x, y, self.target, dict(control=control, **extra))

    def test_note_edits_and_timing_recheck_both_sides(self):
        self.n["pitch"] += 1
        self.trial("pitch")
        with self.assertRaises(ValueError):
            self.trial("detune")
        self.n["pitch"] -= 1
        self.n["duration"] -= 50
        self.n["onset"] += 50
        self.trial("timing")
        self.n["duration"] += 1
        with self.assertRaisesRegex(ValueError, "超出"):
            self.trial("timing")
        self.n["duration"] -= 1
        self.old["library"][0]["notes"][0]["onset"] -= 1
        with self.assertRaisesRegex(ValueError, "超出"):
            self.trial("timing")

    def test_offset_and_strength_slots_are_distinct(self):
        slot = dict(leftOffset=0.035, alt=0, strength=0)
        self.n["attributes"] = dict(phonemes=[dict(strength=0), slot])
        self.trial("leftOffset")
        with self.assertRaises(ValueError):
            self.trial("strength")
        slot["strength"] = 0.17
        with self.assertRaises(ValueError):
            self.trial("leftOffset")
        del slot["leftOffset"]
        self.trial("strength")
        slot["alt"] = 1
        with self.assertRaises(ValueError):
            self.trial("strength")

    def test_zero_left_offset_is_not_an_absent_edit(self):
        self.n["attributes"] = dict(phonemes=[dict(leftOffset=0.0)])
        self.trial("leftOffset")
        self.n["attributes"]["muted"] = True
        with self.assertRaises(ValueError):
            self.trial("leftOffset")

    def test_new_and_reactivated_single_seed(self):
        take = dict(id=0, seedPitch=0, seedTimbre=0, seedDuration=0, liked=False)
        base = self.old["library"][0]["notes"][0]
        base["takes"] = dict(activeTakeId=0, takes=[take])
        alt = dict(take, seedPitch=1, id=1)
        self.n["takes"] = dict(activeTakeId=1, takes=[take.copy(), alt])
        self.trial("retakePitch")
        with self.assertRaises(ValueError):
            self.trial("retakeTimbre")
        alt["seedDuration"] = 1
        with self.assertRaises(ValueError):
            self.trial("retakePitch")
        alt["seedDuration"] = 0
        base["takes"]["takes"].append(alt.copy())
        self.trial("retakePitch")
        self.n["takes"]["takes"][0]["liked"] = True
        with self.assertRaises(ValueError):
            self.trial("retakePitch")

    def test_group_controls_must_match_reference_axis_and_mode(self):
        target = "Part/g@" + str(4*Q)
        ref = self.old["tracks"][0]["groups"][0]
        ref["voice"] = dict(vocalModeInherited=False, vocalModeParams={})
        self.r["voice"] = dict(deepcopy(ref["voice"]), paramGender=-0.3)
        self.trial("paramGender", group=target)
        with self.assertRaises(ValueError):
            self.trial("paramTension", group=target)
        self.r["voice"].pop("paramGender")
        mode = dict(pitch=0.0, timbre=23.0, pronunciation=0.0)
        self.r["voice"]["vocalModeParams"]["Air"] = mode
        self.trial("vocalModeParams", group=target, mode="Air", axis="timbre")
        for name, axis in (("Air", "pitch"), ("Other", "all")):
            with self.assertRaises(ValueError):
                self.trial("vocalModeParams", group=target, mode=name, axis=axis)
        self.r["voice"]["vocalModeInherited"] = ref["voice"]["vocalModeInherited"] = True
        with self.assertRaisesRegex(ValueError, "独立"):
            self.trial("vocalModeParams", group=target, mode="Air")

    def test_lane_defaults_and_mode_name(self):
        lane = dict(mode="linear", points=[2*Q, 1, 2*Q+1, .5, 3*Q, 1])
        self.group["parameters"] = {"voicing": lane}
        self.trial("voicing")
        lane["points"][-1] = 0
        with self.assertRaises(ValueError):
            self.trial("voicing")
        del self.group["parameters"]
        lane["points"][1] = 0
        self.group["vocalModes"] = {"Air": lane}
        self.trial("vocalMode_Air")
        with self.assertRaises(ValueError):
            self.trial("vocalMode_Deep")
        lane["mode"] = "cubic"
        with self.assertRaisesRegex(ValueError, "非线性"):
            self.trial("vocalMode_Air")

    def test_pitch_control_anchor_and_relative_points_must_fit(self):
        point = dict(type="point", pos=2*Q, pitch=60)
        curve = dict(type="curve", pos=2*Q+10, pitch=60, points=[-10, .2, 0, 0.0, 4, -.1])
        self.group["pitchControls"] = [point, curve]
        self.trial("pitchControl")
        for invalid in (dict(curve, pos=2*Q-1, points=[1, .2, 5, .1]),
                        dict(curve, points=[0, .1, Q-10, .2]),
                        dict(curve, points=[-11, .2, 1, 0]),
                        dict(curve, points=[0, .2, 1]),
                        dict(curve, pitch=float("inf")), dict(curve, type="point"),
                        dict(point, type="unknown"), dict(point, pos=3*Q)):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.group["pitchControls"] = [point, invalid]
                self.trial("pitchControl")
        self.assertEqual(control_span(dict(curve, points=[1, .2, 5, .1])), (2*Q+10, 2*Q+15))

    def test_malformed_pitch_controls_do_not_pair_with_valid_numbers(self):
        outside = dict(type="point", pos=Q, pitch=1)
        local = dict(type="point", pos=2*Q, pitch=61)
        self.old["library"][0]["pitchControls"] = [outside]
        for invalid in (dict(outside, pitch=True), dict(outside, pos=float(Q))):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError, "格式"):
                self.group["pitchControls"] = [invalid, local]
                self.trial("pitchControl")

    def test_control_ids_alone_do_not_count(self):
        point = dict(type="point", pos=2*Q, pitch=60, id="0")
        self.old["library"][0]["pitchControls"] = [point]
        self.group["pitchControls"] = [dict(point, id="1")]
        with self.assertRaises(ValueError):
            self.trial("pitchControl")

    def test_does_not_expand_roster_using_unheard_material(self):
        def heard():
            a = Project(write_project(self.root / "old.svp", self.new))
            return vocal_tracks(a, [3, 4])
        self.assertEqual(heard(), {"Part"})
        for field, value in (("mute", True), ("isInstrumental", True), ("blickAbsoluteEnd", 6*Q),
                             ("blickAbsoluteBegin", 7*Q)):
            self.r[field] = value
            self.assertFalse(heard())
            self.r.pop(field)
        self.n["attributes"] = dict(muted=True)
        self.assertFalse(heard())

    def test_even_a_new_anchor_within_interpolation_roundoff_cannot_move_outside(self):
        model = dict(mode="linear", points=[Q, 0, 2*Q, 50, 3*Q, 60])
        self.old["library"][0]["parameters"] = dict(pitchDelta=model)
        new = [Q, 0, 2*Q-100, 50-100*50/Q, 2*Q+100000000, 80, 3*Q, 60]
        self.group["parameters"] = dict(pitchDelta=dict(mode="linear", points=new))
        with self.assertRaisesRegex(ValueError, "锚点"):
            self.trial("pitchDelta")
