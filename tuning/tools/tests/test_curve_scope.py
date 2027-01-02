import math
import unittest

from tools.curve_scope import changed_spans


def linear(*points):
    return {"mode": "linear", "points": list(points)}


class CurveScopeTests(unittest.TestCase):
    def check_both(self, old, new, expected, **kwargs):
        self.assertEqual(changed_spans(old, new, **kwargs), expected)
        self.assertEqual(changed_spans(new, old, **kwargs), expected)

    def test_window_inside_an_existing_slope(self):
        # 120 BPM，5.0..5.4 秒，原斜坡跨 10 秒。
        tenth = 141_120_000
        old = linear(0, -100, 100 * tenth, 100)
        new = linear(0, -100, 50 * tenth, 0, 51 * tenth, 25,
                     53 * tenth, -22, 54 * tenth, 8, 100 * tenth, 100)
        self.check_both(old, new, [(50 * tenth, 54 * tenth)])
        new["points"][2] -= 1
        self.check_both(old, new, [(50 * tenth - 1, 54 * tenth)])

    def test_redundant_anchors_and_interpolation_roundoff(self):
        old = linear(-10, 100, 90, -100)
        self.check_both(old, linear(-20, 100, -10, 100, 7, 66, 40, 0, 90, -100, 99, -100), [])
        self.check_both(old, linear(-10, 100, 7, 66.00003, 90, -100), [])
        self.check_both(old, linear(-10, 100, 7, 66.0001, 90, -100), [(-10, 90)])

    def test_point_inside_window_can_change_a_longer_segment(self):
        old = linear(0, 5, 30, 8)
        self.check_both(old, linear(0, 5, 15, -1, 30, 8), [(0, 30)])
        self.check_both(old, linear(0, 5, 10, 6, 15, -1, 30, 8), [(10, 30)])

    def test_constant_extensions_and_one_unchanged_blick(self):
        self.check_both({}, linear(10, 3, 20, 0, 21, 0, 30, -5),
                        [(-math.inf, 20), (21, math.inf)])
        self.check_both({}, linear(10, 4), [(-math.inf, math.inf)])
        self.check_both(linear(10, 0, 20, 1), linear(10, 0, 20, 1.00001), [(10, math.inf)])

    def test_moving_a_plateau_by_one_blick_is_not_roundoff(self):
        start = 2**53 + 1
        end = start + 100_000_000
        old = linear(start, 1, end, 0)
        # 移动边缘后，两条长斜坡的最大值差还不到 1e-8。
        self.check_both(old, linear(start - 1, 1, end, 0), [(start - 1, end)])
        self.check_both(old, linear(start, 1, end + 1, 0), [(start, end + 1)])

    def test_empty_default_and_constant_nonlinear_lanes(self):
        empty = dict(mode="cubic", points=[])
        self.check_both({}, empty, [])
        self.check_both(empty, linear(20, 1, 25, .8, 30, 1), [(20, 30)], default=1)
        self.check_both(empty, dict(mode="cosine", points=[30, 1, 31, 1]), [], default=1)
        self.check_both({}, dict(mode="cubic", points=[-5, 1]), [(-math.inf, math.inf)])

    def test_no_guess_for_changed_nonlinear_or_unidentified_shape(self):
        old = linear(0, 2, 5, 0, 10, 0, 15, -1)
        for mode in ("cosine", "cubic", "unknown", None):
            with self.subTest(mode=mode):
                new = dict(old, mode=mode)
                self.check_both(new, new.copy(), [])
                self.check_both(old, new, None)
                self.check_both(new, dict(new, points=[0, 5, 5, 0, 10, 0, 15, -1]), None)
        self.check_both(old, {"points": old["points"]}, None)
        self.check_both(old, dict(old, extra=1), None)

    def test_invalid_input_does_not_turn_into_an_empty_curve(self):
        for curve in (None, [], dict(points=None), dict(points=""), linear(1),
                      linear(1, 0, 1, 1), linear(1, 0, 0, 1), linear(1.0, 0),
                      linear(True, 0), linear(2**63, 0), linear(0, "1"), linear(0, True),
                      linear(0, math.inf), linear(0, math.nan), linear(0, 10**500)):
            with self.subTest(curve=curve):
                self.check_both({}, curve, None)
        self.check_both(linear(1, 0), linear(1.0, 0), None)
        self.check_both({}, linear(1, 0), None, default=math.nan)
