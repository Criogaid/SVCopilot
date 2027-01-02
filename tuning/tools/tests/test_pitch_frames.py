"""Verify old and new CREPE tables from the standard library alone."""

import json
import tempfile
import unittest
import wave
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from tools import f0_gestures, pitch_frames


class FrameSources(unittest.TestCase):
    def setUp(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.table = folder/"F0.json"
        self.audio = folder/"renamed.wav"
        self.audio.write_bytes(b"synthetic audio identity")
        self.sha = sha256(self.audio.read_bytes()).hexdigest()
        # An old writer rounded confidence. Do not infer additional certainty
        # from the presence of a MIDI value.
        self.rows = [[.04, 64, .35], [.05, 65, .36], [.06, None, .14]]

    def put(self, data):
        self.table.write_text(json.dumps(data), encoding="utf-8")
        return self.table

    def test_bare_table_does_not_claim_a_match(self):
        self.put(self.rows)
        self.assertEqual(pitch_frames.frames(self.table), (self.rows, {"audioSha256": None, "matched": False}))
        self.assertEqual(pitch_frames.frames(self.table, self.audio),
                         (self.rows, {"audioSha256": self.sha, "matched": False}))

    def test_digests_with_and_without_a_source_label(self):
        for metadata in ({}, {"source": "obsolete/location.wav"}):
            with self.subTest(metadata=metadata):
                self.put(dict(metadata, sha256=self.sha.upper(), frames=self.rows))
                with patch.object(pitch_frames, "digest", wraps=pitch_frames.digest) as hashed:
                    rows, unverified = pitch_frames.frames(self.table)
                    hashed.assert_not_called()
                    self.assertEqual(rows, self.rows)
                    self.assertFalse(unverified["matched"])
                    self.assertIsNone(unverified["audioSha256"])
                    rows, verified = pitch_frames.frames(self.table, self.audio)
                    hashed.assert_called_once_with(self.audio)
                self.assertEqual(verified, dict(source=metadata.get("source"), sourceSha256=self.sha,
                                                matched=True, audioSha256=self.sha))
                self.assertEqual(f0_gestures.dry(rows, 3, .01, .35).midi, [None, 65, None])

    def test_omitting_source_never_skips_the_actual_content_check(self):
        self.put(dict(sha256=self.sha, frames=self.rows))
        self.audio.write_bytes(b"different test file")
        with self.assertRaisesRegex(ValueError, "来源"):
            pitch_frames.frames(self.table, self.audio)
        for change in (dict(sha256="z"*64), dict(sha256=self.sha[:12]), dict(frames={}),
                       dict(source=None), dict(source=""), dict(unexpected=1)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                pitch_frames.frames(self.put({"sha256": self.sha, "frames": self.rows, **change}))

    def test_legacy_tables_have_unknown_coverage_even_with_verified_bytes(self):
        for data in (self.rows, dict(sha256=self.sha, frames=self.rows),
                     dict(source="obsolete.wav", sha256=self.sha, frames=self.rows)):
            rows, info = pitch_frames.frames(self.put(data), self.audio, full_hop=True)
            self.assertEqual(rows, self.rows)
            self.assertIsNone(info["coverage"])
            self.assertEqual(info["matched"], isinstance(data, dict))

    def native(self):
        with wave.open(str(self.audio), "wb") as out:
            out.setparams((2, 2, 44100, 0, "NONE", ""))
            out.writeframes(bytes(4410*4))
        return dict(sha256=sha256(self.audio.read_bytes()).hexdigest(),
                    coverage=dict(sampleRate=44100, sourceFrames=4410, first=441, last=2205),
                    frames=[[(i+1)/100, 63, .9] for i in range(5)])

    def test_full_hops_preserve_clock_and_threshold_even_without_audio(self):
        source = self.native()
        self.put(source)
        for audio in (None, self.audio):
            data, info = pitch_frames.frames(self.table, audio, full_hop=True)
            self.assertEqual(info["coverage"], source["coverage"])
            self.assertEqual(info["matched"], audio is not None)
            self.assertEqual(data, source["frames"][:-1]+[[.05, None, .9]])
        # If the last interval falls short by one sample, its F0 has no full
        # 10 ms support. The decoder still sees 640 samples after resampling.
        source["coverage"]["last"] -= 1
        data, _ = pitch_frames.frames(self.put(source), self.audio, full_hop=True)
        self.assertEqual(data, source["frames"][:3]+[[.04, None, .9], [.05, None, .9]])
        self.assertEqual(pitch_frames.frames(self.table)[0], source["frames"])

    def test_invalid_native_layout_and_metadata_are_not_coverage(self):
        source = self.native()
        for change in (dict(first=False), dict(last=441), dict(first=-1), dict(sampleRate=0),
                       dict(sampleRate=44100.), dict(last=4411), dict(sourceFrames=2204),
                       dict(first=442), dict(last=2646), dict(sourceFrames=4411), dict(extra=0),
                       dict(sampleRate=88200, sourceFrames=8820, first=882, last=4410)):
            bad = dict(source, coverage={**source["coverage"], **change})
            with self.subTest(change=change), self.assertRaises(ValueError):
                pitch_frames.frames(self.put(bad), self.audio, full_hop=True)
        for change in (dict(coverage=None), dict(coverage={}), dict(frames=[]),
                       dict(frames=source["frames"][:-1]+[[.05, "bad", .9]]),
                       dict(frames=source["frames"][:1]+source["frames"][2:])):
            with self.subTest(change=change), self.assertRaises(ValueError):
                pitch_frames.frames(self.put(dict(source, **change)), self.audio, full_hop=True)


if __name__ == "__main__":
    unittest.main()
