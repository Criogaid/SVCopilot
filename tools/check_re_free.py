"""Reject host implementation details in SDK public headers and shared core.

This lexical guard is not a C parser or a proof of lifetime/thread safety.
"""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
RULES = {
    "host virtual address": r"\b0x14[0-9a-f]{7,}\b",
    "platform or backend header": r'#\s*include\s*[<"][^>"\n]*(?:windows\.h|winsock\w*\.h|backend/|sv_internal\.h|sv_layout\.h|sv_thunk\w*\.h)',
    "integer pointer conversion": r"\(\s*(?:u?intptr_t|u?int64_t)\s*\)\s*\w+\s*[+-]",
    "raw byte offset": r"\(\s*(?:char|unsigned\s+char|u?int8_t|void)\s*\*\s*\)\s*\w+\s*[+-]",
    "raw dereference cast": r"\*\s*\(\s*\w+\s*\*\s*\)\s*\(",
}


def violations(text):
    return [(number, name) for number, line in enumerate(text.splitlines(), 1)
            for name, pattern in RULES.items() if re.search(pattern, line, re.I)]


def check(root):
    failures = []
    for directory in (root / "sdk/include", root / "sdk/core"):
        if not directory.is_dir():
            failures.append(f"{directory}: required layer is missing")
            continue
        for path in sorted(directory.rglob("*")):
            if path.suffix in {".c", ".h", ".cpp", ".hpp"}:
                failures.extend(f"{path.relative_to(root)}:{line}: {rule}"
                                for line, rule in violations(path.read_text(encoding="utf-8")))
    return failures


class GateTest(unittest.TestCase):
    def test_rejects_each_boundary_leak(self):
        for source in ('#define ENTRY 0x140805450', '#include <windows.h>',
                       '#include "../backend/live/sv_internal.h"',
                       '(uintptr_t)ref + offset', '(char*)note + 0x48',
                       '*(int*) (ptr + offset)'):
            with self.subTest(source=source):
                self.assertTrue(violations(source))

    def test_allows_opaque_api_and_json_core(self):
        self.assertFalse(violations('#include "sv_sdk.h"\n'
                                    'sv_track_t* track = sv_project_get_track(p, 0);\n'
                                    'memcpy(out, encoded, length + 1);'))


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        unittest.main(argv=[sys.argv[0]])
    else:
        failures = check(ROOT)
        print("\n".join(failures) if failures else "SDK public/core RE-free gate: passed")
        sys.exit(bool(failures))
