"""Regenerate catalogue inputs and C with verified registration corrections.

Existing entries must regenerate the current C file exactly before additions.
All output is created under a new captures directory; deployment is separate.
"""
import argparse
import json
from pathlib import Path

from revalidate_sample_reads import ROOT, sha


def arity_bounds(value):
    """Integer inputs are exact; -1 is inherited unknown; ranges are inclusive."""
    if type(value) is int and value >= -1:
        return value, value
    if isinstance(value, dict) and set(value) == {'min', 'max'}:
        lo, hi = value['min'], value['max']
        if type(lo) is int and type(hi) is int and 0 <= lo <= hi:
            return lo, hi
    raise ValueError('Invalid catalogue arity: ' + repr(value))


def render(tables, arities, returns):
    lines = [f"/* Auto-generated from thunk-tables/arities/returns ({len(tables)} tables).",
             " * table = method-closure vtable; arity_min/max = -1 unknown; ret = returned",
             " * object class for handle-typed results (null string when scalar). */",
             '#include "sv_thunk_tables.h"', "", "const SvThunkTableEntry sv_thunk_tables[] = {"]
    for name, table in sorted(tables.items()):
        ret = json.dumps(returns[name]) if name in returns else "NULL"
        lo, hi = arity_bounds(arities.get(name, -1))
        lines.append(f'    {{ {json.dumps(name)}, {table.lower()}ULL, {lo}, {hi}, {ret} }},')
    lines += ["};", f"const int sv_thunk_table_count = {len(tables)};"]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registrations", type=Path, required=True)
    parser.add_argument("--include", action="append", default=[])
    parser.add_argument('--remove', action='append', default=[],
                        help='Remove a disproved NestedObject index or SV spelling alias using the complete negative registration proof')
    parser.add_argument("--replace", action="append", default=[],
                        help="Explicitly permit a byte-verified arity correction for an included existing method")
    parser.add_argument('--replace-table',action='append',default=[],
                        help='Explicitly permit a registration-proven closure table correction for an included existing method')
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if not args.include and not args.remove:
        parser.error('At least one --include or --remove is required')
    if set(args.include) & set(args.remove):
        parser.error('--include and --remove must be disjoint')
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
    corrections = {}
    table_corrections = {}
    removals = {}
    if not set(args.replace) <= set(args.include):
        raise ValueError('--replace must name an included method')
    if not set(args.replace_table) <= set(args.include):
        raise ValueError('--replace-table must name an included method')
    for name in args.include:
        entry = extracted["methods"][name]
        if not entry["bytes_equal_flat_rva"] or entry["arity"] is None:
            raise RuntimeError("Unverified table/arity for " + name)
        if name in maps["tables"]:
            if int(maps["tables"][name], 16) != int(entry["table"], 16):
                if name not in args.replace_table:raise RuntimeError("Conflicting existing method " + name)
                table_corrections[name]={'before':maps['tables'][name],'after':entry['table'],'evidence':entry}
                maps['tables'][name]=entry['table']
            if arity_bounds(maps["arities"].get(name,-1)) != arity_bounds(entry["arity"]):
                if name not in args.replace:
                    raise RuntimeError("Conflicting existing arity " + name + '; requires --replace')
                corrections[name] = {'before': maps['arities'].get(name,-1), 'after': entry['arity'], 'evidence': entry}
                maps['arities'][name] = entry['arity']
        else:
            maps["tables"][name], maps["arities"][name] = entry["table"], entry["arity"]
            additions[name] = entry
    if args.remove:
        from extract_nested_bindings_ida import verify_absence
        for name in args.remove:
            if name=='SV.pitch2freq':
                from revalidate_remaining_catalogue import verify_global_absence
                proof=verify_global_absence(extracted,name,ROOT/'captures/synthv-unpacked-fixed.exe')
            else:
                proof = verify_absence(extracted, name, ROOT/'captures/synthv-unpacked-fixed.exe')
            if name not in maps['tables']:
                raise RuntimeError('Removed entry is not in the inherited catalogue: '+name)
            removals[name] = {'before': {kind: data.get(name) for kind,data in maps.items()}, 'evidence': proof}
            for data in maps.values():
                data.pop(name, None)
    for kind, data in maps.items():
        (out / ("thunk-" + kind + ".json")).write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (out / "sv_thunk_tables.c").write_text(render(maps["tables"], maps["arities"], maps["returns"]), encoding="utf-8",newline='\n')
    report = {"status": "generated", "inputs": {k: {"path": str(p), "sha256": sha(p)} for k, p in paths.items()},
              "registration": {"path": str(args.registrations.resolve()), "sha256": sha(args.registrations)},
              "generator_sha256": sha(Path(__file__)), "baseline_exact": True, "additions": additions,
              "corrections": corrections,"table_corrections":table_corrections,"removals":removals,
              "count": len(maps["tables"]), "limits": ["Other existing entries preserved, not newly behavior-verified.",
                                                          "No build, deployment or live registration performed by this generator."]}
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "generated", "count": report["count"], "additions": list(additions)}))


if __name__ == "__main__":
    main()
