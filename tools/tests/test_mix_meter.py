"""总混与母带的原采样峰值、响度时钟及短句。只读临时合成 WAV，不连接宿主。"""

import math
from typing import TYPE_CHECKING
from unittest.mock import patch

from tools.phrase_captions import Syllable
from tools.tests.audio_fixtures import AUDIO, RATE, AudioCase, cli

if TYPE_CHECKING or AUDIO:
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly

    from tools.audio import mix_features as mix, studio
    from tools.audio.common import Clip


class MixMeterTests(AudioCase):
    def test_mix_and_master_share_one_native_measurement(self):
        for rate in (44100, RATE, 96000):
            with self.subTest(rate=rate):
                # At 96 kHz an impulse on an odd sample disappears below full scale at 48 kHz.
                data = np.random.default_rng(73).normal(0, .018, (rate, 2)).astype("float32")
                data[3333, 0] = 1.1
                path = self.root / f"总混-{rate}.wav"
                sf.write(path, data, rate, subtype="FLOAT")
                with patch.object(sf.SoundFile, "read", autospec=True, side_effect=sf.SoundFile.read) as reads:
                    result = cli(mix, path)
                self.assertEqual(reads.call_count, 1)
                master = studio.meter(path)
                for name in ("peakRate", "meterRate", "peak", "loudness", "stereo"):
                    self.assertEqual(result[name], master[name])
                self.assertEqual((result["peakRate"], result["meterRate"]), (rate, RATE))
                peak = result["peak"]
                self.assertEqual(peak["overs"], 1)
                self.assertAlmostEqual(peak["samplePeakDb"], .83, places=2)
                self.assertAlmostEqual(peak["seconds"], 3333/rate, delta=.00051)
                self.assertGreaterEqual(peak["truePeakDb"], peak["samplePeakDb"])
                self.assertEqual(result["stereo"], mix.stereo(data.astype(float)))
                factor = math.gcd(rate, RATE)
                converted = resample_poly(data.astype(float), RATE // factor, rate // factor, axis=0)
                self.assertEqual(result["loudness"], mix.loudness(converted))

    def test_crop_selects_native_samples_before_filtering_and_keeps_the_project_origin(self):
        rate, origin = 96000, 17.125
        # Rounding the converted window's duration would add a millisecond to the displayed end.
        first, last = 13200, 18095
        data = np.zeros((rate, 2))
        data[[first-1, last], 0] = 2.0
        data[first+3333, 1] = -1.25
        path = self.root / "crop.wav"
        sf.write(path, data, rate, subtype="FLOAT")
        result = cli(mix, path, "--origin", origin, "--range",
                     origin+(first-.5)/rate, origin+(last-.5)/rate)
        self.assertEqual(result["origin"], origin)
        self.assertEqual(result["sourceRange"], [first, last])
        self.assertEqual(result["seconds"], [round(origin+i/rate, 3) for i in (first, last)])
        self.assertEqual(result["peak"]["overs"], 1)
        self.assertAlmostEqual(result["peak"]["samplePeakDb"], 1.94, places=2)
        self.assertEqual(result["peak"]["seconds"], round(origin+(first+3333)/rate, 3))
        self.assertIsNone(result["loudness"]["integratedLufs"])
        self.reject(mix, path, "--origin", origin, "--range", origin, origin+1+1/rate, hint="--range")
        self.reject(mix, path, "--origin", origin, "--range", origin-1/rate, origin+1, hint="--range")

    def test_peak_in_a_later_block_is_on_the_original_clock(self):
        rate, origin = 44100, -2.125
        data = np.zeros(11*rate)
        data[10*rate+4] = 1.125
        path = self.root / "block.wav"
        sf.write(path, data, rate, subtype="FLOAT")
        result = cli(mix, path, "--origin", origin)
        self.assertEqual(result["peak"]["seconds"], round(origin+10+4/rate, 3))
        self.assertEqual(result["peak"]["overs"], 1)

    def test_master_replaced_between_digest_and_decode_cannot_bind_the_old_asset(self):
        data = np.full((RATE, 2), .125)
        original = self.wav("original.wav", data)
        replacement = self.wav("replacement.wav", -data)
        read_asset = studio.wav

        def swap(path):
            asset = read_asset(path)
            replacement.replace(path)
            return asset

        with patch.object(studio, "wav", swap), self.assertRaisesRegex(ValueError, "测量中改变"):
            studio.meter(original)

    def test_mono_is_dual_mono_for_loudness_but_each_native_sample_counts_once(self):
        samples = np.zeros(RATE)
        samples[100:103] = [1., -1., .9999]
        mono = self.wav("mono.wav", samples)
        pair = self.wav("dual.wav", np.column_stack((samples, samples)))
        a, b = cli(mix, mono), cli(mix, pair)
        self.assertEqual((a["channels"], b["channels"]), (1, 2))
        self.assertEqual((a["peak"]["overs"], b["peak"]["overs"]), (2, 4))
        self.assertEqual(a["loudness"], b["loudness"])
        self.assertEqual(a["stereo"], b["stereo"])
        with self.assertRaisesRegex(ValueError, "双声道"):
            studio.meter(mono)

    def test_an_unmeasurable_cue_does_not_cancel_other_phrases_or_count_as_silence(self):
        start = 26.525
        x = .1*np.sin(2*np.pi*997*np.arange(RATE)/RATE)
        voice = Clip(np.column_stack((x, x)), start)
        backing = Clip(voice.samples/2, start)
        short, exact = mix.balance(voice, backing, [
            ("ha", start, start+.04), ("あ", start+.2, start+.25)])
        self.assertEqual(short["text"], "ha")
        self.assertIn("50 ms", short["issue"])
        self.assertEqual((short["frames50ms"], short["tailMs"]), (0, 40))
        for key in ("active", "differenceLu", "bandsDb", "backingLouderShare"):
            self.assertIsNone(short[key])
        self.assertEqual(exact["active"], 1)
        self.assertEqual((exact["frames50ms"], exact["tailMs"]), (1, 0))
        self.assertAlmostEqual(exact["differenceLu"], 6.02, delta=.02)

    def test_filter_tails_do_not_turn_a_digitally_silent_cue_into_a_reply_or_a_backing(self):
        # A K-weighted tail survives even a 20 ms fade. At non-native rates,
        # an abrupt release also leaves resampling energy in the next window.
        for rate, fade in ((RATE, 20), (44100, 0), (96000, 0)):
            with self.subTest(rate=rate, fade=fade):
                n = rate // 10
                t = np.arange(2*n)/rate
                phrase = .15*np.sin(2*np.pi*130*t + (.23 if not fade else 0))
                phrase[n:] = 0
                if fade:
                    phrase[n-rate*fade//1000:n] *= np.linspace(1, 0, rate*fade//1000)
                tone = .1*np.sin(2*np.pi*440*t)
                full, cut, total = (self.root / f"{tag}-{rate}.wav" for tag in ("full", "cut", "total"))
                for path, x in ((full, tone), (cut, phrase), (total, tone+phrase)):
                    sf.write(path, x, rate, subtype="FLOAT")
                for options in ((), ("--range", .1, .15)):
                    for voice, backing in ((cut, full), (full, cut)):
                        rows = cli(mix, total, "--vocal", voice, "--backing", backing,
                                   "--step", .05, *options)["vocalMinusBacking"]
                        row = next(r for r in rows if r["seconds"] == [.1, .15])
                        self.assertEqual(row["active"], float(voice == full))
                        for key in ("differenceLu", "bandsDb", "backingLouderShare"):
                            self.assertIsNone(row[key])
                        if backing == cut:
                            self.assertIn("伴奏", row["issue"])
                # A second, active layer must survive the first layer's rest.
                stacked = cli(mix, total, "--vocal", cut, full, "--backing", full,
                              "--step", .05)["vocalMinusBacking"][2]
                self.assertEqual(stacked["active"], 1.)
                self.assertIsNotNone(stacked["differenceLu"])

    def test_an_exposed_voice_has_no_relative_level_even_without_the_call_option(self):
        t = np.arange(RATE//10)/RATE
        x = np.sin(2*np.pi*440*t)*.1
        voice = Clip(np.column_stack((x, -x)), 13.25)
        silent = Clip(np.zeros_like(voice.samples), voice.start)
        for required in (False, True):
            row, = mix.balance(voice, silent, [("reply", 13.25, 13.35)], require_backing=required)
            self.assertEqual(row["active"], 1)
            self.assertEqual(row["frames50ms"], 2)
            self.assertIn("伴奏", row["issue"])
            for key in ("differenceLu", "bandsDb", "backingLouderShare"):
                self.assertIsNone(row[key])

    def test_fractional_common_end_reports_the_unmeasured_tail_instead_of_padding_a_hop(self):
        # The 44.1 kHz source's nearest boundary is 2.268 us earlier. The
        # nominal 100 ms viewport therefore contains only one common frame.
        x = np.arange(44100)/44100
        voice = self.root / "late-reply.wav"
        sf.write(voice, .2*np.sin(2*np.pi*640*x)*(x >= .152), 44100, subtype="FLOAT")
        bed = self.wav("bed.wav", .1*np.sin(2*np.pi*640*np.arange(RATE)/RATE))
        args = (bed, "--vocal", voice, "--backing", bed, "--range", .101)
        short, one, two = (cli(mix, *args, end)["vocalMinusBacking"][0] for end in (.151, .201, .20102))
        self.assertEqual(short["frames50ms"], 0)
        self.assertIsNone(short["active"])
        self.assertIn("50 ms", short["issue"])
        self.assertEqual(one["commonSeconds"], [.101, .200997732])
        self.assertEqual((one["frames50ms"], one["active"]), (1, 0.))
        self.assertEqual(short["tailMs"], one["tailMs"])
        self.assertAlmostEqual(one["tailMs"], 49.997732, places=6)
        self.assertEqual((two["frames50ms"], two["active"]), (2, .5))
        self.assertLess(two["tailMs"], .03)
        self.assertIsNotNone(two["differenceLu"])

    def test_a_short_cli_range_is_not_silently_dropped(self):
        path = self.wav("短句.wav", np.sin(2*np.pi*997*np.arange(RATE)/RATE)*.1)
        for length in (.04, .08):
            report = cli(mix, path, "--vocal", path, "--backing", path, "--origin", 20,
                         "--range", 20.5, 20.5+length)
            row, = report["vocalMinusBacking"]
            self.assertEqual(row["seconds"], [20.5, 20.5+length])
            self.assertEqual(row["differenceLu"], None if length < .05 else 0.)

    def test_two_partial_tracks_do_not_compare_different_syllables(self):
        samples = np.ones((RATE, 2)) * .05
        row, = mix.balance(Clip(samples, 0), Clip(samples, .05), [("前", 0., .1)])
        self.assertIsNone(row["differenceLu"])
        for key in ("frames50ms", "commonSeconds", "tailMs"):
            self.assertIsNone(row[key])
        self.assertIn("覆盖", row["issue"])

    def test_timed_phrases_respect_the_mix_window_and_report_shorter_stems(self):
        samples = np.sin(2*np.pi*997*np.arange(RATE)/RATE)*.1
        full = self.wav("full.wav", samples)
        half = self.wav("half.wav", samples[:RATE//2])
        events = [Syllable(0, "あ", (("a", 10.1, 10.2),)),
                  Syllable(1, "お", (("o", 10.5, 10.6),)),
                  Syllable(2, "え", (("e", 10.9, 11+1/RATE),))]
        with patch.object(mix, "syllables", return_value=events):
            report = cli(mix, full, "--vocal", full, "--backing", half, "--origin", 10,
                         "--groups", "groups", "--phones", "phones", "--track", "voice")
        first, second = report["vocalMinusBacking"]
        self.assertEqual((first["text"], second["text"]), ("あ", "お"))
        self.assertEqual(first["differenceLu"], 0.)
        self.assertIn("覆盖", second["issue"])

    def test_step_uses_the_whole_mix_even_when_the_backing_has_already_ended(self):
        tone = np.sin(2*np.pi*997*np.arange(RATE)/RATE)*.1
        total = self.wav("整段.wav", tone*1.5)
        lead = self.wav("人声.wav", tone)
        bed = self.wav("前半伴奏.wav", tone[:RATE//2]/2)
        args = (total, "--vocal", lead, "--backing", bed, "--origin", 10, "--step", .25)
        for options in ((), ("--range", 10, 11)):
            with patch.object(sf.SoundFile, "read", autospec=True, side_effect=sf.SoundFile.read) as reads:
                rows = cli(mix, *args, *options)["vocalMinusBacking"]
            self.assertEqual(reads.call_count, 3)
            self.assertEqual([r["seconds"] for r in rows],
                             [[10, 10.25], [10.25, 10.5], [10.5, 10.75], [10.75, 11]])
            for row in rows[:2]:
                self.assertAlmostEqual(row["differenceLu"], 6.02, delta=.02)
            for row in rows[2:]:
                self.assertIn("覆盖", row["issue"])
                self.assertIsNone(row["active"])
        row, = cli(mix, *args, "--range", 10.5, 10.65)["vocalMinusBacking"]
        self.assertEqual(row["seconds"], [10.5, 10.65])
        self.assertIn("覆盖", row["issue"])
        self.reject(mix, total, "--vocal", lead, bed, "--backing", bed, hint="分轨长度")

    def test_coverage_and_complete_frames_are_decided_on_the_source_clock(self):
        origin = 17.25
        for rate, frames, offset, duration, issue in (
            # One missing source sample disappears after conversion to 48 kHz.
            (96000, 9599, 0, .1, "覆盖"),
            (96000, 9600, 0, .1, None),
            # A rounded-up partial hop still lacks a complete 50 ms frame.
            (96000, 4799, 0, .05 - 1/96000, "50 ms"),
            # Both ends round down natively but up on the 48 kHz grid.
            (44100, 2205, .49/44100, .05, None),
            (44100, 4410, .49/44100, .1, None),
        ):
            with self.subTest(rate=rate, frames=frames, offset=offset, duration=duration):
                tone = np.sin(2*np.pi*997*np.arange(rate)/rate)*.1
                total, lead, bed = (self.root / name for name in ("总混.wav", "主唱.wav", "伴奏.wav"))
                sf.write(total, tone*1.5, rate, subtype="FLOAT")
                sf.write(lead, tone, rate, subtype="FLOAT")
                sf.write(bed, tone[:frames]/2, rate, subtype="FLOAT")
                events = [Syllable(0, "か", (("a", origin+offset, origin+offset+duration),))]
                with patch.object(mix, "syllables", return_value=events):
                    row, = cli(mix, total, "--vocal", lead, "--backing", bed, "--origin", origin,
                               "--groups", "g", "--phones", "p", "--track", "V")["vocalMinusBacking"]
                if issue:
                    self.assertIn(issue, row["issue"])
                    self.assertIsNone(row["differenceLu"])
                else:
                    self.assertAlmostEqual(row["differenceLu"], 6.02, delta=.02)

    def test_one_missing_native_sample_in_a_stack_is_not_filled_by_another_track(self):
        tone = .08*np.sin(2*np.pi*640*np.arange(9600)/96000)
        a, b, bed, total = (self.root / f"stack-{i}.wav" for i in range(4))
        for path, data in ((a, tone), (b, tone[:-1]), (bed, tone), (total, 3*tone)):
            sf.write(path, data, 96000, subtype="FLOAT")
        with patch.object(sf.SoundFile, "read", autospec=True, side_effect=sf.SoundFile.read) as reads:
            head, tail = cli(mix, total, "--vocal", a, b, "--backing", bed, "--step", .05)["vocalMinusBacking"]
        self.assertEqual(reads.call_count, 4)
        self.assertAlmostEqual(head["differenceLu"], 6.02, delta=.02)
        self.assertIn("覆盖", tail["issue"])
        self.assertIsNone(tail["active"])

    def test_native_rates_share_a_single_analysis_interval_after_cropping(self):
        paths = []
        for rate, scale in ((48000, .15), (44100, .1), (96000, .05)):
            path = self.root / f"crop-{rate}.wav"
            sf.write(path, scale*np.sin(2*np.pi*997*np.arange(rate)/rate), rate, subtype="FLOAT")
            paths.append(path)
        total, voice, bed = paths
        origin = 13 + .4/48000
        row, = cli(mix, total, "--vocal", voice, "--backing", bed, "--origin", origin,
                   "--range", origin+.1, origin+.15)["vocalMinusBacking"]
        self.assertEqual(row["seconds"], [13.1, 13.15])
        self.assertAlmostEqual(row["differenceLu"], 6.02, delta=.02)
        # One 96 kHz sample spans zero samples of the 44.1 kHz source.
        row, = cli(mix, bed, "--vocal", voice, "--backing", total,
                   "--range", 0, 1/96000)["vocalMinusBacking"]
        self.assertIn("50 ms", row["issue"])

    def test_range_does_not_turn_invalid_sources_into_absent_parts(self):
        main = self.wav("mix.wav", np.ones(RATE)*.05)
        empty = self.wav("empty.wav", np.zeros(0))
        bad = self.wav("bad.wav", np.full(RATE, np.inf))
        for path, hint in ((empty, "不含"), (bad, "非有限")):
            self.reject(mix, main, "--vocal", main, "--backing", path, "--range", .02, .08, hint=hint)
        with self.assertRaisesRegex(ValueError, "不含"):
            mix.mixed([main], 0, 1, 2)
        self.reject(mix, main, "--vocal", main, "--backing", main, "--step", .5/RATE, hint="--step")

    def test_rounded_up_last_sample_does_not_complete_a_loudness_block(self):
        signal = .1*np.sin(2*np.pi*997*np.arange(38400)/96000)
        for n in (38399, 38400):
            path = self.root / f"block-{n}.wav"
            sf.write(path, np.column_stack((signal[:n], signal[:n])), 96000, subtype="FLOAT")
            levels = cli(mix, path)["loudness"]
            self.assertEqual(levels, studio.meter(path)["loudness"])
            self.assertEqual(levels["integratedLufs"] is None, n == 38399)

    def test_invalid_clocks_fail_before_reading(self):
        for option in (("--origin", "nan"), ("--range", 0, "inf"), ("--step", "nan")):
            self.reject(mix, "missing.wav", *option, hint=option[0])
