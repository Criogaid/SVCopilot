"""Preserve old IDA comments and append bounded, verified Automation facts.

Run only through authoritative IDA MCP; save_database must follow annotate.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / "captures/revalidation-20261018/automation-overlay-v1"
FACTS = {
    "tree-users-static-v1/curve_ctor": "STATIC: Automation constructs four MSVC trees at50h/60h/70h/80h, each head pointer then uint64 count; sentinel/node allocation48B. Node links0/8/10h,nil19h,int64 blick20h,float value28h. LIVE GUI diagnostic traversal of all four trees matches independent4-point file and +16blick partial/all stage states. Not concurrent lifetime/full GUI drag proof.",
    "tree-users-static-v1/tree_stage": "STATIC+LIVE: effective ignored-return inputs (Automation*,borrowed JUCE array<int64>*). Array16B: data0,capacity8,count0Ch. Existing blick keys required, NOT indices. Copies current50h to working80h, moves selected to60h, clones originals70h. LIVE partial2/all4 sample keys; input array still owned by probe. Full GUI controller/unfinished counter path not exercised; missing keys not called.",
    "tree-users-static-v1/tree_restore": "STATIC+LIVE: label tree_restore is misleading; effective ignored-return inputs (Automation*,int64 timeDelta,float valueDelta), MS x64 XMM2 float. Rebuilds working80h from unselected50h and selected60h from originals70h+delta; applies definition value bounds. LIVE +16blick/zero float delta, partial2/all4 keys, native GUI entry and synchronous D9B120 notification. Nonzero value/clamp/collision/boundary behavior only static, not live.",
    "tree-users-static-v1/tree_move": "STATIC+LIVE: label tree_move is misleading; core commit(Automation*), return ignored. Builds point undo action C17830 and forwards via vtable+38h; assigns working80h to current50h, clears60h/70h/80h, synchronous curve notification. LIVE partial/all sample edits commit and actual public C undo/redo/undo restore independent file/+16 values. This is not full GUI drag finalization.",
    "static-v1/copy_points": "STATIC+LIVE via official getAllPoints: current count58h==0 returns empty even if selected count68h>0. Otherwise merges50h and60h trees, sorts by blick. Incoming R8B is forwarded only as unused sort comparator placeholder, NOT include-overlay flag; do not invent two-argument callable ABI. LIVE partial returns4 throughout, all-selected returns4/0/0/4 before/staged/shifted/committed while selected tree has4. Preserve official limit; do not synthesize hidden points.",
    "paths-static-v1/get_all_points": "STATIC+LIVE: official zero-arg Automation.getAllPoints body constructs owned ARRAY of [INT64 blick,DOUBLE(float value)] from BE55B0. SDK actual C count/point calls use/release same official result on GUI. Core all-selected stage/shift yields empty official list despite logical4 points; normal committed4 and undo/redo agree with independent file. Not comprehensive transient reading support.",
    "paths-static-v1/range_points": "STATIC ONLY: fourth byte is a meaningful include-selected flag (official getPoints caller passes1), unlike BE55B0 sort placeholder. Current count58h==0 early return still hides selected tree. No direct range-helper call or all-selected getPoints live observation in this batch.",
    "sort-static-v1/sort_points": "STATIC ONLY: sort wrapper76A400 forwards comparator byte to recursion/partition76A9F0 and fifth argument of heap leaf76AEF0. Partition, leaf and three-point helper76B1C0 use blick comparisons and ignore placeholder. Not Automation overlay inclusion control; no direct sort call authorized by this investigation.",
    "commit-static-v1/tree_assign": "STATIC ONLY: tree assignment(dstTree*,srcTree*) returns dst, deep copies nodes. Used for selected original snapshot70h<-60h, working80h<-50h and commit50h<-80h. End-to-end core tree transitions observed LIVE; no independent direct assignment probe or general allocator/lifetime guarantee.",
    "commit-static-v1/point_action_ctor": "STATIC ONLY: point-action constructor inputs (104B allocation,Automation*,newPointsArray*,oldPointsArray*); commit140BE09F0 constructs it then virtual perform forwards ownership. End-to-end LIVE core commit recorded undo/redo/undo via public C. No direct ctor call or inferred return contract used by SDK/probe."
}


def annotate(db, output):
    import ida_bytes
    image = ROOT / "captures/synthv-unpacked-fixed.exe"
    raw = image.read_bytes()
    assert Path(db.path).resolve() == image and hashlib.sha256(raw).hexdigest() == db.sha256
    out = Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    verification = BATCH / "verification-live-v2.json"
    checked = json.loads(verification.read_text(encoding="utf-8"))
    assert checked["status"] == "passed" and checked["C_count_point_calls"] == 76
    rows = []
    for relative, fact in FACTS.items():
        path = BATCH / (relative+".json")
        evidence = json.loads(path.read_text(encoding="utf-8"))
        address, end = int(evidence["va"], 16), int(evidence["end_va"], 16)
        assert bytes.fromhex(evidence["bytes_hex"]) == ida_bytes.get_bytes(address, end-address) == raw[address-0x140000000:end-0x140000000]
        function = db.functions.get_at(address)
        assert function and function.start_ea == address
        before = db.functions.get_comment(function, repeatable=True) or ""
        addition = "RV 2026-10-18 build131585 automation-overlay-v1: "+fact+" Evidence "+relative+".json; live-v3/report.json; verification-live-v2.json."
        after = before if addition in before else (before+"\n"+addition).strip()
        rows.append({"va": hex(address), "before": before, "after": after, "evidence": str(path), "evidence_sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    out.mkdir(parents=True)
    record = {"input_sha256": db.sha256, "rows": rows, "saved": False, "verification": str(verification),
              "verification_sha256": hashlib.sha256(verification.read_bytes()).hexdigest(), "tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out / "tool.py").write_bytes(Path(__file__).read_bytes())
    (out / "annotations.json").write_text(json.dumps(record, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    for row in rows:
        function = db.functions.get_at(int(row["va"], 16))
        assert db.functions.set_comment(function, row["after"], repeatable=True)
        assert db.functions.get_comment(function, repeatable=True) == row["after"]
    return {"annotations": len(rows), "saved": False, "output": str(out)}


def checkpoint(db, notes, output):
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
