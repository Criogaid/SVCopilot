"""Offline measurements on synthetic signals. Run with the repository's .venv."""

import io
import json
import math
import subprocess
import sys
import unittest
from contextlib import redirect_stderr
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools.phrase_audio import Syllable

RATE = 48_000
START, END = 0.4, 1.6
CREPE = all(find_spec(name) for name in ("torch", "torchaudio", "torchcrepe"))

try:
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly
except (ImportError, OSError) as exc:
    AUDIO_ERROR = str(exc)
else:
    AUDIO_ERROR = None
    from tools.audio import common, mix_features as mix, reference_prep as ref
    if CREPE:
        from tools.audio import voice_features as voice

    TIME = np.arange(2 * RATE) / RATE


def harmonic(frequency=440, *, rate_hz=0, cents=0):
    # Integrate instantaneous frequency so each partial has the same excursion in cents.
    hz = frequency * 2 ** (cents / 1200 * np.sin(2 * np.pi * rate_hz * TIME))
    phase = 2 * np.pi * np.cumsum(hz) / RATE
    return sum(np.sin(k * phase) / k for k in range(1, 16)) / 4


def syllable(start, end, symbol="a"):
    return Syllable(round(start * 1000), symbol, ((symbol, start, end),))


@unittest.skipIf(AUDIO_ERROR is not None, f"Audio dependencies unavailable: {AUDIO_ERROR}")
class AudioTestCase(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        if CREPE:
            _ = self.enterContext(patch("tools.audio.crepe_cache.CACHE", self.root / "crepe.sqlite"))

    def wav(self, name, samples, rate=RATE):
        path = self.root / name
        sf.write(path, samples, rate, subtype="FLOAT")
        return path


@unittest.skipUnless(CREPE, "Requires torchcrepe and its PyTorch dependencies")
class VoiceTests(AudioTestCase):
    # At 440 Hz a 20 ms level window contains between 8 and 9 complete cycles' worth of energy.
    LEVEL_TOLERANCE_DB = 10 * math.log10(9 / 8)

    def measure(self, samples):
        path = self.wav("干声 あ.wav", samples)
        self.addCleanup(np.random.set_state, np.random.get_state())  # Voice seeds the global RNG.
        source = voice.Voice(path, 0, START, END)
        return voice.analyze(source, START, END, None)

    def test_steady_tone_has_no_modulation_or_dip(self):
        result = self.measure(harmonic())
        self.assertAlmostEqual(result["midi"], 69, delta=0.1)
        self.assertEqual(result["voiced"], 1)
        self.assertAlmostEqual(result["vibrato"]["depthCents"], 0, delta=0.5)
        self.assertAlmostEqual(result["roughness"]["pitch"]["depth"], 0, delta=0.5)
        self.assertAlmostEqual(result["roughness"]["amplitude"]["depth"], 0, delta=0.005)
        self.assertAlmostEqual(result["dip"]["depthDb"], 0, delta=self.LEVEL_TOLERANCE_DB)
        self.assertGreater(result["breath"]["hnrDb"], 30)

    def test_six_hz_vibrato(self):
        vibrato = self.measure(harmonic(rate_hz=6, cents=50))["vibrato"]
        self.assertAlmostEqual(vibrato["rateHz"], 6, delta=0.1)
        # The two-pass 20 Hz low-pass attenuates a 6 Hz sinusoid by about (6/20)^4.
        self.assertAlmostEqual(vibrato["depthCents"], 50, delta=1)
        self.assertGreater(vibrato["fit"], 0.95)

    def test_amplitude_modulation(self):
        samples = harmonic() * (1 + 0.3 * np.sin(2 * np.pi * 60 * TIME))
        amplitude = self.measure(samples)["roughness"]["amplitude"]
        # Allow one 1000/8192 Hz spectral bin plus rounding to tenths of a Hz.
        self.assertAlmostEqual(amplitude["rateHz"], 60, delta=0.2)
        self.assertAlmostEqual(amplitude["depth"], 0.3, delta=0.01)

    def test_fast_pitch_modulation(self):
        pitch = self.measure(harmonic(rate_hz=70, cents=80))["roughness"]["pitch"]
        self.assertAlmostEqual(pitch["rateHz"], 70, delta=0.2)
        # A centered phase difference over 2 ms averages the sinusoid over that interval.
        expected = 80 * np.sinc(70 * 0.002)
        self.assertAlmostEqual(pitch["depth"], expected, delta=2)

    def test_known_harmonic_to_noise_ratios(self):
        clean = harmonic()
        noise = np.random.default_rng(9).standard_normal(clean.shape)
        noise *= np.linalg.norm(clean) / np.linalg.norm(noise)
        for db in (10, 20):
            with self.subTest(hnr_db=db):
                result = self.measure(clean + noise * 10 ** (-db / 20))
                self.assertAlmostEqual(result["breath"]["hnrDb"], db, delta=1)

    def test_mid_vowel_dip_in_project_seconds(self):
        samples = harmonic()
        samples[round(1.19 * RATE):round(1.21 * RATE)] *= 10 ** (-16 / 20)
        dip = self.measure(samples)["dip"]
        self.assertAlmostEqual(dip["depthDb"], 16, delta=self.LEVEL_TOLERANCE_DB)
        self.assertAlmostEqual(dip["seconds"], 1.2, delta=0.005)  # One level hop.

    def test_sibilance_locates_a_twenty_ms_high_band_burst(self):
        burst = np.sin(2 * np.pi * 8000 * TIME) * ((TIME >= 0.89) & (TIME < 0.91))
        hit = voice.sibilance(common.Clip(np.column_stack((burst, burst)), 0), START, END)
        self.assertAlmostEqual(hit["seconds"], 0.9, delta=0.001)
        self.assertAlmostEqual(hit["relativeDb"], 10 * math.log10((END - START) / 0.02), delta=0.2)

    def test_compare_subtracts_a_from_b_and_skips_missing_measurements(self):
        a = {"rmsDb": -18, "breath": {"hnrDb": 20}, "vibrato": None, "roughness": {"pitch": {"depth": 5}}}
        b = {"rmsDb": -15, "breath": {"hnrDb": 16}, "vibrato": {"depthCents": 50}, "roughness": None}
        comparison = voice.compare(a, b)
        self.assertEqual(comparison["A"], a)
        self.assertEqual(comparison["B"], b)
        self.assertEqual(comparison["delta"], {"rmsDb": 3, "breath": {"hnrDb": -4}})

    def test_compare_keeps_phrase_and_vowel_deltas_separate(self):
        def phrase(level, vowel):
            note = {"lyric": "あ", "phones": ["a"], "vowel": vowel}
            return {"phrases": [{"text": "あ", "rmsDb": level, "notes": [note]}]}

        a = phrase(-14, {"rmsDb": -15, "vibrato": {"rateHz": 6}, "roughness": None})
        b = phrase(-17, {"rmsDb": -13, "vibrato": None, "roughness": {"pitch": {"depth": 5}}})
        row, = voice.compare(a, b)["phrases"]
        self.assertEqual(row["delta"], {"rmsDb": -3})
        self.assertEqual(row["notes"][0]["delta"], {"vowel": {"rmsDb": 2}})


class MixTests(AudioTestCase):
    def test_bs1770_stereo_reference_level(self):
        time = np.arange(4 * RATE) / RATE
        sine = 10 ** (-23 / 20) * np.sin(2 * np.pi * 997 * time)
        levels = mix.loudness(np.column_stack((sine, sine)))
        for key in ("integratedLufs", "maxMomentaryLufs", "maxShortTermLufs"):
            self.assertAlmostEqual(levels[key], -23, delta=0.1, msg=key)
        self.assertAlmostEqual(levels["rangeLu"], 0, delta=0.1)

    def test_silence_has_no_loudness(self):
        levels = mix.loudness(np.zeros((4 * RATE, 2)))
        for key in ("integratedLufs", "maxMomentaryLufs", "maxShortTermLufs", "rangeLu"):
            self.assertIsNone(levels[key], key)

    def test_inter_sample_peak(self):
        # Four samples per period, displaced by half a sample from the peaks. Taper away both edges.
        sine = np.sin(2 * np.pi * 12_000 * TIME + np.pi / 4) * np.hanning(len(TIME))
        peaks = mix.peaks(common.Clip(np.column_stack((sine, sine)), 2))
        self.assertAlmostEqual(peaks["samplePeakDb"], 20 * math.log10(math.sqrt(0.5)), delta=0.01)
        self.assertAlmostEqual(peaks["truePeakDb"], 0, delta=0.1)
        self.assertGreater(peaks["truePeakDb"], peaks["samplePeakDb"])
        self.assertAlmostEqual(peaks["seconds"], 3, delta=0.001)
        self.assertEqual(peaks["overs"], 0)

    def test_overs_include_both_signs_and_both_channels_at_full_scale(self):
        samples = np.array([[1, -1], [0.999, -0.999], [-1.1, 1.25]])
        self.assertEqual(mix.peaks(common.Clip(samples, 0))["overs"], 4)

    def test_stereo_balance_and_side_to_mid(self):
        left = harmonic()
        stereo = mix.stereo(np.column_stack((left, left / 2)))
        self.assertEqual(stereo["correlation"], 1)
        self.assertAlmostEqual(stereo["balanceDb"], 20 * math.log10(0.5), delta=0.02)
        self.assertAlmostEqual(stereo["sideToMidDb"], 20 * math.log10(1 / 3), delta=0.02)

    def test_balance_excludes_a_one_second_pause_over_continuous_backing(self):
        sine = 0.2 * np.sin(2 * np.pi * 1000 * TIME)
        backing = np.column_stack((sine, sine))
        vocal = 2 * backing
        vocal[RATE // 2:3 * RATE // 2] = 0
        whole, pause = mix.balance(common.Clip(vocal, 0), common.Clip(backing, 0),
                                   [(None, 0, 2), (None, 0.6, 1.4)])
        self.assertEqual(whole["active"], 0.5)
        self.assertAlmostEqual(whole["differenceLu"], 20 * math.log10(2), delta=0.02)
        self.assertAlmostEqual(whole["bandsDb"]["500-2k"], 20 * math.log10(2), delta=0.02)
        self.assertEqual(whole["backingLouderShare"], 0)
        self.assertEqual(pause["active"], 0)
        self.assertIsNone(pause["differenceLu"])


class ReferenceTests(AudioTestCase):
    @unittest.skipUnless(find_spec("librosa"), "Requires librosa")
    def test_align_recovers_offset_and_clock_drift(self):
        rate, duration, delay, origin = 16_000, 16, 0.37, 1.25
        noise = np.random.default_rng(472).normal(0, 0.1, duration * rate)
        project = self.wav("工程 あ.wav", noise, rate)
        for stretch in (1, 1.002):
            with self.subTest(stretch=stretch):
                signal = noise if stretch == 1 else resample_poly(noise, 501, 500)
                delayed = np.pad(signal, (round(delay * rate), 0))
                reference = self.wav("参考 い.wav", delayed, rate)
                fit = ref.align(reference, project, origin, window=2)
                # One 10 ms feature frame over the recording, versus 32 ms of imposed drift.
                self.assertAlmostEqual(fit["offset"], delay - stretch * origin, delta=0.01)
                self.assertAlmostEqual(fit["rate"], stretch, delta=0.01 / duration)
                self.assertGreaterEqual(fit["used"], 3)
                self.assertEqual(fit["used"], sum(m["used"] for m in fit["matches"]))
                self.assertLessEqual(fit["maxResidualMs"], 10)

    def test_search_normalizes_gain_for_each_match(self):
        part = np.array([[0, 1, 0, -1, 0], [0, 0, 2, 0, 0]], dtype=float)
        whole = np.zeros((2, 100))
        whole[:, 7:12] = 0.1 * part
        whole[:, 63:68] = 3 * part
        hits = sorted(ref.search(part, whole, count=2))
        np.testing.assert_allclose(hits, [(7, 1), (63, 1)], atol=1e-6)

    def test_plain_normalizes_devoicing_and_only_depalatalizes_before_i(self):
        self.assertEqual(ref.plain(["ky", "I", "ny", "a", "gy", "-i", "U", "-u", "py"]),
                         ["k", "i", "ny", "a", "g", "i", "u", "u", "py"])

    def test_plain_accepts_empty_recognition(self):
        self.assertEqual(ref.plain([]), [])

    def test_matched_indexes_deletions_replacements_and_insertions_in_expected_phones(self):
        self.assertEqual(ref.matched(["k", "a", "t", "i", "s", "u"], ["a", "d", "i", "s", "u", "N"]), [
            {"at": 0, "expected": "k", "heard": ""},
            {"at": 2, "expected": "t", "heard": "d"},
            {"at": 6, "expected": "", "heard": "N"},
        ])

    def test_cuts_snap_to_note_starts_and_keep_the_lead_in(self):
        line = [syllable(t, t + 0.1) for t in (0, 0.2, 1.1, 1.6, 2.2, 2.9)]
        self.assertEqual(ref.cuts(line, 0, 3), [
            [(-0.055, 3)],
            [(-0.055, 1.6), (1.6, 3)],
            [(-0.055, 1.1), (1.1, 2.2), (2.2, 3)],
        ])
        self.assertEqual(ref.cuts(line[:2], 0, 0.3), [[(-0.055, 0.3)]])

    @unittest.skipUnless(find_spec("demucs"), "Requires demucs")
    def test_separate_refuses_either_existing_stem_before_writing_the_other(self):
        source = self.wav("原曲 さ.wav", harmonic()[:RATE // 2])
        for stem in ("vocals", "backing"):
            with self.subTest(stem=stem):
                folder = self.root / stem
                folder.mkdir()
                target = folder / f"{source.stem}_{stem}.wav"
                target.write_bytes(b"preserve")
                with self.assertRaisesRegex(ValueError, target.name):
                    ref.separate(source, folder, None, None)
                self.assertEqual(list(folder.iterdir()), [target])
                self.assertEqual(target.read_bytes(), b"preserve")

    @unittest.skipUnless(find_spec("demucs"), "Requires demucs")
    def test_local_demucs_stems_reconstruct_the_selected_stereo_samples(self):
        if not any(ref.CHECKPOINTS.glob(f"{ref.SEPARATOR}-*.th")):
            self.skipTest("Local htdemucs weights unavailable")
        stereo = np.column_stack((harmonic(), harmonic(165))).astype("float32")
        source = self.wav("原曲 さ.wav", stereo)
        result = ref.separate(source, self.root / "分轨", 0.125, 0.625)
        self.assertEqual(result["origin"], 0.125)
        self.assertEqual(result["sampleRate"], RATE)
        parts = []
        for stem in ("vocals", "backing"):
            path = result["files"][stem]
            samples, rate = sf.read(path, always_2d=True)
            self.assertEqual(rate, RATE)
            self.assertEqual(sf.info(path).subtype, "FLOAT")
            self.assertEqual(samples.shape, (RATE // 2, 2))
            self.assertGreater(np.max(np.abs(samples)), 0)
            parts.append(samples)
        np.testing.assert_allclose(parts[0] + parts[1], stereo[RATE // 8:5 * RATE // 8],
                                   atol=np.finfo(np.float32).eps, rtol=0)

    @unittest.skipUnless(find_spec("onnxruntime"), "Requires onnxruntime")
    def test_local_phoneme_model_returns_timed_detections(self):
        if not all((ref.RECOGNIZER / name).is_file() for name in ("model_q4.onnx", "vocab.json")):
            self.skipTest("Local phoneme model or vocabulary unavailable")
        burst = harmonic(165) * ((TIME > 0.2) & (TIME < 0.8))
        path = self.wav("音素 う.wav", burst[:RATE])
        heard = ref.phonemes(path, origin=10, limits=None, lines=None)["heard"]
        self.assertTrue(heard)
        for item in heard:
            self.assertTrue(item["symbol"])
            self.assertTrue(10 <= item["seconds"] <= 11)
            self.assertTrue(0 < item["confidence"] <= 1)


class CommonTests(AudioTestCase):
    def test_bands_account_for_the_power_of_two_tones(self):
        samples = np.sin(2 * np.pi * 375 * TIME) + 2 * np.sin(2 * np.pi * 3000 * TIME)
        power = common.band_power(samples)
        shares = common.band_shares(samples)
        for band, expected in (("80-500", 0.5), ("2k-5k", 2)):
            self.assertAlmostEqual(power[band], expected, delta=0.001)
            self.assertAlmostEqual(shares[band], 10 * math.log10(expected / 2.5), delta=0.01)

    def test_core_prefers_a_vowel_or_moraic_n_then_falls_back_to_longest(self):
        for symbol, expected in (("a", 1), ("N", 1), ("s", 0)):
            with self.subTest(symbol=symbol):
                item = Syllable(0, "字", (("k", 0, 0.2), (symbol, 0.2, 0.3)))
                self.assertEqual(common.core(item), expected)

    def test_breath_and_quarter_second_gap_start_new_phrases(self):
        a, b = syllable(0, 0.125), syllable(0.374, 0.5)
        c, breath, d = syllable(0.75, 1), syllable(1, 1.1, "br"), syllable(1.1, 1.3)
        self.assertEqual(common.phrases([a, b, c, breath, d]), [[a, b], [c], [breath, d]])


class CliTests(AudioTestCase):
    def setUp(self):
        super().setUp()
        self.audio = self.wav("输入 テスト.wav", harmonic())
        self.output = self.root / "结果 あ.json"

    def reject(self, main, *args, hint):
        errors = io.StringIO()
        with patch.object(sys, "argv", [main.__module__, *map(str, args)]), redirect_stderr(errors):
            with self.assertRaises(SystemExit) as stop:
                main()
        self.assertEqual(stop.exception.code, 2, errors.getvalue())
        self.assertIn(hint, errors.getvalue().strip().splitlines()[-1])

    def check_options(self, main, *command):
        self.reject(main, *command, "--range", 1, 0.5, hint="--range")
        timed = [("--groups", "分组.json"), ("--phones", "音素.json"), ("--track", "主唱 あ")]
        for missing in timed:
            with self.subTest(missing=missing[0]):
                partial = [arg for pair in timed if pair != missing for arg in pair]
                self.reject(main, *command, "--range", START, END, *partial, hint=missing[0])

    def check_existing_file(self, main, *command):
        self.output.write_bytes(b"preserve")
        self.reject(main, *command, "-o", self.output, hint=self.output.name)
        self.assertEqual(self.output.read_bytes(), b"preserve")

    @unittest.skipUnless(CREPE, "Requires torchcrepe")
    def test_voice_rejects_invalid_options_uncovered_range_and_overwrite(self):
        self.addCleanup(np.random.set_state, np.random.get_state())
        self.check_options(voice.main, self.audio)
        self.reject(voice.main, self.audio, "--range", 3, 4, hint="--range")
        self.check_existing_file(voice.main, self.audio, "--range", START, END)

    def test_mix_rejects_invalid_options_and_partial_coverage(self):
        self.check_options(mix.main, self.audio, "--vocal", self.audio, "--backing", self.audio)
        self.reject(mix.main, self.audio, "--range", 1.5, 2.1, hint="--range")

    def test_phonemes_rejects_invalid_options_before_loading_the_model(self):
        self.check_options(ref.main, "phonemes", self.audio)

    @unittest.skipUnless(find_spec("demucs"), "Requires demucs")
    def test_separate_rejects_a_range_past_eof_before_creating_stems(self):
        folder = self.root / "分轨"
        self.reject(ref.main, "separate", self.audio, folder, "--range", 3, 4, hint="--range")
        self.assertFalse(folder.exists())

    @unittest.skipUnless(find_spec("librosa"), "Requires librosa")
    def test_align_rejects_existing_output(self):
        self.check_existing_file(ref.main, "align", self.audio, self.audio, "--window", 2)

    def test_mix_cli_reads_timed_mono_stems_and_writes_unicode_json(self):
        groups, phones = self.root / "分组 あ.json", self.root / "音素 い.json"
        note = {"onset": 0, "duration": 100}
        group = {"name": "歌", "offset": 0, "track": "主唱", "notes": [{**note, "lyrics": "あ"}]}
        timed = {**note, "phonemes": [{"symbol": "a", "start": 10.4, "end": 11.6}]}
        groups.write_text(json.dumps({"groups": [group]}, ensure_ascii=False), encoding="utf-8")
        phones.write_text(json.dumps({"歌": [timed]}, ensure_ascii=False), encoding="utf-8")
        command = [sys.executable, "-X", "utf8", "-m", "tools.audio.mix_features", self.audio, "--origin", "10",
                   "--vocal", self.audio, self.audio, "--backing", self.audio, "--track", "主唱", "--groups", groups,
                   "--phones", phones, "-o", self.output]
        result = subprocess.run(command, capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(self.output.read_text(encoding="utf-8"))
        self.assertEqual(data["stereo"]["correlation"], 1)
        row, = data["vocalMinusBacking"]
        self.assertEqual(row["text"], "あ")
        self.assertEqual(row["seconds"], [10.4, 11.6])
        self.assertAlmostEqual(row["differenceLu"], 20 * math.log10(2), delta=0.02)

        self.output.write_bytes(b"preserve")
        retry = subprocess.run(command, capture_output=True, encoding="utf-8")
        self.assertEqual(retry.returncode, 2, retry.stderr)
        self.assertIn(self.output.name, retry.stderr)
        self.assertEqual(self.output.read_bytes(), b"preserve")


if __name__ == "__main__":
    unittest.main()
