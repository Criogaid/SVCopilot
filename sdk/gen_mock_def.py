#!/usr/bin/env python3
"""Regenerate sv_mock.def from public SDK, mock and RPC prototypes.

Keeps the DLL export table in lockstep with the public header instead of a
hand-maintained list that drifts (it was missing 12 symbols when found).

Usage: python -X utf8 sdk/gen_mock_def.py   (writes sdk/sv_mock.def)
"""
import re
import sys
from pathlib import Path

SDK_DIR = Path(__file__).resolve().parent
HEADERS = tuple(SDK_DIR / "include" / name for name in ("sv_sdk.h", "sv_mock.h", "sv_rpc_dispatcher.h"))
DEF = SDK_DIR / "sv_mock.def"

EXCLUDE = {
    # adapter-only entry point that makes no sense in a standalone mock DLL
    "sv_run_on_main_thread",
}

def main() -> int:
    text = "\n".join(header.read_text(encoding="utf-8") for header in HEADERS)
    # strip comments so commented-out prototypes are never picked up
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    names = sorted(set(re.findall(r"\b(sv_[a-z0-9_]+)\s*\(", text)) - EXCLUDE)
    if not names:
        print("no prototypes found", file=sys.stderr)
        return 1
    DEF.write_text(
        "LIBRARY sv_mock.dll\nEXPORTS\n"
        + "".join(f"    {n}\n" for n in names),
        encoding="ascii", newline="\r\n",
    )
    print(f"wrote {len(names)} exports to {DEF}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
