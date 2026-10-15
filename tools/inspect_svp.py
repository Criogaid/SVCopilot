"""
inspect_svp.py - 解析与验证 Synthesizer V .svp 工程文件结构 (纯 JSON 模型)
"""
import json
import os
import glob

def find_latest_svp():
    recovery_dir = os.path.expandvars(r"%APPDATA%\Dreamtonics\Synthesizer V Studio 2\recovery\*\*.svp")
    files = glob.glob(recovery_dir)
    if files:
        files.sort(key=os.path.getmtime, reverse=True)
        return files[0]
    return None

def analyze_svp(svp_path):
    print("=" * 60)
    print(f"Inspecting SVP Project: {svp_path}")
    print("=" * 60)
    with open(svp_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    print(f"Version: {data.get('version')}")
    print(f"UUID: {data.get('uuid')}")
    print(f"Time Signature: {data.get('time', {}).get('meter')}")
    print(f"Tempo: {data.get('time', {}).get('tempo')}")
    
    tracks = data.get("tracks", [])
    print(f"\nTracks Count: {len(tracks)}")
    for i, t in enumerate(tracks):
        name = t.get("name")
        db = t.get("mainRef", {}).get("database", {})
        voice = t.get("mainRef", {}).get("voice", {})
        notes = t.get("mainGroup", {}).get("notes", [])
        params = list(t.get("mainGroup", {}).get("parameters", {}).keys())
        print(f"  Track [{i}]: {name}")
        print(f"    Database: {db.get('name') or '(None)'} (lang: {db.get('language')}, phoneset: {db.get('phoneset')})")
        print(f"    Notes Count: {len(notes)}")
        print(f"    Automations: {params}")

if __name__ == "__main__":
    latest = find_latest_svp()
    if latest:
        analyze_svp(latest)
    else:
        print("No sample .svp file found in recovery directory.")
