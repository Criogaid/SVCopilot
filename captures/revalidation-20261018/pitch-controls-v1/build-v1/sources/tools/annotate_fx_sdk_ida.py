"""Append verified FX getter facts; execute only through authoritative IDA MCP."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / "captures/revalidation-20261018/fx-sdk-v1"
FACTS = {
    "static-v1/fx_body": "Zero-arg BODY(env-cell,result,CallContext*); arity check, Mixer RTTI then C56AA0(result,mixer+58h). Public C v2 uses official closure, not double/struct(Mixer*) direct call. SDK worker calls and raw Mixer validation/body on GUI; outer-owned result cleaned after decoding. Legacy public struct cannot represent full schema.",
    "static-v1/fx_trampoline": "Method-closure slot2 trampoline adds8 to closure before tail-jumping BA7750. Table141599090 is closure data, not a thunk entry VA. New public v2 uses the existing generated catalogue and native Var owner.",
    "static-v1/fx_builder": "Builder writes room,postRoomEq,compressor,reverb dictionaries. Three ordered filters from source+36..72 step12; separate lowShelf. Numeric float fields become DOUBLE Vars. Compressor has attack/ratio/threshold; reverb has clean/hall/room string,preDelay,decay,dryWetRatio. No synthesized compressor release/gain or reverb damping. SDK v2 snapshots and official/file agree in normal sample and FX-only variations, including cold SDK env recreation. Not setter/undo/audio/edit-overlay proof.",
    "static-v2/fx_filter": "Filter builder emits freq/gain/q as DOUBLE Vars from three float inputs. Parent C56AA0 always emits three ordered filters in build131585. Full pointer-free public v2 snapshot preserves all three/q separately from lowShelf. Live C export/file comparisons include signed gain and nonzero q/freq; not setter/range/audio proof."
}


def annotate(db, output, run, verification):
    import ida_bytes
    image = ROOT / "captures/synthv-unpacked-fixed.exe"
    raw = image.read_bytes()
    assert Path(db.path).resolve() == image and hashlib.sha256(raw).hexdigest() == db.sha256
    run, verification, out = Path(run).resolve(), Path(verification).resolve(), Path(output).resolve()
    assert all(path.is_relative_to(BATCH) for path in (run, verification, out)) and not out.exists()
    live = json.loads((run / "report.json").read_text(encoding="utf-8"))
    checked = json.loads(verification.read_text(encoding="utf-8"))
    assert live["status"] == checked["status"] == "passed"
    assert [case["name"] for case in live["cases"]] == ["sample", "fx-varied"]
    rows = []
    for relative, fact in FACTS.items():
        evidence_path = BATCH / (relative+".json")
        evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
        address, end = int(evidence["va"], 16), int(evidence["end_va"], 16)
        assert bytes.fromhex(evidence["bytes_hex"]) == ida_bytes.get_bytes(address, end-address) == raw[address-0x140000000:end-0x140000000]
        function = db.functions.get_at(address)
        assert function and function.start_ea == address
        before = db.functions.get_comment(function, repeatable=True) or ""
        addition = "RV 2026-10-18 build131585 fx-sdk-v1 STATIC+LIVE: "+fact+" Evidence "+str(run.relative_to(ROOT)).replace("\\", "/")+"; static "+relative+".json."
        after = before if addition in before else (before+"\n"+addition).strip()
        rows.append({"va": hex(address), "before": before, "after": after, "evidence": str(evidence_path)})
    out.mkdir(parents=True)
    record = {"input_sha256": db.sha256, "rows": rows, "saved": False, "run": str(run), "verification": str(verification),
              "tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out / "annotations.json").write_text(json.dumps(record, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    for row in rows:
        function = db.functions.get_at(int(row["va"], 16))
        assert db.functions.set_comment(function, row["after"], repeatable=True)
        assert db.functions.get_comment(function, repeatable=True) == row["after"]
    return {"annotations": len(rows), "saved": False, "output": str(out)}


def checkpoint(db, notes, output):
    """Call after save_database success, then verify comments and saved hash."""
    import ida_loader
    notes, output = Path(notes).resolve(), Path(output).resolve()
    assert notes.is_relative_to(BATCH) and output.is_relative_to(BATCH) and not output.exists()
    record = json.loads(notes.read_text(encoding="utf-8"))
    for row in record["rows"]:
        assert db.functions.get_comment(db.functions.get_at(int(row["va"], 16)), repeatable=True) == row["after"]
    idb = Path(ida_loader.get_path(ida_loader.PATH_TYPE_IDB)).resolve()
    assert idb == ROOT / "captures/synthv-unpacked-fixed.exe.i64"
    result = {"status": "saved_and_readback_passed", "readback_count": len(record["rows"]), "input_sha256": db.sha256,
              "idb_path": str(idb), "idb_sha256": hashlib.sha256(idb.read_bytes()).hexdigest(),
              "notes_path": str(notes), "notes_sha256": hashlib.sha256(notes.read_bytes()).hexdigest()}
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return result
