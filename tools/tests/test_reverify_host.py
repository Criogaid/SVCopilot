"""Check synthesis layout discovery with a small, relocated image built from the verified sites."""

import struct
import sys
import unittest
from collections.abc import Mapping

if sys.platform != "win32":
    raise unittest.SkipTest("reverify_host loads kernel32")

from tools import reverify_host  # noqa: E402


def synth_image(constants: Mapping[str, int | bytes]):
    # Move all sites and callees by the same amount to preserve relative calls.
    addresses = [value for name, value in constants.items() if name.startswith("RVA_") and isinstance(value, int)]
    shift = min(addresses) - 0x1000
    # These three layout assumptions are not encoded in the five sites.
    fixed = {"CONTROL_FIELD_WEAKS", "BLOCK_FIELD_CHANNELS", "BLOCK_ACCESS_BYTES"}
    numbers = {name: value - shift if name.startswith("RVA_") else value
               for name, value in constants.items() if isinstance(value, int) and name not in fixed}
    sites = {name: code for name, code in constants.items() if isinstance(code, bytes)}
    image = bytearray(max(addresses) - shift + 0x1000)
    for name, code in sites.items():
        start = numbers[name.replace("BYTES_", "RVA_")]
        image[start:start + len(code)] = code

    # ImageIndex uses the PE exception directory to check that the state test belongs to BLOCK_FETCH.
    pe, pdata = 0x80, 0x200
    struct.pack_into("<I", image, 0x3C, pe)
    struct.pack_into("<II", image, pe + 24 + 112 + 3 * 8, pdata, 12)
    end = numbers["RVA_BLOCK_STATE_SITE"] + len(sites["BYTES_BLOCK_STATE_SITE"])
    struct.pack_into("<III", image, pdata, numbers["RVA_BLOCK_FETCH"], end, 0)
    return bytes(image), numbers, sites


class SynthConstantsTests(unittest.TestCase):
    def fixture(self):
        source = reverify_host.SYNTH_SOURCE.read_text(encoding="utf-8")
        return synth_image(reverify_host.parse_source_constants(source))

    def test_locates_sites_callees_and_fields(self):
        image, numbers, sites = self.fixture()
        found, problems = reverify_host.locate_synth_constants(reverify_host.ImageIndex(image))
        self.assertEqual(problems, [])
        self.assertEqual(found, {**numbers, **sites})

    def test_reports_missing_and_ambiguous_sites_without_selecting_a_match(self):
        original, numbers, sites = self.fixture()
        for name, code in sites.items():
            site = name.removeprefix("BYTES_")
            missing = bytearray(original)
            missing[numbers["RVA_" + site]] = 0
            for count, image in ((0, bytes(missing)), (2, original + code)):
                with self.subTest(site=site, matches=count):
                    found, problems = reverify_host.locate_synth_constants(reverify_host.ImageIndex(image))
                    self.assertEqual(len(problems), 1, problems)
                    self.assertIn(site, problems[0])
                    self.assertIn(f"{count} matches", problems[0])
                    self.assertNotIn("RVA_" + site, found)
                    self.assertNotIn(name, found)
