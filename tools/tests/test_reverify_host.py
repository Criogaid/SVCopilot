"""Offline checks for host constant ownership and synthesis layout discovery."""

import re
import struct
import sys
import unittest
from collections.abc import Mapping
from graphlib import TopologicalSorter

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


class OwnershipTests(unittest.TestCase):
    def setUp(self):
        r = reverify_host
        self.texts = r.sources()
        self.current = {path: r.parse_source_constants(text) for path, text in self.texts.items()}
        strings = self.current[r.STRING_SOURCE]
        layout = self.current[r.LAYOUT_SOURCE]
        self.evidence = {
            r.VOICE_SOURCE: {k: v for k, v in strings.items() if "FREE" not in k},
            r.PROJECT_SOURCE: {"DOCUMENT_FIELD_PROJECT": layout["DOCUMENT_FIELD_PROJECT"],
                               **{k: v for k, v in strings.items() if "FREE" in k}},
            r.RENDER_SOURCE: layout.copy(),
        }

    def test_move_is_written_once_by_its_owner(self):
        r = reverify_host
        for path in (r.PROJECT_SOURCE, r.RENDER_SOURCE):
            self.evidence[path]["DOCUMENT_FIELD_PROJECT"] += 8
        self.evidence[r.PROJECT_SOURCE]["BYTES_HOST_FREE"] = b"\x01\x02"
        self.evidence[r.VOICE_SOURCE]["RVA_STRING_FROM_UTF8"] += 4
        grouped = r.group_constants(self.current, self.evidence)
        self.assertEqual({p for p, values in grouped.items() if values}, {r.LAYOUT_SOURCE, r.STRING_SOURCE})
        for path in (r.LAYOUT_SOURCE, r.STRING_SOURCE):
            text = self.texts[path]
            for name, value in grouped[path].items():
                text = r.rewrite_constant(text, name, value)
            self.assertEqual(r.parse_source_constants(text), grouped[path])

    def test_missing_conflicting_and_orphaned_anchors_are_not_a_match(self):
        r = reverify_host
        for origin, name, value in (
            (r.RENDER_SOURCE, "DOCUMENT_FIELD_PROJECT", 0),
            (r.PROJECT_SOURCE, "DOCUMENT_FIELD_PROJECT", None),
            (r.VOICE_SOURCE, "RVA_EMPTY_STRING_TEXT", None),
            (r.PROJECT_SOURCE, "RVA_HOST_FREE", None),
            (r.SYNTH_SOURCE, "RVA_UNKNOWN", 1),
        ):
            with self.subTest(name=name), self.assertRaisesRegex(RuntimeError, name):
                found = {p: row.copy() for p, row in self.evidence.items()}
                if value is None:
                    del found[origin][name]
                else:
                    found.setdefault(origin, {})[name] = value
                r.group_constants(self.current, found)

    def test_duplicates_in_one_or_two_owners_fail_closed(self):
        r = reverify_host
        with self.assertRaisesRegex(RuntimeError, "duplicate definition"):
            r.parse_source_constants(self.texts[r.LAYOUT_SOURCE] * 2)
        self.current[r.PROJECT_SOURCE]["RVA_HOST_FREE"] = self.current[r.STRING_SOURCE]["RVA_HOST_FREE"]
        with self.assertRaisesRegex(RuntimeError, "duplicate definition"):
            r.group_constants(self.current, self.evidence)

    def test_native_include_graph_does_not_reintroduce_the_release_cycle(self):
        graph = {}
        for path in reverify_host.LUA_SOURCE.parent.glob("sv_*.[ch]"):
            text = path.read_text(encoding="utf-8")
            imports = set(re.findall(r'^\s*#include\s+"(sv_\w+)\.h"', text, re.M))
            graph.setdefault(path.stem, set()).update(imports - {path.stem})
            if path.stem == "sv_mcp":
                self.assertNotRegex(text, r"\b(?:RVA_|[A-Z_]+_FIELD_)\w+")
        self.assertEqual(graph["sv_host_string"], {"sv_lua"})
        self.assertNotIn("sv_project", graph["sv_render"])
        TopologicalSorter(graph).prepare()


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
