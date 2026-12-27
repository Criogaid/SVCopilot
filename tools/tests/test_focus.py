"""Joint short-window evidence on local synthetic clips. No host or model."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from tools.production_files import digest
from tools.tests.audio_fixtures import AUDIO, RATE, AudioCase, cli, timing

if TYPE_CHECKING or AUDIO:
    import numpy as np
    import soundfile as sf

    from tools.audio import changes


class FocusTests(AudioCase):
    def pair(self):
        # The first vowel continues into the labelled /k/. The actual burst
        # at .275 is unchanged. Labels and strong interval have different roles.
        t = np.arange(RATE) / RATE
        pulse = (t >= .275) & (t < .290)
        carrier = np.sin(2*np.pi*400*t)
        a = .4*np.sin(2*np.pi*3200*t)*pulse + .12*carrier*((t < .2) | (t >= .3))
        b = a + .12*carrier*((t >= .2) & (t < .24))
        return self.wav("A.wav", a), self.wav("B.wav", b)

    def bound(self, wav, rows):
        f = wav.with_suffix(".json")
        f.write_text(json.dumps(dict(source=wav.name, sha256=digest(wav), frames=rows)), encoding="utf8")
        return f

    def test_same_thirds_and_attack_can_hide_a_shift_of_energy_inside_the_vowel(self):
        # Opposite channels must not cancel. Every 200 ms contains the same
        # amount of energy. A common burst sets a misleading maximum.
        def sound(name, shift, gain):
            y = np.zeros(3*RATE//5)
            y[:RATE//200] = .5
            for i in range(3):
                start = i*RATE//5 + int(shift*RATE)
                y[start:start+RATE//20] = .2
            return self.wav(name, gain*np.column_stack([y, -y]))
        a = sound("early.wav", .020, 1.0)
        b = sound("late.wav", .130, 1.0)
        a2 = sound("quieter.wav", .020, .5)
        report = cli(changes, a, b, "--repeat", a2, "--origin", 84.25, "--focus", 84.25, 84.85)
        rows = report["focus"]["windows"][0]["views"]
        for key in ("rmsDb", "thirdsDb", "strongest5ms"):
            self.assertEqual(rows["A"][key], rows["B"][key])
        self.assertEqual(rows["A"]["energyCenterMs"], rows["A2"]["energyCenterMs"])
        self.assertGreater(rows["B"]["energyCenterMs"]-rows["A"]["energyCenterMs"], 80)
        self.assertAlmostEqual(rows["A"]["strongest60ms"]["start"], 84.25)
        self.assertGreater(rows["B"]["strongest60ms"]["start"], 84.35)

    def test_energy_center_is_relative_to_actual_window_and_not_a_sounding_instant(self):
        rate = 44100
        equal = self.root / "even.wav"
        gap = self.root / "centerGap.wav"
        y = np.ones(rate//2)*.125
        sf.write(equal, y, rate, subtype="FLOAT")
        y[rate//5:3*rate//10] = 0
        sf.write(gap, y, rate, subtype="FLOAT")
        a,b,c = cli(changes, equal, gap, "--origin", 59, "--focus", 59, 59.5,
                    "--focus", 59.2, 59.25, "--focus", 59.015, 59.017)["focus"]["windows"]
        for row in a["views"].values():
            self.assertEqual(row["energyCenterMs"], 250)
        self.assertEqual(b["views"]["A"]["energyCenterMs"], 25)
        self.assertIsNone(b["views"]["B"]["energyCenterMs"])
        self.assertIsNone(b["views"]["A"]["strongest60ms"])
        self.assertIsNone(c["views"]["A"]["energyCenterMs"])

    def test_same_table_and_spectrum_at_burst_despite_previous_vowel_extension(self):
        a, b = self.pair()
        timed = timing(self.root)
        focus = cli(changes, a, b, *timed, "--b-timing", timed[1], timed[3], "--range", .15, .39,
                    "--focus", .2, .3, "--focus", .2, .24, "--focus", .27, .3)["focus"]
        phone, left, burst = focus["windows"]
        self.assertEqual(phone["views"]["A"]["phones"], phone["views"]["B"]["phones"])
        self.assertGreater(phone["deltaDb"]["B-A"]["rmsDb"], .5)
        self.assertEqual(phone["deltaDb"]["B-A"]["highDb"], 0)
        self.assertIsNone(left["views"]["A"]["rmsDb"])
        self.assertIsNone(left["deltaDb"]["B-A"]["rmsDb"])
        self.assertEqual(burst["deltaDb"]["B-A"], dict(rmsDb=0, highDb=0))
        self.assertGreaterEqual(burst["views"]["B"]["strongest5ms"]["start"], .275)
        self.assertEqual(focus["sources"]["A"]["sha256"], digest(a))

    def test_independent_phone_tables_can_move_without_level_moving(self):
        a, b = self.pair()
        timed = timing(self.root)
        doc = json.loads(timed[3].read_text(encoding="utf8"))
        doc["歌"][0]["phonemes"][0]["end"] = doc["歌"][0]["phonemes"][1]["start"] = .29
        other = self.root / "B-timing.json"
        other.write_text(json.dumps(doc), encoding="utf8")
        args = [a, b, *timed, "--focus", .29, .3]
        row = cli(changes, *args, "--b-timing", timed[1], other)["focus"]["windows"][0]
        self.assertEqual(row["views"]["A"]["phones"][0][2], "k")
        self.assertEqual(row["views"]["B"]["phones"][0][2], "a")
        self.assertEqual(row["views"]["A"]["rmsDb"], row["views"]["B"]["rmsDb"])
        self.assertNotIn("phones", cli(changes, *args)["focus"]["windows"][0]["views"]["B"])

    def test_clock_and_pitch_are_bound_and_silence_or_thresholds_stay_blank(self):
        a, b = self.pair()
        rows = [[.19+i*.01, 60, .55 if i==4 else .9] for i in range(15) if i!=3]
        x, y = self.bound(a, rows), self.bound(b, rows)
        args = [a, b, "--origin", 10, "--range", 10.1, 10.4, "--focus", 10.20, 10.24]
        result = cli(changes, *args, "--f0", x, y)
        obs = result["focus"]["windows"][0]["views"]
        self.assertEqual(obs["A"]["pitch"]["valid"], 0)
        self.assertEqual(obs["B"]["pitch"]["valid"], 2)
        self.assertEqual(obs["B"]["pitch"]["expected"], 4)
        self.assertEqual([p[:2] for p in obs["B"]["pitch"]["frames"]],
                         [[10.20, 60], [10.21, 60], [10.23, None]])
        self.assertIsNone(obs["A"]["strongest5ms"])
        self.assertIsNone(obs["A"]["thirdsDb"])
        self.reject(changes, *args, "--f0", y, x, hint="来源")
        self.reject(changes, *args, "--f0", x, hint="各给一份")
        y.write_text(json.dumps(rows), encoding="utf8")
        self.reject(changes, *args, "--f0", x, y, hint="--bound")

    def test_independent_repeat_keeps_all_three_deltas_and_each_channels_energy(self):
        t = np.arange(44100)/44100
        tone = .05*np.sin(2*np.pi*3500*t)
        def take(name, gain):
            f = self.root/name
            sf.write(f, np.column_stack((tone, -tone))*gain, 44100, subtype="FLOAT")
            return f
        a, b, a2 = take("1.wav", 1), take("2.wav", np.where(t<.2, .5, 2)[:,None]), take("3.wav", 2)
        args = [a, b, "--repeat", a2, "--focus", .1,.4, "--focus", .2, .3]
        out = cli(changes, *args, "--repeat-kind", "resynthesis")
        windows = out["focus"]["windows"]
        self.assertEqual(out["focus"]["repeatKind"], "resynthesis")
        self.assertEqual(out["focus"]["sampleRate"], 44100)
        early, mid, tail = windows[0]["views"]["B"]["thirdsDb"]
        self.assertAlmostEqual(mid-early, 12.04, delta=.02)
        self.assertEqual(mid, tail)
        delta = windows[1]["deltaDb"]
        self.assertAlmostEqual(delta["B-A"]["rmsDb"], 6.02, delta=.01)
        self.assertAlmostEqual(delta["A2-A"]["highDb"], 6.02, delta=.01)
        self.assertEqual(delta["B-A2"]["rmsDb"], 0)
        self.assertEqual(cli(changes,*args)["focus"]["repeatKind"], "unspecified")

    def test_spectrum_conserves_power_even_for_partial_frames_and_stereo(self):
        from tools.audio.common import spectrum
        rng = np.random.default_rng(83)
        for size in (441, 480, 2048):
            for length in (1, 100, size, size + 2, 4001):
                data = rng.normal(size=(length,2))
                _, energy = spectrum(data, size)
                self.assertAlmostEqual(float(energy.sum()), float(np.mean(data**2)), places=10)

    def test_high_band_includes_last_partial_window_and_preserves_shifted_burst(self):
        t = np.arange(round(.014*RATE))/RATE
        carrier = np.sin(2*np.pi*3200*t)
        a = self.wav("start.wav", .01*carrier)
        b = self.wav("tail.wav", (.01+.45*(t>=.01))*carrier)
        out = cli(changes,a,b,"--focus",0,.014)["focus"]["windows"][0]
        self.assertGreater(out["deltaDb"]["B-A"]["highDb"], 25)
        pulse = np.where(t<.0025,carrier,0)
        c, d = self.wav("c.wav",pulse), self.wav("d.wav",np.roll(pulse,round(.004*RATE)))
        out = cli(changes,c,d,"--focus",0,.014)["focus"]["windows"][0]
        self.assertAlmostEqual(out["deltaDb"]["B-A"]["highDb"],0,delta=.12)

    def test_audio_at_fractional_end_and_brightness_at_release(self):
        from tools.audio.common import Clip
        from tools.audio.prosody import _acoustics
        t = np.arange(round(.2*RATE))/RATE
        tone = .1*np.sin(2*np.pi*400*t)+.02*np.sin(2*np.pi*3200*t)
        clip = Clip(np.column_stack((tone,tone)), .7)
        self.assertIsNotNone(_acoustics(clip, .7, .9))
        a = _acoustics(clip,.7,.76)
        clip.samples[(t>=.045)&(t<.06)] *= 0.5
        clip.samples[:,0] += .4*np.sin(2*np.pi*3200*t)*(t>=.045)
        b = _acoustics(clip,.7,.76)
        self.assertGreater(b["brightnessDb"]-a["brightnessDb"],10)

    def test_signal_and_table_are_rechecked_after_decoding(self):
        from unittest.mock import patch

        a, b = self.pair()
        timed = timing(self.root)
        original = changes.compare
        for source in (a, timed[1], timed[3]):
            output = self.root/"stale.json"
            def replace_file(*args, **kwargs):
                result = original(*args, **kwargs)
                source.write_bytes(source.read_bytes()+b" ")
                return result

            with patch.object(changes, "compare", side_effect=replace_file):
                self.reject(changes, a,b,*timed,"--focus",.2,.3,"-o",output,hint="测量期间改变")
            self.assertFalse(output.exists())

    def test_incomplete_energy_cells_and_misaligned_grids_cannot_support_a_pair(self):
        a,b = self.pair()
        x = self.bound(a, [[.2, 68, .95]])
        y = self.bound(b, [[.203, 68, .95]])
        args = [a,b,"--f0",x,y,"--focus",.2,.22,"--focus",.2,.20005,"--focus",.195,.205]
        body, short, edge = cli(changes,*args)["focus"]["windows"]
        self.assertFalse(body["samePitchGrid"])
        self.assertEqual(body["views"]["A"]["pitch"]["valid"], 0)
        self.assertEqual(body["views"]["B"]["pitch"]["valid"], 1)
        self.assertEqual(short["views"]["A"]["pitch"]["valid"], 0)
        self.assertEqual(edge["views"]["B"]["pitch"]["valid"], 0)
        self.assertIsNone(edge["views"]["A"]["pitch"]["frames"][0][3])

    def test_window_on_native_grid_and_subsample_time_shift_match(self):
        for rate in (22050,44100,48000):
            a,b=(self.root/f"{c}{rate}.wav" for c in "ab")
            for file in a,b:
                sf.write(file, np.full(rate, .1), rate)
            begin = 179/rate
            x,y=(self.bound(f,[[begin+i*.01,65,.9] for i in range(5)]) for f in (a,b))
            move = .000001 if rate!=22050 else .00000001
            result = cli(changes,a,b,"--focus",begin,begin+.03,
                         "--focus",begin+move,begin+.03+move,"--f0",x,y)
            one,two = [r["views"]["A"]["pitch"] for r in result["focus"]["windows"]]
            self.assertEqual(one,two)
            self.assertEqual((one["expected"],one["valid"]),(3,3))

    def test_identity_uses_original_pcm_lengths(self):
        a,b=(self.root/f"length-{c}.wav" for c in "ab")
        sf.write(a, np.zeros(95999), 96000)
        sf.write(b, np.zeros(96000), 96000)
        self.assertFalse(cli(changes,a,b)["identical"])

    def test_flat_wave_reports_tied_peaks_instead_of_a_moving_accent(self):
        tone = np.sin(2*np.pi*400*np.arange(RATE)/RATE)
        a,b = (self.wav(f"flat-{gain}.wav", gain*tone) for gain in (.1,.3))
        row = cli(changes,a,b,"--focus",0,.2)["focus"]["windows"][0]
        for item in row["views"].values():
            self.assertEqual(item["strongest5ms"]["start"],0.)
            self.assertEqual(item["strongest5ms"]["lastEquivalent"],.195)

    def test_cropped_trace_endpoint_cannot_use_samples_from_next_vowel(self):
        a,b = self.pair()
        tables = []
        for wav in (a,b):
            table = self.bound(wav, [[i/100,65,.8] for i in range(5)])
            data = json.loads(table.read_text(encoding="utf8"))
            data["coverage"] = dict(sampleRate=RATE,sourceFrames=RATE,first=0,last=round(RATE*.04))
            table.write_text(json.dumps(data),encoding="utf8")
            tables.append(table)
        result = cli(changes,a,b,"--focus",.03,.05,"--f0",*tables)["focus"]
        for name in ("A","B"):
            pitch = result["windows"][0]["views"][name]["pitch"]
            self.assertEqual(pitch["expected"],2)
            self.assertEqual(pitch["valid"],1)
            self.assertEqual(pitch["frames"][1][:2],[.04,None])
            self.assertIsNotNone(pitch["frames"][1][3])
            self.assertEqual(result["sources"][name]["f0Coverage"]["last"],round(RATE*.04))

    def test_short_and_incomplete_windows_do_not_invent_spectral_deltas(self):
        a, b = self.pair()
        row = cli(changes,a,b,"--focus",.200,.203)["focus"]["windows"][0]
        self.assertIsNone(row["views"]["B"]["highDb"])
        self.assertIsNone(row["views"]["B"]["strongest5ms"])
        self.assertIsNone(row["deltaDb"]["B-A"]["highDb"])
        self.reject(changes, a,b, "--range", .23,.5, "--focus", .2,.25, hint="完整")
        self.reject(changes, a,b, "--focus", 0.,1.01, hint="完整")
        self.reject(changes, a,b, "--focus", .2,.2, hint="递增")
        self.reject(changes, a,b, "--focus", .2,.3, "--repeat-kind", "export", hint="--repeat")
