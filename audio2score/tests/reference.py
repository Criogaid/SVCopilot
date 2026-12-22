"""用相邻 SV2 仓库的专用宿主，在新工程中生成无歌词对照。"""

import argparse
import hashlib
import importlib
import json
import sys
import time
from pathlib import Path

from audio2score.workspace import private_workspace


READ_NOTES = """
local p = SV:getProject()
assert(p:getNumTracks() == SVMCP.args.index, "Unexpected track count")
local track = p:getTrack(SVMCP.args.index)
local notes = {}
for _, ref in ipairs(SVMCP.refs(track)) do
    local group, offset = ref:getTarget(), ref:getTimeOffset()
    for i = 1, group:getNumNotes() do
        local note = group:getNote(i)
        local start = SVMCP.toSeconds(offset + note:getOnset())
        local finish = SVMCP.toSeconds(offset + note:getEnd())
        notes[#notes+1] = { start=start, duration=finish-start, pitch=ref:getPitchOffset() + note:getPitch() }
    end
end
return notes
"""


def extract(audio: Path, repo: Path) -> list[dict[str, float]]:
    # The two repositories have different host_session modules. Only SV2 has a PID registry.
    sys.path.insert(0, str(repo / 'tools'))
    host = importlib.import_module('host_session')
    if not host.__file__ or Path(host.__file__).resolve() != repo / 'tools' / 'host_session.py':
        raise RuntimeError('加载的不是指定的 SV2 宿主工具')
    process, info = host.start_host()
    try:
        deadline = time.monotonic() + 60
        while True:
            if process.poll() is not None or info['pid'] != process.pid:
                raise RuntimeError('SV2 对照实例已退出或 PID 不匹配')
            window = info.get('window') or {}
            if window.get('otherWindows', 0):
                raise RuntimeError('SV2 对照实例有额外窗口，停止分析')
            if window.get('enabled') and info.get('project'):
                break
            if time.monotonic() > deadline:
                raise RuntimeError(f'SV2 工程窗口未就绪，PID {process.pid}')
            time.sleep(0.5)
            info = host.call_tool('sv_host_info')
        if info['project']['modified'] or info['project']['fileName']:
            raise RuntimeError('SV2 对照实例已有工程')
        host.call_tool('sv_eval', {'source': '''
local p = SV:getProject()
assert(p:getNumTracks()==1 and p:getTrack(1):getNumGroups()==1 and
       p:getTrack(1):getGroupReference(1):getTarget():getNumNotes()==0, "Expected a blank project")
-- Voice-to-MIDI reuses an empty lead, but sv_extract_notes waits for an added track.
-- Occupy the original track so the conversion has its own unambiguous output.
local marker = SV:create("Note")
marker:setTimeRange(0, SV.QUARTER)
marker:setPitch(60)
marker:setLyrics("la")
p:newUndoRecord()
local group = SV:create("NoteGroup")
group:setName("Reference marker")
group:addNote(marker)
p:addNoteGroup(group)
local ref = SV:create("NoteGroupReference")
ref:setTarget(group)
p:getTrack(1):addGroupReference(ref)
ref:setTimeRange(0, SV.QUARTER)
return true
'''})
        source = host.call_tool('sv_add_audio_track', {'path': str(audio)})
        host.call_tool('sv_render', {'action': 'waitSynthesis'})
        tracks = host.call_tool('sv_project_overview')['tracks']
        if len(tracks) != 2 or not tracks[-1]['instrumental'] or not tracks[-1]['audioExists']:
            raise RuntimeError('导入的音频在专用工程中不可用')
        print(f'SV2 专用实例 {process.pid} 已导入 {audio.name}', flush=True)
        result = host.call_tool('sv_extract_notes', {'trackIndex': source['trackIndex'], 'language': 'japanese',
                                                     'sensitivity': 80, 'roundPitch': True, 'lyrics': False,
                                                     'timeoutSeconds': 45}, timeout=100)
        if len(result['tracks']) != 1 or result['audioOffsetSeconds'] != 0:
            raise RuntimeError(f'提取轨道数或时间偏移异常，{result}')
        track = result['tracks'][0]
        if track['trackIndex'] != source['trackIndex'] + 1:
            raise RuntimeError('新轨道索引与音频不符')
        notes = host.call_tool('sv_eval', {'source': READ_NOTES, 'args': {'index': track['trackIndex']}})
        if len(notes) != sum(group['notes'] for group in track['groups']):
            raise RuntimeError('回读音符数与提取结果不符')
        return sorted(notes, key=lambda note: note['start'])
    finally:
        status = host.stop_host(process)
        if status != 0:
            raise RuntimeError(f'SV2 对照实例未正常退出，PID {process.pid}，退出码 {status}')


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('audio', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--sv2-repo', type=Path, default=Path(__file__).resolve().parents[3] / 'SV2')
    args = parser.parse_args()
    audio = args.audio.resolve(strict=True)
    if args.output.exists():
        parser.error('对照文件已存在，请指定新路径')
    digest = hashlib.sha256(audio.read_bytes()).hexdigest()
    with private_workspace():
        notes = extract(audio, args.sv2_repo.resolve(strict=True))
    if hashlib.sha256(audio.read_bytes()).hexdigest() != digest:
        raise RuntimeError('提取期间音频发生变化')
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump({'audio_sha256': digest, 'notes': notes}, stream, indent=2, allow_nan=False)
    print(f'{audio.name} 提取了 {len(notes)} 个音符，已写入 {args.output}')


if __name__ == '__main__':
    main()
