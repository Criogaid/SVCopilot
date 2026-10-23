"""Offline playback-start oracle and business failure-priority regressions."""
import unittest

from bridge_business_globals import playback_start_seconds
from test_bridge_business_live import terminal_business_status


class PlaybackOracleTests(unittest.TestCase):
    def test_loop_start_uses_fixture_tempo_not_seek_or_pause_output(self):
        quarter = 705600000
        tempos = [{'position': 0, 'bpm': 120.0},
                  {'position': quarter, 'bpm': 60.0}]
        self.assertEqual(playback_start_seconds(.25, False, 2 * quarter, tempos), .25)
        self.assertEqual(playback_start_seconds(.25, True, 2 * quarter, tempos), 1.5)
        # Retained loop in the saved TS-v3 fixture begins at zero at 160 BPM.
        self.assertEqual(playback_start_seconds(.25, True, 0,
                                               [{'position': 0, 'bpm': 160.0}]), 0.0)

    def test_failed_phase_cannot_be_downgraded_by_missing_coverage(self):
        report = {'phases': [{'status': 'failed'}],
                  'business_coverage': {'verified_chosen_cases': 272},
                  'negative_coverage': {'remaining': ['PlaybackControl.loop']}}
        self.assertEqual(terminal_business_status(report, True), 'failed_business_cases')
        report['phases'] = [{'status': 'passed'}]
        self.assertEqual(terminal_business_status(report, True), 'partial_business_cases')
        report['business_coverage']['verified_chosen_cases'] = 275
        self.assertEqual(terminal_business_status(report, True), 'partial_business_cases')
        self.assertEqual(terminal_business_status(report, False), 'completed_business_cases')
        report['negative_coverage']['remaining'] = []
        self.assertEqual(terminal_business_status(report, True), 'completed_business_cases')
        report['phases'].append({'status': 'failed'})
        self.assertEqual(terminal_business_status(report, True), 'failed_business_cases')


if __name__ == '__main__':
    unittest.main()
