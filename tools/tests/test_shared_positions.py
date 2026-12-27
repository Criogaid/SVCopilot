"""One project instant projects to the same note edge and sample in all consumers."""

import math
import struct
from argparse import Namespace
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from tools import blind_pack
from tools.production_files import digest
from tools.project_clock import ProjectClock
from tools.project_diff import Project
from tools.rework_scope import note_windows, verify_trial
from tools.tests.project_fixtures import Q, note, project, track, write_project


class SharedPositions(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))

    def test_window_round_trip_at_nonintegral_tempo(self):
        n = note("n", 0)
        n["onset"] = Q * 25 // 12
        data = project(track("声", n))
        data["time"]["tempo"] = [{"position": 0, "bpm": 115}, {"position": 3*Q, "bpm": 91.5}]
        a = Project(write_project(self.root / "a.svp", data))
        ref, group = a.references(a.tracks["声"])["main", 1]
        grant = dict(window=next(note_windows(a, ref, group)), tracks=["声"])
        n["detune"] = 35
        b = Project(write_project(self.root / "b.svp", data))
        verify_trial(a, b, grant, dict(control="detune"))
        clock = ProjectClock.from_doc(dict(quarter=Q, tempo=data["time"]["tempo"]))
        for t in (-12, n["onset"], 3*Q-1, 3*Q, 3*Q+1, n["onset"]+Q):
            self.assertEqual(a.seconds(t), clock.seconds(t))
        del n["detune"]
        n["onset"] -= 1
        c = Project(write_project(self.root / "c.svp", data))
        with self.assertRaisesRegex(ValueError, "超出"):
            verify_trial(a, c, grant, dict(control="timing"))

    def test_bad_tempo_cannot_become_a_plausible_saved_clock(self):
        data = project(track("声", note("n")))
        for marks in ([], [(1, 115)], [(0, 0)], [(0, float("nan"))], [(0, 115), (0, 120)],
                      [(0, 115), (2*Q, 99), (Q, 120)]):
            with self.subTest(marks=marks), self.assertRaises(ValueError):
                data["time"]["tempo"] = [dict(position=t, bpm=bpm) for t, bpm in marks]
                Project(write_project(self.root / "bad.svp", data))

    def test_saved_clock_ignores_stale_capture_seconds_and_cannot_move_a_boundary(self):
        data = project(track("声", note("n")))
        data["time"]["tempo"].append(dict(position=Q, bpm=100, positionSeconds=.499995))
        a = Project(write_project(self.root / "a.svp", data))
        self.assertLess(a.seconds(Q-1), a.seconds(Q))
        self.assertEqual(a.seconds(Q), .5)
        data["tracks"][0]["mainGroup"]["pitchControls"] = [dict(type="point", pos=Q, pitch=60)]
        b = Project(write_project(self.root / "b.svp", data))
        with self.assertRaisesRegex(ValueError, "超出"):
            verify_trial(a, b, dict(window=[0, .5], tracks=["声"]), dict(control="pitchControl"))

    def test_blind_pack_uses_original_sample_positions(self):
        for rate in (44100, 48000, 96000):
            path = self.root / f"{rate}.wav"
            layout = (1, 1, rate, 16)
            source = bytes(range(200))
            blind_pack.write_wav(path, layout, source)
            origin, start, end = [61 + i/rate for i in (.4, 10.6, 40.2)]
            actual, frames = blind_pack.read_segment(path, origin, start, end)
            self.assertEqual(actual, layout)
            self.assertEqual(frames, source[2*10:2*40])

    def reference(self):
        path = Path(__file__).resolve().parents[2] / ".agents/skills/sv-vocal-tuning/scripts/reference.py"
        spec = spec_from_file_location("reference_fixture", path)
        reference = module_from_spec(spec)
        spec.loader.exec_module(reference)
        return reference

    def test_silent_reference_does_not_erase_a_real_comparison_or_supply_a_voice(self):
        ref = self.reference()
        def sound(label, frequency):
            path = self.root / (label+".wav")
            data = b"".join(struct.pack("<ff", *([.2*math.sin(math.tau*i*frequency/48000)]*2))
                            for i in range(9600))
            blind_pack.write_wav(path, (3, 2, 48000, 32), data)
            return path

        args = Namespace(baseline=sound("A", 260), candidate=sound("B", 280), repeat=sound("A2", 260),
                         reference=sound("reference", 0), origin=61., range=[61., 61.2],
                         offset=-61., rate=1., transpose=0., frames=False)
        report = ref.compare(args)
        self.assertEqual(report["paired"], 0)
        self.assertIsNone(report["differences"]["B-A"])
        self.assertFalse(report["heard"])
        self.assertEqual(report["sources"]["B"]["frames"], [0, 9504])
        self.assertEqual(report["sources"]["A"]["sha256"], digest(args.baseline))
        self.assertEqual(report["referenceClock"]["offset"], -61.)
        args.reference, args.offset = None, 0
        only = ref.compare(args)
        self.assertNotIn("withoutReference", only)
        self.assertGreater(only["paired"], 10)
        self.assertGreater(only["differences"]["B-A"]["bias_cents"], 100)
        self.assertEqual(report["withoutReference"], {k: only[k] for k in ("paired", "differences")})
        args.candidate = args.baseline
        with self.assertRaisesRegex(ValueError, "独立文件"):
            ref.compare(args)

    def test_aligned_reference_retains_its_own_clock(self):
        reference = self.reference()
        paths = {name: self.root / name for name in ("reference", "A", "A2", "B")}
        for p in paths.values():
            p.touch()
        start = 61 + .4 / reference.SR
        samples = 4000
        times = [61 + (samples+x)/reference.SR for x in (.6, 250.2)]
        clocks = {k: times if k != "reference" else [(samples+x)/reference.SR for x in (.6, 250.2)] for k in paths}
        with patch.object(reference, "clip", side_effect=lambda p,a,b: (a,b)):
            windows = reference.snapshot(paths, clocks, start)
        margin = reference.HALF * 8
        self.assertEqual(windows["reference"], (samples+1-margin, samples+250+margin))
        for k in ("A", "A2", "B"):
            self.assertEqual(windows[k], (samples-margin, samples+250+margin))
