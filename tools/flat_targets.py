"""Build the first IDA work list for the Studio Flat 1.11.0b1 memory image.

The image is the RVA-aligned dump of the running synthv-studio.mz process.
This does not launch a host, talk to IDA, or write server constants.
"""
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reverify_host as rv

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_IMAGE = ROOT / "synthv-studio.mz.mem"
DEFAULT_OUT = ROOT / "output" / "flat-1.11.0b1-targets.json"

# Decompile these first. Later entries are the wider string-reference list.
FIRST = [
    ("project", "Document::save", 0x3F4CA0),
    ("project", "Import Audio worker", 0x3F3700),
    ("project", "Extract Notes from Audio", 0x3F0960),
    ("render", "export and start bouncing", 0x620DA0),
    ("voice", "backendType", 0x550870),
    ("voice", "backendType", 0x5564F0),
    ("lua", "lua", 0x514A60),
    ("lua", "lua", 0x514D10),
    ("lua", "Lua", 0x70E390),
    ("project", "Open Recent", 0x41B830),
]

# Already accepted by the 2.3.1.0 byte patterns on this image.
MATCHED = [
    ("project", "Document::save", 0x3F4CA0),
    ("project", "Import Audio worker", 0x3F3700),
    ("project", "Extract Notes from Audio", 0x3F0960),
    ("project", "Extract Notes closure", 0x3E9E00),
]

# Strings whose 2.3.1.0 instruction patterns missed. One function is enough to start.
ANCHORS = [
    ("render", "Choose render destination"),
    ("render", "Failed to start bouncing."),
    ("voice", "languageOverride"),
    ("voice", "backendType"),
    ("voice", "setVoice"),
    ("voice", "vocalModeInherited"),
    ("voice", "getPhonemesForGroup"),
    ("project", "Open Recent"),
    ("project", "The imported project contains many short silences and/or overlapping notes."),
    ("project", "Projects cannot be saved to the recovery folder. Please select another location."),
    ("lua", "lua"),
    ("lua", "Lua"),
    ("project", "getProject"),
]


def functions_for(idx, text):
    found = {}
    for string_rva in idx.find_exact_strings(text):
        for ref in idx.find_rip_refs(string_rva):
            bounds = idx.fn_bounds(ref)
            if not bounds:
                continue
            start, end = bounds
            item = found.setdefault(start, {"start": start, "end": end, "refs": []})
            item["refs"].append({"string_rva": string_rva, "ref_rva": ref})
        # Some keys are only reached through a pointer slot in .rdata.
        if found:
            continue
        slot = idx.image.find(struct.pack("<Q", idx.image_base + string_rva))
        if slot < 0:
            continue
        for ref in idx.find_rip_refs(slot):
            bounds = idx.fn_bounds(ref)
            if not bounds:
                continue
            start, end = bounds
            item = found.setdefault(start, {"start": start, "end": end, "refs": []})
            item["refs"].append({"string_rva": string_rva, "slot_rva": slot, "ref_rva": ref})
    return sorted(found.values(), key=lambda item: item["start"])


def main():
    image_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_IMAGE
    image = image_path.read_bytes()
    idx = rv.ImageIndex(image)
    targets = []
    order = 1
    for area, label, start in MATCHED:
        bounds = idx.fn_bounds(start)
        targets.append({
            "order": order,
            "area": area,
            "anchor": label,
            "kind": "matched",
            "functions": [] if not bounds else [{"start": bounds[0], "end": bounds[1], "refs": []}],
        })
        order += 1
    for area, text in ANCHORS:
        functions = functions_for(idx, text)
        targets.append({
            "order": order,
            "area": area,
            "anchor": text,
            "kind": "string",
            "functions": functions,
        })
        order += 1

    first = []
    for area, label, start in FIRST:
        bounds = idx.fn_bounds(start)
        first.append({
            "area": area,
            "label": label,
            "start": start,
            "end": None if not bounds else bounds[1],
        })
    payload = {
        "image": str(image_path),
        "product": "Synthesizer V Studio Pro 1.11.0b1",
        "timestamp": idx.timestamp,
        "image_base": idx.image_base,
        "size_of_image": idx.size_of_image,
        "code_start": idx.text_va,
        "code_end": idx.text_end,
        "first": first,
        "targets": targets,
    }
    DEFAULT_OUT.parent.mkdir(exist_ok=True)
    DEFAULT_OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"wrote {DEFAULT_OUT}")
    print(f"code {idx.text_va:#x}-{idx.text_end:#x} functions {len(idx.functions)}")
    print("first:")
    for item in first:
        size = "unbounded" if item["end"] is None else f"{item['end'] - item['start']} bytes"
        print(f"  {item['area']:8} {item['start']:#x} {size:12} {item['label']}")
    for item in targets:
        functions = item["functions"]
        spans = ", ".join(f"{fn['start']:#x} ({fn['end'] - fn['start']} bytes)" for fn in functions[:6])
        extra = f" +{len(functions) - 6}" if len(functions) > 6 else ""
        print(f"{item['order']:2} {item['area']:8} {len(functions):3}  {item['anchor'][:70]}")
        if spans:
            print(f"    {spans}{extra}")


if __name__ == "__main__":
    main()
