"""Read-only MCP/IDA spot checks, comparing database bytes with the input image.

Does not rename, annotate, patch, save or close the user's IDA database.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import queue
import subprocess
import threading

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    out = (ROOT / args.out).resolve()
    if not out.is_relative_to((ROOT / "captures").resolve()) or out.exists():
        raise SystemExit("Output must be a NEW directory below captures")
    out.mkdir(parents=True, exist_ok=False)
    config = json.loads((ROOT / ".pi/mcp.json").read_text(encoding="utf-8"))["mcpServers"]["ida"]
    with (out / "stderr.log").open("w", encoding="utf-8") as errors:
        process = subprocess.Popen([config["command"], *config["args"]], cwd=ROOT,
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors,
                                   text=True, encoding="utf-8")
        replies = queue.Queue()

        def reader():
            for line in process.stdout:
                replies.put(line)

        threading.Thread(target=reader, daemon=True).start()
        frames = []

        def request(method: str, params: dict):
            serial = len([f for f in frames if f["direction"] == "request"]) + 1
            frame = {"jsonrpc": "2.0", "id": serial, "method": method, "params": params}
            frames.append({"direction": "request", "frame": frame})
            process.stdin.write(json.dumps(frame) + "\n")
            process.stdin.flush()
            while True:
                response = json.loads(replies.get(timeout=60))
                frames.append({"direction": "response", "frame": response})
                (out / "transcript.json").write_text(json.dumps(frames, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                if response.get("id") == serial:
                    if "error" in response or response.get("result", {}).get("isError"):
                        raise RuntimeError(response)
                    return response["result"]

        def call(name: str, arguments: dict):
            result = request("tools/call", {"name": name, "arguments": arguments})
            print(name + ": " + json.dumps(result, ensure_ascii=False)[:900], flush=True)
            return result

        try:
            request("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                   "clientInfo": {"name": "sv2-independent-revalidation", "version": "1"}})
            process.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
            process.stdin.flush()
            call("list_databases", {})
            call("reference", {"query": "Database path sha256 metadata functions get_all get_disassembly bytes get_bytes"})
            call("open_database", {"path": str(ROOT / "captures/synthv-unpacked-fixed.exe.i64")})
            code = '''import hashlib, json, ida_bytes, ida_loader, ida_nalt
from pathlib import Path
image = Path(db.path)
expected = Path(r"E:\\Github\\SV2\\captures\\synthv-unpacked-fixed.exe")
assert image.resolve() == expected.resolve(), str(image)
raw = image.read_bytes()
targets = [0x140BA0CD0, 0x140B95260, 0x140BBF2E0, 0x140BF0690, 0x140B94F90, 0x140BA24B0]
functions = {f.start_ea: f for f in db.functions.get_all() if f.start_ea in targets}
rows = []
for ea in targets:
    f = functions.get(ea)
    if f is None:
        rows.append({"va": hex(ea), "error": "not a recognized function entry"})
        continue
    size = f.end_ea - f.start_ea
    body = ida_bytes.get_bytes(ea, size)
    disk = raw[ea - 0x140000000:ea - 0x140000000 + size]
    rows.append({"va": hex(ea), "end_va": hex(f.end_ea), "bytes_equal_flat_rva": body == disk,
                 "bytes_sha256": hashlib.sha256(body).hexdigest(),
                 "disassembly": db.functions.get_disassembly(f)})
result = {"input_path": str(image), "idb_path": ida_loader.get_path(ida_loader.PATH_TYPE_IDB),
          "ida_input_sha256": db.sha256, "file_sha256": hashlib.sha256(raw).hexdigest(),
          "image_base": hex(ida_nalt.get_imagebase()), "functions": rows,
          "limit": "Instruction spot checks; inherited labels/types are not independent behavioral proof."}
print(json.dumps(result, ensure_ascii=False))
'''
            result = call("execute_python", {"code": code, "timeout": 45})
            (out / "analysis.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait(timeout=10)


if __name__ == "__main__":
    main()
