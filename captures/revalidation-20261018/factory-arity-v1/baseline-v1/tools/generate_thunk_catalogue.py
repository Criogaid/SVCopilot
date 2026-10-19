"""Regenerate the three catalogue inputs and C table with verified additions.

Existing entries must regenerate the current C file exactly before additions.
All output is created under a new captures directory; deployment is separate.
"""
import argparse
import json
from pathlib import Path

from revalidate_sample_reads import ROOT, sha


def render(tables, arities, returns):
    lines = [f"/* Auto-generated from thunk-tables/arities/returns ({len(tables)} tables).",
             " * table = method-closure vtable; arity = -1 unknown; ret = returned",
             " * object class for handle-typed results (null string when scalar). */",
             '#include "sv_thunk_tables.h"', "", "const SvThunkTableEntry sv_thunk_tables[] = {"]
    for name, table in sorted(tables.items()):
        ret = json.dumps(returns[name]) if name in returns else "NULL"
        lines.append(f'    {{ {json.dumps(name)}, {table.lower()}ULL, {arities.get(name, -1)}, {ret} }},')
    lines += ["};", f"const int sv_thunk_table_count = {len(tables)};"]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registrations", type=Path, required=True)
    parser.add_argument("--include", action="append", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT / "captures"):
        raise SystemExit("Output must be NEW below captures")
    out.mkdir(parents=True)
    paths = {kind: ROOT / ("captures/thunk-" + kind + ".json") for kind in ("tables", "arities", "returns")}
    maps = {kind: json.loads(path.read_text(encoding="utf-8")) for kind, path in paths.items()}
    before = render(maps["tables"], maps["arities"], maps["returns"])
    if before != (ROOT / "sdk/backend/live/sv_thunk_tables.c").read_text(encoding="utf-8"):
        (out / "baseline-generated.c").write_text(before, encoding="utf-8")
        raise RuntimeError("Inherited inputs do not exactly regenerate current C table")
    extracted = json.loads(args.registrations.read_text(encoding="utf-8"))
    if extracted["input_sha256"] != sha(ROOT / "captures/synthv-unpacked-fixed.exe"):
        raise RuntimeError("Registration input identity differs")
    additions = {}
    for name in args.include:
        entry = extracted["methods"][name]
        if not entry["bytes_equal_flat_rva"] or entry["arity"] is None:
            raise RuntimeError("Unverified table/arity for " + name)
        if name in maps["tables"]:
            if int(maps["tables"][name], 16) != int(entry["table"], 16) or maps["arities"][name] != entry["arity"]:
                raise RuntimeError("Conflicting existing method " + name)
        else:
            maps["tables"][name], maps["arities"][name] = entry["table"], entry["arity"]
            additions[name] = entry
    for kind, data in maps.items():
        (out / ("thunk-" + kind + ".json")).write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (out / "sv_thunk_tables.c").write_text(render(maps["tables"], maps["arities"], maps["returns"]), encoding="utf-8")
    report = {"status": "generated", "inputs": {k: {"path": str(p), "sha256": sha(p)} for k, p in paths.items()},
              "registration": {"path": str(args.registrations.resolve()), "sha256": sha(args.registrations)},
              "generator_sha256": sha(Path(__file__)), "baseline_exact": True, "additions": additions,
              "count": len(maps["tables"]), "limits": ["Existing entries preserved, not newly behavior-verified.",
                                                          "No build, deployment or live registration performed by this generator."]}
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "generated", "count": report["count"], "additions": list(additions)}))


if __name__ == "__main__":
    main()
