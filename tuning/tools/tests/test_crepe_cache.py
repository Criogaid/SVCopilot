"""Offline CREPE cache checks with synthetic frames and WAV files."""

from __future__ import annotations

import io
import json
import math
import multiprocessing
import sys
import unittest
from contextlib import redirect_stderr
from functools import cached_property
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import Mock, patch

from tools import f0_gestures, pitch_frames
from tools.tests.audio_fixtures import RATE, VOCAL, AudioCase, harmonic

if TYPE_CHECKING:
    from multiprocessing.synchronize import Event

if TYPE_CHECKING or VOCAL:
    import numpy as np
    import soundfile as sf
    import torch
    import torchaudio
    import torchcrepe

    from tools.audio import common, crepe_cache, crepe_pitch as cli
    from tools.audio.crepe_pitch import crepe_pitch


def direct_pitch(signal: torch.Tensor, *, leaps: bool = False, network=None) -> list[list[float | None]]:
    """Reference path before frame caching, including torchcrepe's pitch dither."""
    np.random.seed(0)
    decoder = torchcrepe.decode.weighted_argmax if leaps else torchcrepe.decode.viterbi
    with patch.object(torchcrepe.core, "infer", network or probabilities):
        pitch, periodicity = torchcrepe.predict(signal, 16000, 160, 100, 1400, "full", decoder,
                                               device="cpu", return_periodicity=True)
    confidence = torchcrepe.filter.median(periodicity, 3)[0].numpy()
    hz = torchcrepe.filter.mean(pitch, 3)[0].numpy()
    return [[i / 100, round(float(69 + 12 * np.log2(f / 440)), 3) if float(p) > 0.35 else None, float(p)]
            for i, (f, p) in enumerate(zip(hz, confidence, strict=True))]


def fake_infer(frames: torch.Tensor, model: str) -> torch.Tensor:
    if model != "full":
        raise AssertionError(model)
    return frames[:, :360].clone()


def probabilities(frames: torch.Tensor, model: str, device: str = "cpu", embed: bool = False) -> torch.Tensor:
    """同一假网络供一次性预测和缓存分批调用，逐帧给出不同的概率。"""
    if device != "cpu" or embed:
        raise AssertionError((device, embed))
    return fake_infer(frames.float(), model).sigmoid()


def resampled(samples: np.ndarray) -> torch.Tensor:
    # 与 FLOAT WAV 落盘再读出的精度一致。
    signal = torch.tensor(samples.astype("float32"), dtype=torch.float64)[None]
    return torchaudio.functional.resample(signal, RATE, 16000)


def hold_inference(cache: Path, entered: Event, release: Event) -> None:
    """Pause the first process after its cache miss, before it has written anything."""
    crepe_cache.CACHE = cache
    frames = torch.eye(3, 1024)

    def compute(batch: torch.Tensor, model: str) -> torch.Tensor:
        torch.testing.assert_close(batch, frames)
        entered.set()
        if not release.wait(30):
            raise TimeoutError("The waiting process did not release the network")
        return fake_infer(batch, model)

    network = Mock(side_effect=compute)
    with patch.object(crepe_cache, "torchcrepe", infer=network):
        torch.testing.assert_close(crepe_cache.infer(frames), frames[:, :360])
        network.assert_called_once()


@unittest.skipUnless(VOCAL, "Requires torchcrepe and its PyTorch dependencies")
class CrepeCacheTests(AudioCase):
    @cached_property
    def network(self) -> Mock:
        return Mock(side_effect=fake_infer)

    def setUp(self):
        self.addCleanup(np.random.set_state, np.random.get_state())
        _ = self.enterContext(patch.object(crepe_cache, "CACHE", self.root / f"{self.id()}.sqlite"))
        # torchcrepe stores the loaded model on infer itself. Replace only the cache's module reference.
        _ = self.enterContext(patch.object(crepe_cache, "torchcrepe", infer=self.network))

    def inferred_frames(self, count: int) -> torch.Tensor:
        batches = [call.args[0] for call in self.network.call_args_list]
        self.assertEqual(sum(map(len, batches)), count)
        for batch in batches:
            self.assertLessEqual(len(batch), crepe_cache.BATCH)
        return torch.cat(batches)

    def test_cold_and_hot_pitch_match_predict_and_share_frames_between_decoders(self):
        samples = np.random.default_rng(1).normal(0, 0.01, RATE)
        samples[:3 * RATE // 4] += harmonic(220)[:3 * RATE // 4]
        path = self.wav("歌.wav", samples)
        signal = resampled(samples)
        expected = direct_pitch(signal)
        self.network.side_effect = probabilities
        np.random.seed(0)
        self.assertEqual(crepe_pitch(path), expected)
        _ = self.inferred_frames(len(expected))

        self.network.reset_mock()
        np.random.seed(0)
        self.assertEqual(crepe_pitch(path), expected)
        leaps = direct_pitch(signal, leaps=True)
        np.random.seed(0)
        self.assertEqual(crepe_pitch(path, leaps=True), leaps)
        self.network.assert_not_called()

    def test_local_full_model_matches_predict_frame_for_frame(self):
        # One batch, no duplicate frames. Keep the same float64 preprocessing
        # and cast just the network input, as in the cached inference path.
        samples = harmonic(220)[:RATE // 10] + np.random.default_rng(7).normal(0, .001, RATE // 10)
        path = self.wav("模型.wav", samples)
        with patch.dict(vars(torchcrepe.infer)), torch.random.fork_rng(devices=[]):
            torchcrepe.load.model("cpu", "full")
            model = torchcrepe.infer.model

            def uncached(frames, capacity, device, embed):
                self.assertEqual((capacity, device, embed), ("full", "cpu", False))
                return model(frames.float())

            self.network.side_effect = torchcrepe.infer
            expected = direct_pitch(resampled(samples), network=uncached)
            self.assertTrue(any(midi is not None for _, midi, _ in expected))
            np.random.seed(0)
            self.assertEqual(crepe_pitch(path), expected)
            self.network.assert_called_once()
            self.network.reset_mock()
            np.random.seed(0)
            self.assertEqual(crepe_pitch(path), expected)
            self.network.assert_not_called()

    def test_serialized_periodicity_preserves_strict_comparisons(self):
        path = self.wav("临界.wav", harmonic(220)[:1920])
        self.network.side_effect = probabilities
        for threshold, q in (
            (.35, torch.tensor([[math.nextafter(.35, 0), .35, math.nextafter(.35, 1), .351, .8]],
                               dtype=torch.float64)),
            (.1, torch.tensor([[.09, .1, .11, .125, .5]], dtype=torch.float32)),
        ):
            with self.subTest(threshold=threshold), patch.object(torchcrepe.filter, "median", return_value=q):
                rows = json.loads(json.dumps(crepe_pitch(path, threshold=threshold)))
                confidence = q[0].tolist()
                voiced = [p > threshold for p in confidence]
                self.assertEqual([r[2] for r in rows], confidence)
                self.assertEqual([r[1] is not None for r in rows], voiced)
                dry = f0_gestures.dry(rows, 0, .01, threshold)
                self.assertEqual([m is not None for m in dry.midi], voiced)

    def test_fractional_slice_starts_at_the_source_sample_for_both_readers(self):
        path = self.wav("半样格.wav", harmonic(220))
        self.network.side_effect = probabilities
        window = common.read_window(path, origin=12.75, pitch=True)
        for sample in (1001.25, 1002.5, 1003.5):
            with self.subTest(sample=sample):
                start, end = sample/RATE, (sample+1920)/RATE
                native, cached = {}, {}
                np.random.seed(0)
                cold = crepe_pitch(path, start, end, coverage=native)
                np.random.seed(0)
                self.assertEqual(cold, crepe_pitch(path, start, end, window=window, coverage=cached))
                self.assertEqual(native, cached)
                self.assertEqual(native, dict(sampleRate=RATE, sourceFrames=RATE,
                                              first=round(sample), last=round(sample)+1920))
                # Match Window.file_slice's existing round-to-even policy.
                expected = [(round(sample)+480*i)/RATE for i in range(5)]
                self.assertEqual([r[0] for r in cold], expected)
                dry = f0_gestures.dry(cold, 12.75, .01, .35)
                self.assertEqual(dry.times, [round(12.75+t, 9) for t in expected])

    def run_cli(self, source, output, *args, fails=False):
        error = io.StringIO()
        with patch.object(sys, "argv", ["crepe_pitch", str(source), str(output), *args]), redirect_stderr(error):
            if fails:
                with self.assertRaises(SystemExit) as stopped:
                    cli.main()
                self.assertEqual(stopped.exception.code, 2)
            else:
                cli.main()
        return error.getvalue()

    def test_bound_and_bare_cli_are_identical_and_never_overwrite(self):
        path = self.wav("裁窗原音.wav", harmonic(220)[:RATE // 2])
        self.network.side_effect = probabilities
        options = ("--start", ".00373", "--end", ".19373", "--bin-centers")
        bare, bound = self.root/"裸表.json", self.root/"音源表.json"
        with patch.object(cli, "digest", wraps=cli.digest) as hashed:
            self.run_cli(path, bare, *options)
            hashed.assert_not_called()
            self.network.reset_mock()
            self.run_cli(path, bound, *options, "--bound")
            hashed.assert_called_once_with(path)
        self.network.assert_not_called()
        rows = json.loads(bare.read_text(encoding="utf-8"))
        self.assertIsInstance(rows, list)
        self.assertEqual(rows[0][0], round(.00373 * RATE) / RATE)
        stored = json.loads(bound.read_text(encoding="utf-8"))
        original = crepe_pitch(path, .00373, .19373)
        self.network.assert_not_called()
        self.assertEqual(stored, {"source": str(path.resolve()), "sha256": sha256(path.read_bytes()).hexdigest(),
                                  "viterbiBins": list(original.viterbi_bins),
                                  "frames": rows, "coverage": {"sampleRate": RATE, "sourceFrames": RATE//2,
                                                              "first": 179, "last": 9299}})
        self.assertTrue(pitch_frames.frames(bound, path)[1]["matched"])
        for output in (bare, bound, path):
            before = output.read_bytes()
            with patch.object(cli, "crepe_pitch", side_effect=AssertionError("existing output")):
                self.assertIn(output.name, self.run_cli(path, output, *options, fails=True))
            self.assertEqual(output.read_bytes(), before)

    def test_bound_window_keeps_the_decoder_tail_but_not_as_the_following_note(self):
        path = self.wav("后一个字.wav", harmonic(220)[:RATE//4])
        table = self.root/"前一个字.json"
        self.network.side_effect = probabilities
        self.run_cli(path, table, "--bound", "--start", ".05", "--end", ".09")
        original = table.read_bytes()
        raw, binding = pitch_frames.frames(table, path)
        np.random.seed(0)
        self.assertEqual(raw, crepe_pitch(path, .05, .09))
        self.assertEqual([r[0] for r in raw], [.05, .06, .07, .08, .09])
        self.assertTrue(all(row[1] is not None for row in raw))
        self.assertEqual(binding["coverage"], dict(sampleRate=RATE, sourceFrames=12000, first=2400, last=4320))
        covered, _ = pitch_frames.frames(table, path, full_hop=True)
        self.assertEqual(covered, raw[:-1]+[[.09, None, raw[-1][2]]])
        dry = f0_gestures.dry(covered, 12, .01, .35)
        self.assertEqual([dry.midi[i] for i in dry.cut(12.09, 12.10)], [None])
        self.assertEqual(table.read_bytes(), original)

    def test_native_end_is_actual_even_without_a_crop_or_with_a_request_past_eof(self):
        # 881 samples at 22.05 kHz are just short of 40 ms. Resampling to 16 kHz
        # rounds up to 640 samples, so the decoder returns five centres, not four.
        rate = 22050
        path = self.root/"尾部.wav"
        sf.write(path, np.sin(math.tau*220*np.arange(881)/rate), rate, subtype="FLOAT")
        self.network.side_effect = probabilities
        for name, options in (("whole", []), ("clamped", ["--end", "8"])):
            with self.subTest(name=name):
                table = self.root/f"{name}.json"
                self.run_cli(path, table, "--bound", *options)
                raw, binding = pitch_frames.frames(table, path)
                self.assertEqual(binding["coverage"], dict(sampleRate=rate, sourceFrames=881, first=0, last=881))
                self.assertEqual([r[0] for r in raw], [0, .01, .02, .03, .04])
                self.assertTrue(all(r[1] is not None for r in raw))
                covered, _ = pitch_frames.frames(table, path, full_hop=True)
                self.assertEqual(covered, raw[:3]+[[t, None, q] for t, _, q in raw[3:]])

    def test_nonfinite_samples_include_the_windows_extra_native_tail(self):
        rate, count = 44100, 4410
        for bad in (np.nan, np.inf, -np.inf):
            data = np.zeros(count+5)
            data[count] = bad
            path = self.root/"窗口外的尾样本.wav"
            sf.write(path, data, rate, subtype="FLOAT")
            window = common.read_window(path, start=0, end=count/rate, pitch=True)
            self.assertTrue(np.isfinite(window.samples).all())
            end = (count+1)/rate
            self.assertFalse(np.isfinite(window.file_slice(path, 0, end)).all())
            for view in (None, window):
                with self.subTest(bad=bad, cached=view is not None), self.assertRaisesRegex(ValueError, "非有限"):
                    crepe_pitch(path, 0, end, window=view)
        self.network.assert_not_called()

    def test_invalid_or_empty_sample_windows_do_not_publish_tables(self):
        path = self.wav("裁窗空区间.wav", harmonic(220))
        output = self.root/"无效.json"
        for flags in (("--start", "-1"), ("--end", "nan"), ("--threshold", "nan"),
                      ("--start", ".3", "--end", ".2"), ("--start", "1.1"),
                      ("--start", ".4", "--end", ".4000001")):
            with self.subTest(flags=flags):
                self.run_cli(path, output, *flags, fails=True)
                self.assertFalse(output.exists())
        self.network.assert_not_called()

    def test_cli_rejects_a_changed_source_and_a_racing_output(self):
        path = self.wav("读取中改变.wav", harmonic(220))
        output = self.root/"核对.json"

        def replace_audio(*args, **kwargs):
            path.write_bytes(b"new test input")
            return []

        with patch.object(cli, "crepe_pitch", replace_audio):
            self.assertIn("改变", self.run_cli(path, output, "--bound", fails=True))
        self.assertFalse(output.exists())

        def create_output(*args, **kwargs):
            output.write_text("other process", encoding="utf-8")
            return []

        with patch.object(cli, "crepe_pitch", create_output):
            self.run_cli(path, output, fails=True)
        self.assertEqual(output.read_text(encoding="utf-8"), "other process")

    def test_viterbi_bin_centers_match_the_selected_path_without_random_pitch(self):
        path = self.wav("安定.wav", np.tile(harmonic(220), 6))  # Cross a 512-frame Viterbi batch.
        self.network.side_effect = probabilities
        selected = []
        original = torchcrepe.decode.viterbi

        def observe(logits):
            bins, pitch = original(logits)
            selected.extend(bins[0].tolist())
            return bins, pitch

        np.random.seed(1)
        with patch.object(torchcrepe.decode, "viterbi", observe):
            legacy = crepe_pitch(path)
        self.assertGreater(len(selected), 512)
        after_legacy = np.random.random(8)
        self.network.reset_mock()
        # Independent calculation: the published 360 centers, then a three-frame mean in Hz.
        cents = np.linspace(0, 7180, 360) + 1997.3794084376191
        hz = 10 * 2 ** (cents[selected] / 1200)
        expected = np.convolve(hz, np.ones(3), "same") / np.convolve(np.ones(len(hz)), np.ones(3), "same")
        np.random.seed(1)
        fixed = crepe_pitch(path, bin_centers=True)
        np.testing.assert_array_equal(np.random.random(8), after_legacy)
        np.random.seed(77)
        self.assertEqual(fixed, crepe_pitch(path, bin_centers=True))
        self.assertNotEqual(fixed, legacy)
        self.assertEqual([(t, q, m is None) for t, m, q in fixed], [(t, q, m is None) for t, m, q in legacy])
        for (_, midi, _), freq in zip(fixed, expected, strict=True):
            if midi is not None:
                self.assertAlmostEqual(midi, 69 + 12 * np.log2(freq / 440), delta=0.00055)
        rejected = crepe_pitch(path, threshold=1, bin_centers=True)
        self.assertTrue(all(m is None for _, m, _ in rejected))
        self.network.assert_not_called()
        np.random.seed(1)
        self.assertEqual(legacy, crepe_pitch(path))

    def test_bin_centers_require_viterbi(self):
        with self.assertRaisesRegex(ValueError, "Viterbi"):
            crepe_pitch(self.root / "absent.wav", leaps=True, bin_centers=True)

    def test_overlap_and_edited_file_recompute_only_affected_windows(self):
        samples = np.random.default_rng(2).standard_normal(6 * RATE)
        path = self.wav("原版.wav", samples)
        self.assertEqual(len(crepe_pitch(path, leaps=True)), 601)
        _ = self.inferred_frames(601)
        self.network.reset_mock()
        _ = crepe_pitch(path, leaps=True)
        self.network.assert_not_called()

        # A 1024-sample frame extends 32 ms either side of its center. Cropping pads four
        # centers per edge (0, 10, 20, 30 ms). A single edit touches seven (-30 to +30 ms).
        _ = crepe_pitch(path, 0.2, 1.2, leaps=True)
        crop = resampled(samples[RATE // 5:6 * RATE // 5])
        frames, = torchcrepe.preprocess(crop, 16000, 160)
        torch.testing.assert_close(self.inferred_frames(8), torch.cat((frames[:4], frames[-4:])).float())
        self.network.reset_mock()
        samples[3 * RATE] += 1
        _ = crepe_pitch(self.wav("修改.wav", samples), leaps=True)
        frames, = torchcrepe.preprocess(resampled(samples), 16000, 160)
        torch.testing.assert_close(self.inferred_frames(7), frames[297:304].float())

    def test_slice_rounds_both_endpoints_to_the_requested_samples(self):
        samples = np.random.default_rng(3).standard_normal(5 * RATE)
        # Both products fall just below the integer sample at 48 kHz.
        cut = self.wav("片段.wav", samples[208_800:210_720])
        _ = crepe_pitch(cut, leaps=True)
        self.network.assert_called_once()
        self.network.reset_mock()
        rows = crepe_pitch(self.wav("整段.wav", samples), 4.35, 4.39, leaps=True)
        self.assertEqual([row[0] for row in rows], [4.35, 4.36, 4.37, 4.38, 4.39])
        self.network.assert_not_called()

    def test_repeated_frames_keep_order_and_in_place_edits_do_not_change_the_cache(self):
        unique = torch.eye(3, 1024)
        _ = unique[0].zero_()
        frames = unique[[2, 0, 2, 1, 0]]
        result = crepe_cache.infer(frames)
        torch.testing.assert_close(result, frames[:, :360])
        self.assertEqual(len(self.network.call_args.args[0]), 3)
        _ = result.fill_(-1)
        torch.testing.assert_close(crepe_cache.infer(frames), frames[:, :360])
        self.network.assert_called_once()

    def test_limit_evicts_oldest_without_truncating_the_current_result(self):
        frames = torch.eye(4, 1024)
        with patch.object(crepe_cache, "LIMIT", 2):
            torch.testing.assert_close(crepe_cache.infer(frames), frames[:, :360])
            self.network.reset_mock()
            mixed = frames[[2, 0, 3, 1]]
            torch.testing.assert_close(crepe_cache.infer(mixed), mixed[:, :360])
            self.network.assert_called_once()
            torch.testing.assert_close(self.network.call_args.args[0], frames[:2])

    def test_different_lock_prefixes_do_not_wait_for_each_other(self):
        with patch.object(crepe_cache, "time") as clock:
            clock.sleep.side_effect = AssertionError("An unrelated key blocked")
            with crepe_cache.claim(b"abc"), crepe_cache.claim(b"abd"):
                pass

    def infer_while_busy(self, *, terminate: bool):
        entered, release = multiprocessing.Event(), multiprocessing.Event()
        owner = multiprocessing.Process(target=hold_inference, args=(crepe_cache.CACHE, entered, release))
        owner.start()
        try:
            self.assertTrue(entered.wait(30), "Worker did not reach inference")

            # Only let the owner finish once the second process has actually hit the busy lock.
            def on_contention(_delay: float):
                self.assertTrue(owner.is_alive(), "Lock still busy after the owner exited")
                if terminate:
                    owner.terminate()
                else:
                    release.set()
                owner.join(30)
                self.assertFalse(owner.is_alive(), "Worker did not exit")

            with patch.object(crepe_cache, "time") as clock:
                clock.sleep.side_effect = on_contention
                frames = torch.eye(3, 1024)
                torch.testing.assert_close(crepe_cache.infer(frames), frames[:, :360])
                clock.sleep.assert_called_once()
            if terminate:
                self.assertNotEqual(owner.exitcode, 0)
            else:
                self.assertEqual(owner.exitcode, 0)
        finally:
            if owner.is_alive():
                owner.terminate()
                owner.join(30)
            owner.close()

    def test_waiter_reuses_every_frame_after_the_owner_finishes(self):
        self.infer_while_busy(terminate=False)
        self.network.assert_not_called()

    def test_waiter_can_compute_after_the_owner_is_terminated(self):
        self.infer_while_busy(terminate=True)
        self.network.assert_called_once()
        torch.testing.assert_close(self.network.call_args.args[0], torch.eye(3, 1024))
