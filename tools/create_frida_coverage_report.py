#!/usr/bin/env python3
"""生成纯 Frida 275 项覆盖台账的真实初始状态。"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CONTRACTS = ROOT / "sdk/contracts/native_methods.json"


def build_report(evidence: Path | None) -> dict[str, Any]:
    source = json.loads(CONTRACTS.read_text(encoding="utf-8"))
    rows = []
    for method, contract in source["methods"].items():
        rows.append(
            {
                "contractId": contract.get("id", method),
                "method": method,
                "status": "unsupported",
                "python": {"status": "unsupported", "result": None},
                "typescript": {"status": "unsupported", "result": None},
                "inputValidation": "not_reached_without_active_lua_context",
                "thread": None,
                "abi": None,
                "callChain": [],
                "rawHostResult": None,
                "exception": None,
                "beforeFinal": None,
                "fixtureSha256": None,
                "cleanup": None,
                "failedCondition": None,
                "unsupportedEvidence": [
                    "No active 2.3.0 lua_State was captured in the exact host.",
                    "No official script context or real SV.getProject call was executed.",
                ],
                "nextStep": "Capture the official script boundary, then rerun this row through the pure Frida MCP.",
            }
        )
    return {
        "status": "incomplete",
        "scope": "2.3.0 pure Frida hybrid baseline",
        "sourceContracts": str(CONTRACTS.relative_to(ROOT)),
        "contractCount": len(rows),
        "counts": {"passed": 0, "failed": 0, "unsupported": len(rows)},
        "evidence": str(evidence) if evidence else None,
        "rows": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = build_report(args.evidence)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "contractCount": report["contractCount"], "counts": report["counts"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
