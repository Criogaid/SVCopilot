"""
inspect_dnni.py - 解析 Dreamtonics .dnni 专有深度学习模型文件头与 Chunk 结构
"""
import os
import struct
import re

BASE_DIR = r"C:\Program Files\Synthesizer V Studio 2 Pro"
MODELS = ["f0.dnni", "ornamentation.dnni", "payload.dnni", "audio2score.dnni"]

def analyze_dnni():
    print("=" * 60)
    print("Dreamtonics DNNI Model Header Inspection")
    print("=" * 60)
    for model_name in MODELS:
        path = os.path.join(BASE_DIR, model_name)
        if not os.path.exists(path):
            continue
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            header = f.read(512)
        magic, ver = struct.unpack("<II", header[:8])
        strings = re.findall(rb'[a-zA-Z0-9_\-\.]{3,}', header)
        extracted = [s.decode() for s in strings[:8]]
        print(f"\nModel: {model_name} (Size: {size:,} bytes)")
        print(f"  Magic: {hex(magic)} (Expected: 0x7fca00ff), Version: {ver}")
        print(f"  Initial Chunks/Tags: {extracted}")

if __name__ == "__main__":
    analyze_dnni()
