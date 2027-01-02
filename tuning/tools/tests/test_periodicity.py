"""Original CREPE evidence, using synthetic waveforms and supplied decoder rows."""

import json
import sys
from dataclasses import replace
from inspect import signature
from unittest.mock import patch

from tools.tests.audio_fixtures import AUDIO, AudioCase, harmonic

if AUDIO:
    import numpy as np

    from tools.audio import blend, crepe_pitch, pitch_gesture as gesture, voice_features


class PeriodicityTests(AudioCase):
    def setUp(self):
        self.addCleanup(np.random.set_state, np.random.get_state())
        self.path = self.wav("原测.wav", harmonic(440))

    def signal(self, q, origin=0., *, legacy=False):
        frames = [[i/100, 69.0 if p > .35 else None, float(p)] for i, p in enumerate(q)]
        if legacy:
            frames = [r[:2] for r in frames]
        end = origin + len(q)/100
        with patch.object(voice_features, "crepe_pitch", return_value=frames) as decoder:
            v = voice_features.Voice(self.path, origin, origin, end)
            decoder.assert_called_once()
        v.backing = v.clip
        return v, gesture.Note("あ", (("a", origin, end),), origin, origin, end, 69, origin)

    def test_function_cli_and_voice_share_the_same_threshold(self):
        self.assertEqual(signature(crepe_pitch.crepe_pitch).parameters["threshold"].default, .35)
        v, _ = self.signal([.5])
        self.assertEqual(v.periodicity_threshold, .35)
        for options, expected in (([], .35), (["--threshold", ".51"], .51)):
            out = self.root / f"{expected}.json"
            args = ["crepe_pitch", str(self.path), str(out), *options]
            with patch.object(sys, "argv", args), patch.object(crepe_pitch, "crepe_pitch", return_value=[]) as decode:
                crepe_pitch.main()
            self.assertEqual(decode.call_args.args[3], expected)
            self.assertEqual(json.loads(out.read_text()), [])

    def test_unrounded_strict_counts_use_only_the_original_voiced_frames(self):
        q = [.35, np.nextafter(.35, 1.), .55, np.nextafter(.55, 1.), .60, np.nextafter(.60, 1.)] + [.91]*4
        voice, note = self.signal(q, origin=112.0137)
        np.testing.assert_array_equal(voice.periodicity, q)
        row = gesture.gesture(voice, note, None, None)
        self.assertEqual(row["centerCents"], 0)
        island, = row["islands"]
        self.assertEqual(island["periodicitySummary"], dict(decoder="viterbi", threshold=.35, frames=9,
                                                            minimum=q[1], above055=7, above060=5))

    def test_refilled_bend_does_not_change_the_original_periodicity(self):
        voice, note = self.signal([.4]*47 + [.1]*7 + [.9]*46)
        recovered = [[i/100, 72, .99] for i in range(47, 54)]
        with patch.object(gesture, "crepe_pitch", return_value=recovered) as decode:
            row, = gesture.analyze(voice, 0., 1., [[note]])["phrases"][0]["notes"]
        decode.assert_called_once()
        self.assertTrue(decode.call_args.kwargs["leaps"])
        self.assertEqual(row["originalF0Coverage"]["voiced"], 93)
        self.assertEqual(row["f0Coverage"]["voiced"], 100)
        self.assertEqual(row["refilledFrames"], 7)
        self.assertEqual(row["bends"][0]["source"], "leaps")
        self.assertEqual([(s["frames"], s["periodicitySummary"]["above055"]) for s in row["islands"]],
                         [(47, 0), (46, 46)])
        self.assertTrue(np.isnan(voice.midi[47:54]).all())
        np.testing.assert_array_equal(voice.periodicity[47:54], [.1]*7)

    def test_blend_excludes_the_lead_in_and_every_frame_after_a_closure(self):
        start = 112.0137
        voice, note = self.signal([.9]*50 + [.4]*10 + [.55]*5 + [.56]*5 + [.9]*7, origin=start)
        voice.midi[:50] = 69 + np.linspace(-370, 20, 50)/100
        voice.midi[50:] = 69.25
        note = replace(note, phones=(("a", start, start+.695), ("cl", start+.695, start+.71),
                                     ("i", start+.71, note.end)))
        row = blend.match(voice, note, note.end, 0.)
        self.assertEqual(row["platformSeconds"], [112.5137, 112.7087])
        self.assertEqual(row["tuningCents"], 25.)
        self.assertEqual(row["platformPeriodicity"], dict(decoder="viterbi", threshold=.35, frames=20,
                                                          minimum=.4, above055=5, above060=0))
        report = {"phrases": [{"text": note.lyric, "notes": [row]}]}
        comparison, = blend.compare(report, report)["phrases"][0]["notes"]
        self.assertEqual(comparison["A"]["platformPeriodicity"], row["platformPeriodicity"])
        self.assertNotIn("platformPeriodicity", comparison["delta"])

    def test_legacy_pitch_only_input_never_implies_high_confidence(self):
        voice, note = self.signal([.9]*20, legacy=True)
        self.assertIsNone(gesture.gesture(voice, note, None, None)["islands"][0]["periodicitySummary"])
        del voice.periodicity
        row = blend.match(voice, note, note.end, 0.)
        self.assertEqual(row["tuningCents"], 0.)
        self.assertIsNone(row["platformPeriodicity"])
