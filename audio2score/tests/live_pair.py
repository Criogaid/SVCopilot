"""在一个 SV1 测试实例连续分析两个不同长度的片段，检查跨片段状态。"""

import argparse
import json
import shutil
from pathlib import Path

from audio2score.model import load_weights
from audio2score.workspace import private_workspace
from audio2score.probe import HERE, HOP, PLUGIN, prepare_host, read_notes, read_pcm, run_host


def check(first: Path, second: Path) -> None:
    short = read_pcm(first.read_bytes())
    long = read_pcm(second.read_bytes())
    if len(long) <= len(short):
        raise ValueError('请先给较短的人声片段，再给较长的一段')
    weights = load_weights()
    with private_workspace() as root:
        prepare_host(root, short, weights.filters)
        shutil.copyfile(HERE / 'build' / 'reuse.dll', root / 'plugins' / PLUGIN)
        (root / 'second.f32').write_bytes(long)
        last = run_host(root, weights.adapted, 'prototype', len(long) // (4 * HOP))
        a = json.loads((root / 'first.json').read_text('utf-8'))
        b = json.loads((root / 'result.json').read_text('utf-8'))
        if a['pid'] != b['pid'] or a['frames'] != len(short) // (4 * HOP) or a['languages'] != 5:
            raise RuntimeError('连续分析没有使用同一个宿主或第一个片段的维度有误')
        initial = read_notes(a['notes'])
        if not initial or not last:
            raise RuntimeError('连续分析测试需要两段都能提取出音符的人声')
        print(f"同一实例 {a['pid']} 连续返回 {len(initial)} 和 {len(last)} 个音符")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('first', type=Path)
    parser.add_argument('second', type=Path)
    args = parser.parse_args()
    check(args.first, args.second)
