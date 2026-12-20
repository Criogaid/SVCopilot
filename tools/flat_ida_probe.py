"""Decompile the Studio Flat 1.11.0b1 work list. Run this inside IDA, after autoanalysis accepts queries.

Reads output/flat-1.11.0b1-targets.json. Prints a bounded amount of pseudocode per function
and stops before the transcript gets huge. Does not rename, patch, or save the database.
"""
import json
from pathlib import Path

TARGETS = Path(__file__).resolve().parents[1] / "output" / "flat-1.11.0b1-targets.json"
MAX_CHARS = 2500


def decompile_at(ea):
    import ida_hexrays
    cf = ida_hexrays.decompile(ea)
    return None if cf is None else str(cf)


def main():
    import idaapi
    if not idaapi.auto_is_ok():
        print("autoanalysis is still running")
        return
    payload = json.loads(TARGETS.read_text(encoding="utf-8"))
    base = idaapi.get_imagebase()
    print(f"base {base:#x} code {payload['code_start']:#x}-{payload['code_end']:#x}")
    shown = 0
    for item in payload["first"]:
        start, end = item["start"], item["end"]
        size = "?" if end is None else str(end - start)
        print(f"\n== {item['area']} {item['label']}")
        print(f"-- {base + start:#x} rva {start:#x} size {size}")
        try:
            text = decompile_at(base + start)
        except Exception as exc:
            print(f"decompile failed: {type(exc).__name__}: {exc}")
            shown += 1
            continue
        print("decompile returned nothing" if not text else text[:MAX_CHARS])
        shown += 1
    print(f"\nshown {shown}")


main()
