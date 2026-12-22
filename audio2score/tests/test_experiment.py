import hashlib
import io
import os
import shutil
import struct
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path

from audio2score.workspace import private_workspace
from audio2score.model import SV1, SV2, build_model, checked_file, load_weights, record_ranges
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
        graph, new = record_ranges(weights.adapted), record_ranges(updated)
        for index in (216, 218, 241, 242, 253, 254):
            with self.subTest(index=index):
                start, end = graph[index]
                source, limit = new[index + 4]
                self.assertEqual(weights.adapted[start + 16:end], updated[source + 16:limit])
        self.assertEqual(struct.unpack_from('<2I', weights.adapted, graph[216][0] + 20), (64, 108))
        self.assertEqual(struct.unpack_from('<I', weights.adapted, graph[242][0] + 20), (108,))
        self.assertEqual(struct.unpack_from('<I', weights.adapted, graph[254][0] + 20), (5,))
        self.assertEqual(hashlib.sha256(weights.adapted).hexdigest(),
                         '1a092700ccd784574b1f09ce43f3a2177894e01d0f607f8e70e7d408f412d4b9')
        self.assertEqual(len(weights.filters), 72 * 513 * 4)
        self.assertEqual(weights.filters, updated[new[18][0] + 28:new[18][1]])
        self.assertEqual(weights.original, (SV1 / 'audio2score.dnni').read_bytes())
        self.assertEqual(len(weights.rules), 107)
        self.assertEqual([sum(bool(mask & 1 << i) for mask, _, _ in weights.rules) for i in range(4)],
                         [42, 59, 50, 42])
        self.assertTrue(all(not mask for mask, _, _ in weights.rules[98:]))
        # A silence is both a pause and a syllable nucleus. A breath is only a pause.
        self.assertEqual(weights.rules[83], (15, True, True))
        self.assertEqual(weights.rules[95], (15, False, True))

    @unittest.skipUnless(shutil.which('gcc') and (SV1 / 'synthv-studio.mz').is_file()
                         and all((root / 'audio2score.dnni').is_file() for root in (SV1, SV2)),
                         'Requires MinGW, Flat and both local models')
    def test_loader_checks_entire_private_model_before_graph_loading(self):
        # Exercise the production file reader without calling into the host.
        program = '''
#include "loader.c"
int main(void) {
    Byte *model = read_checked(L"audio2score_v2.dnni", MODEL_BYTES, model_digest);
    if (!model) return 1;
    free(model);
    printf("%d", GRAPH_BYTES);
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            build_model(root)
            path = root / 'audio2score_v2.dnni'
            data = path.read_bytes()
            weights = load_weights()
            self.assertEqual(data, weights.adapted + weights.filters)
            source = Path(__file__).resolve().parents[1] / 'src'
            exe = root / 'check.exe'
            _ = subprocess.run(['gcc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-I', str(source),
                                '-I', 'build', '-x', 'c', '-', '-lbcrypt', '-o', str(exe)],
                               input=program, text=True, cwd=root, check=True)
            result = subprocess.run([str(exe)], cwd=root, check=True, capture_output=True, text=True)
            self.assertEqual(int(result.stdout), len(weights.adapted))
            path.unlink()
            for case, invalid in [('missing', None), ('short', data[:-1]), ('extra', data + b'x'),
                                  ('graph', bytes([data[0] ^ 1]) + data[1:]),
                                  ('filters', data[:-1] + bytes([data[-1] ^ 1]))]:
                with self.subTest(case=case):
                    if invalid is not None:
                        _ = path.write_bytes(invalid)
                    self.assertEqual(subprocess.run([str(exe)], cwd=root).returncode, 1)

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
