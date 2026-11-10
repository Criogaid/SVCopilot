#!/usr/bin/env python3
"""Build the honest 2.3.0 pure-Frida native contract ledger."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "sdk/contracts/native_methods.json"

# These are the only methods with current 2.3.0 Python host evidence in this baseline.
PASSED = {
    "Project.getFileName",
    "Project.getNumNoteGroupsInLibrary",
    "Project.getNumTracks",
    "Project.getNoteGroup",
    "Project.getTrack",
    "Project.newUndoRecord",
    "Project.addNoteGroup",
    "Track.getName",
    "Track.getNumGroups",
    "Track.getGroupReference",
    "NoteGroup.addNote",
    "NoteGroup.getName",
    "NoteGroup.getNote",
    "NoteGroup.getNumNotes",
    "Note.setLyrics",
    "Note.setOnset",
    "Note.setDuration",
    "Note.setPitch",
    "Note.getLyrics",
    "Note.getOnset",
    "Note.getDuration",
    "Note.getPitch",
}

# Keep this empty until the TypeScript runner has a real host result for the same method.
TYPESCRIPT_PASSED: set[str] = set()

EVIDENCE = {
    "Project.getNumTracks": "captures/pure-frida-2.3/business-probe-300s-v10.json",
    "Project.getTrack": "captures/pure-frida-2.3/business-probe-300s-v10.json",
    "Track.getName": "captures/pure-frida-2.3/business-probe-300s-v10.json",
    "Track.getNumGroups": "captures/pure-frida-2.3/business-probe-300s-v10.json",
    "Track.getGroupReference": "captures/pure-frida-2.3/business-probe-300s-v10.json",
    "NoteGroup.getNumNotes": "captures/pure-frida-2.3/business-probe-300s-v10.json",
    "NoteGroup.getNote": "captures/pure-frida-2.3/business-probe-300s-v10.json",
    "Note.getPitch": "captures/pure-frida-2.3/business-probe-300s-v10.json",
    "Note.getOnset": "captures/pure-frida-2.3/business-probe-300s-v10.json",
    "Note.getDuration": "captures/pure-frida-2.3/business-probe-300s-v10.json",
    "Note.getLyrics": "captures/pure-frida-2.3/business-probe-300s-v10.json",
    "Note.setPitch": "captures/pure-frida-2.3/detached-setter-probe-180s-v2.json",
    "Note.setOnset": "captures/pure-frida-2.3/detached-setter-probe-180s-v2.json",
    "Note.setDuration": "captures/pure-frida-2.3/detached-setter-probe-180s-v2.json",
    "Note.setLyrics": "captures/pure-frida-2.3/detached-setter-probe-180s-v2.json",
    "NoteGroup.addNote": "captures/pure-frida-2.3/detached-group-probe-180s-v1.json",
    "Project.getFileName": "captures/pure-frida-2.3/mcp-project-read-e1cce4cadd1a43d09268cfab41964249.json",
    "Project.getNumNoteGroupsInLibrary": "captures/pure-frida-2.3/project-library-history-300s-v1.json",
    "Project.getNoteGroup": "captures/pure-frida-2.3/project-library-probe-180s-v1.json",
    "Project.newUndoRecord": "captures/pure-frida-2.3/project-library-history-300s-v1.json",
    "Project.addNoteGroup": "captures/pure-frida-2.3/project-library-history-300s-v1.json",
    "NoteGroup.setName": "captures/pure-frida-2.3/project-library-probe-180s-v1.json",
    "NoteGroup.getName": "captures/pure-frida-2.3/project-library-probe-180s-v1.json",
}


def sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(out: Path, fixture: Path | None) -> dict[str, Any]:
    source = json.loads(CONTRACTS.read_text(encoding="utf-8"))
    rows: list[dict[str, Any]] = []
    fixture_hash = sha256(fixture) if fixture else None
    for method, contract in source["methods"].items():
        python_passed = method in PASSED
        typescript_passed = method in TYPESCRIPT_PASSED
        passed = python_passed or typescript_passed
        evidence = EVIDENCE.get(method)
        unsupported_evidence = [] if passed else [
            "No independent current 2.3.0 pure-Frida host result for this contract.",
            "The TypeScript full runner exists, but no matching live TypeScript result is recorded yet.",
        ]
        rows.append(
            {
                "contractId": contract.get("id", method),
                "method": method,
                "status": "passed" if passed else "unsupported",
                "python": {"status": "passed" if python_passed else "unsupported", "result": evidence if python_passed else None},
                "typescript": {"status": "passed" if typescript_passed else "unsupported", "result": evidence if typescript_passed else None},
                "inputValidation": "host Lua contract observed" if passed else "not_reached_in_pure_frida_host",
                "thread": "host GUI thread" if passed else "not reached",
                "abi": "current 2.3.0 dynamic resolver" if passed else "not resolved for this contract",
                "callChain": ["script_entry_run", "active_lua_state", "official_binding"] if passed else ["not_reached"],
                "rawHostResult": None,
                "exception": None,
                "beforeFinal": None,
                "fixtureSha256": fixture_hash,
                "cleanup": "scheduler detached and exact spawned host cleaned" if passed else "not reached",
                "failedCondition": None,
                "unsupportedEvidence": unsupported_evidence,
                "evidence": evidence,
                "nextStep": None if passed else "Resolve the current binding and execute this contract through the fixed pure-Frida business runner.",
            }
        )
    counts = {key: sum(row["status"] == key for row in rows) for key in ("passed", "failed", "unsupported")}
    return {
        "status": "incomplete" if counts["unsupported"] else "passed",
        "ledgerComplete": len(rows) == 275 and all(row["status"] in {"passed", "failed", "unsupported"} for row in rows),
        "scope": "Synthesizer V Studio 2.3.0 pure Frida hybrid baseline",
        "sourceContracts": str(CONTRACTS.relative_to(ROOT)),
        "sourceContractTarget": source.get("target"),
        "contractCount": len(rows),
        "counts": counts,
        "pythonHostEvidence": "Python scheduler and fixed Lua business scripts",
        "typescriptHostEvidence": "TypeScript runner implemented; matching live host evidence is still unsupported",
        "limitations": [
            "This ledger records every row without turning specifications or old adapter evidence into current host proof.",
            "Unsupported rows retain their missing ABI evidence and next step.",
        ],
        "rows": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = build(args.out, args.fixture)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "contractCount": report["contractCount"], "counts": report["counts"], "ledgerComplete": report["ledgerComplete"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
