#!/usr/bin/env python3
"""Post-process invoker-marshalling-full.json into the definitive class.method catalog.

1. Attribute each swept invoker to a script class (class name appears among the thunk's
   referenced strings, e.g. ['loop', 'PlaybackControl', 'loop']).
2. Extract the script type/tag/key vocabulary cluster from .rdata (0x141368000-0x14136c400)
   so RPC input validation knows every type tag, table key and enum value name.
Output: captures/api-surface-catalog.json
"""
import json
import re

BIN = "captures/synthv-unpacked-fixed.exe"
BASE = 0x140000000
INV = "captures/invoker-marshalling-full.json"
OUT = "captures/api-surface-catalog.json"

KNOWN_CLASSES = [
    "MainEditorView", "ArrangementView", "TrackMixer", "Track", "NoteGroup",
    "NoteGroupReference", "Note", "Project", "TimeAxis", "Automation",
    "AutomationAnchor", "PlaybackControl", "ScriptWidget", "ScriptWidgetValue",
    "VoiceInfo", "Group", "WidgetValue", "PitchControlCurve", "PitchControlPoint",
    "RetakeList", "InstrumentalArrangement", "InstrumentalTrack", "EmbeddedAudio",
    "DBInfo", "Parameters", "ObjectFactory", "SV", "MainEditor", "Arrangement",
    "Navigation",
]


def extract_vocabulary(data):
    lo, hi = 0x141368000 - BASE, 0x14136c400 - BASE
    seg = data[lo:hi]
    vocab = []
    for m in re.finditer(rb"[a-zA-Z_][a-zA-Z0-9_]{2,48}\x00", seg):
        s = m.group(0)[:-1].decode()
        va = 0x141368000 + m.start()
        vocab.append({"va": hex(va), "s": s})
    # dedupe by string, keep first VA
    seen = {}
    for v in vocab:
        seen.setdefault(v["s"], v["va"])
    return seen


def main():
    data = open(BIN, "rb").read()
    inv = json.load(open(INV))
    catalog = {"classes": {}, "unclassified": [], "type_vocabulary": extract_vocabulary(data)}

    # class-name string VAs in .rdata for adjacency attribution
    class_vas = []
    for c in KNOWN_CLASSES:
        start = 0x14134000 - BASE
        needle = c.encode() + b"\x00"
        while True:
            i = data.find(needle, start, 0x141c00000 - BASE)
            if i < 0:
                break
            class_vas.append((0x140000000 + i, c))
            start = i + 1
    class_vas.sort()

    for key, e in inv.items():
        strings = e.get("strings") or []
        cls = next((c for c in KNOWN_CLASSES if c in strings), None)
        if e.get("matched_class"):
            cls = e["matched_class"]
        # adjacency: nearest preceding class-name string VA before this method's name_va
        if cls is None and e.get("name_va"):
            nva = int(e["name_va"], 16)
            for cva, cname in reversed(class_vas):
                if cva <= nva and nva - cva < 0x1800:
                    cls = cname
                    break
        record = {
            "thunk": e["thunk"],
            "arity": e["expected_arity"],
            "dispatches": e["dispatches"],
            "strings": strings,
        }
        if cls:
            catalog["classes"].setdefault(cls, {})[e["method_name"] or key] = record
        else:
            record["method_name"] = e["method_name"] or key
            catalog["unclassified"].append(record)

    n_methods = sum(len(m) for m in catalog["classes"].values())
    json.dump(catalog, open(OUT, "w"), indent=1, ensure_ascii=False)
    print(f"wrote {OUT}")
    print(f"  classes: {len(catalog['classes'])}, classified methods: {n_methods}, "
          f"unclassified: {len(catalog['unclassified'])}, "
          f"vocabulary strings: {len(catalog['type_vocabulary'])}")
    for cls, methods in sorted(catalog["classes"].items()):
        print(f"  {cls}: {len(methods)}")


if __name__ == "__main__":
    main()
