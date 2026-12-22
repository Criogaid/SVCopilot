import hashlib
import io
import os
import struct
import tempfile
import unittest
import wave
from pathlib import Path

from audio2score.workspace import private_workspace
from audio2score.model import SV1, SV2, record_ranges, checked_file, load_weights
from audio2score.probe import HOP, MAX_FRAMES, RATE, Note, compare, read_notes, read_pcm


def wav(count: int, width: int = 2, channels: int = 1, rate: int = RATE) -> bytes:
    raw = io.BytesIO()
    with wave.open(raw, 'wb') as handle:
        handle.setparams((channels, width, rate, 0, 'NONE', ''))
        handle.writeframes(bytes(width * channels * count))
    return raw.getvalue()


class ExperimentTests(unittest.TestCase):
    def test_private_exit_project_is_removed_and_temp_restored_on_failure(self):
        before = os.environ.get('TEMP')
        with private_workspace() as outer:
            self.assertEqual(os.environ['TEMP'], str(outer))
            directories: list[Path] = []
            with self.assertRaisesRegex(RuntimeError, 'failed'):
                with private_workspace() as inner:
                    directories.append(inner)
                    _ = (Path(os.environ['TEMP']) / 'sv1-host-session-exit.svp').write_text('test', 'utf-8')
                    raise RuntimeError('failed')
            self.assertEqual(os.environ['TEMP'], str(outer))
            self.assertFalse(directories[0].exists())
        self.assertEqual(os.environ.get('TEMP'), before)

    def test_whole_frames_and_signed_samples(self):
        for width in (2, 3):
            raw = bytearray(wav(RATE + HOP - 1, width))
            start = len(raw) - (RATE + HOP - 1) * width
            raw[start:start + width] = (-(1 << (8 * width - 1))).to_bytes(width, 'little', signed=True)
            pcm = read_pcm(bytes(raw))
            self.assertEqual(len(pcm), RATE * 4)
            self.assertEqual(struct.unpack_from('<2f', pcm), (-1.0, 0.0))

    def test_silence_at_full_window(self):
        samples = MAX_FRAMES * HOP
        self.assertEqual(read_pcm(wav(samples)), bytes(samples * 4))

    def test_invalid_or_incomplete_audio_is_rejected(self):
        for source in (wav(RATE - 1), wav(MAX_FRAMES * HOP + 1), wav(RATE, channels=2),
                       wav(RATE, rate=44100), wav(RATE, width=1), wav(RATE)[:-1]):
            with self.assertRaises(ValueError):
                read_pcm(source)

    def test_unknown_files_are_rejected_before_loading(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'model'
            _ = path.write_bytes(b'unknown')
            with self.assertRaises(ValueError):
                checked_file(path, '0' * 64)
            self.assertEqual(path.read_bytes(), b'unknown')

    @unittest.skipUnless((SV1 / 'audio2score.dnni').is_file() and (SV2 / 'audio2score.dnni').is_file(),
                         'Requires both local models')
    def test_prepared_trunk_and_filter_bank_match_the_live_fixture(self):
        weights = load_weights()
        updated = (SV2 / 'audio2score.dnni').read_bytes()
        old, new = record_ranges(weights.adapted), record_ranges(updated)
        # The last token advances a note. Every embedding column and every
        # quantized projection row must agree on its position.
        for index, offset, count, width in [(216, 8, 64, 4), (241, 16, 1, 4),
                                            (241, 24 + 99 * 4, 256, 1), (242, 4, 1, 4)]:
            with self.subTest(index=index, offset=offset):
                dest = old[index][0] + 20 + offset
                src = new[index + 4][0] + 20 + offset + (9 * 4 if width == 1 else 0)
                for row in range(count):
                    pos = src + row * 108 * width
                    expected = updated[pos:pos + 98 * width] + updated[pos + 107 * width:pos + 108 * width]
                    start = dest + row * 99 * width
                    self.assertEqual(weights.adapted[start:start + 99 * width], expected)
        self.assertEqual(hashlib.sha256(weights.adapted).hexdigest(),
                         '08c9cb51067653e6e93c33e360b6f3d7a4d127662637f77d647113654e35b0be')
        self.assertEqual(len(weights.filters), 72 * 513 * 4)
        self.assertEqual(weights.original, (SV1 / 'audio2score.dnni').read_bytes())

    def test_note_data_is_finite_and_ordered(self):
        note = {'start': 0.5, 'duration': 0.2, 'pitch': 60}
        self.assertEqual(read_notes([note]), [Note(0.5, 0.2, 60)])
        for override in ({'start': -1}, {'duration': 0}, {'duration': float('inf')}, {'pitch': True}, {'pitch': 128}):
            with self.assertRaises(ValueError):
                read_notes([{**note, **override}])
        with self.assertRaises(ValueError):
            read_notes([note, {**note, 'start': 0.2}])

    def test_count_mismatch_does_not_pair_shifted_notes(self):
        self.assertEqual(compare([], [Note(0, 1, 60)]), {'count': 0, 'reference_count': 1})

    def test_timing_metrics_keep_pitch_separate(self):
        metrics = compare([Note(0.2, 0.08, 60), Note(0.31, 0.1, 61)],
                          [Note(0.2, 0.095, 61), Note(0.3, 0.1, 61)])
        self.assertEqual(metrics, {'count': 2, 'reference_count': 2, 'matching_pitches': 1,
                                   'matching_starts': 1, 'matching_durations': 1,
                                   'max_start_error_ms': 10.0, 'max_duration_error_ms': 15.0})


if __name__ == '__main__':
    unittest.main()
