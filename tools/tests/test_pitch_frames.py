"""Verify old and new CREPE tables from the standard library alone."""

import json
import tempfile
import unittest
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


if __name__ == "__main__":
    unittest.main()
