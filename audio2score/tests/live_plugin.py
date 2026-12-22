"""在隔离的 SV1 中同时提取多段人声，核对分轨、时间偏移和新版分析窗口。"""

import argparse
import hashlib
import os
import shutil
import time
from pathlib import Path
from unittest.mock import patch

from audio2score.model import LANGUAGES, SV1, SV1_SHA256, checked_file
from audio2score.probe import HERE, prepare_flat
from audio2score.workspace import private_workspace
from tools import host_session as host


SETUP = '''
local p = SV:getProject()
assert(p:getNumTracks() == 1 and p:getTrack(1):getNumGroups() == 1 and
       p:getTrack(1):getGroupReference(1):getTarget():getNumNotes() == 0, "Expected a blank project")
if not SVMCP.args.blank then
    local marker = SV:create("Note")
    marker:setTimeRange(0, SV.QUARTER)
    marker:setPitch(60)
    marker:setLyrics("la")
    local group = SV:create("NoteGroup")
    group:setName("Marker")
    group:addNote(marker)
    p:newUndoRecord()
    p:addNoteGroup(group)
    local ref = SV:create("NoteGroupReference")
    ref:setTarget(group)
    p:getTrack(1):addGroupReference(ref)
end
return true
'''

VERIFY = '''
local p, args = SV:getProject(), SVMCP.args
local first = p:getTrack(1)
if not args.blank then
    local marker = first:getGroupReference(2):getTarget()
    assert(first:getNumGroups() == 2 and marker:getNumNotes() == 1 and
           marker:getNote(1):getPitch() == 60 and marker:getName() == "Marker", "Lead changed")
end
local result = {}
for i, name in ipairs(args.names) do
    local index = #args.names + 1 + i
    if args.blank then index = i == 1 and 1 or index - 1 end
    local input = p:getTrack(i + 1):getGroupReference(1)
    local track = p:getTrack(index)
    assert(track:getNumGroups() == 2, "Expected one extracted group per destination")
    local ref = track:getGroupReference(2)
    local group = ref:getTarget()
    assert(group:getName() == name and group:getNumNotes() > 0, "Missing or misplaced vocal group")
    assert(input:getTimeOffset() == ref:getTimeOffset(), "Extracted group offset differs from audio")
    assert(input:getTimeOffset() == (i == 1 and 2 * SV.QUARTER or 0), "Source offset changed")
    local last, notes = -1, {}
    for j = 1, group:getNumNotes() do
        local note = group:getNote(j)
        assert(note:getOnset() >= last and note:getEnd() > note:getOnset(), "Invalid note boundary")
        last = note:getEnd()
        notes[j] = {onset=note:getOnset(), duration=note:getDuration(), pitch=note:getPitch(),
                    lyric=note:getLyrics(), phonemes=note:getPhonemes()}
    end
    result[i] = {track=index, notes=notes, offset=ref:getTimeOffset(), pitchOffset=ref:getPitchOffset()}
end
return result
'''


EXTRACTION_LANGUAGES = ('auto', *LANGUAGES)

# Short, fully identified recordings used in the SV2 comparison. A count alone
# misses a dropped nasal or a final consonant assigned to the preceding note.
JAPANESE_CASES = {
    '2ccdc2fcc51adf391ff84c98d3e58a13e07fefa1ed0df908ec23ab4925f82647': (97, 49, 'ん'),
    '77a87364ef72dcc2f29943246d7580d27e978c95964057dd17eb1c18d5da8670': (31, 31, 'く'),
}


def check(clips: list[Path], blank: bool, lyrics: bool, language: str = 'japanese') -> None:
    if language not in EXTRACTION_LANGUAGES:
        raise ValueError(f'提取语言必须是 {", ".join(EXTRACTION_LANGUAGES)} 中的一项')
    if not 2 <= len(clips) <= 8:
        raise ValueError('需要 2 到 8 段能提取出音符的人声')
    with private_workspace() as root:
        prepare_flat(root)
        model = checked_file(SV1 / 'audio2score.dnni', SV1_SHA256)
        _ = (root / 'audio2score.dnni').write_bytes(model)
        _ = shutil.copyfile(HERE / 'audio2score_v2.dnni', root / 'plugins' / 'audio2score_v2.dnni')
        _ = shutil.copyfile(HERE / 'build' / 'drive.dll', root / 'plugins' / 'drive.dll')
        engine = root / host.ENGINE_IMAGE
        # The earlier loader looked up SV2 under ProgramFiles. Give only the
        # disposable host an empty installation root, even if SV2 is installed.
        empty = root / 'empty'
        empty.mkdir()
        with patch.dict(os.environ, {'SVMCP_HOST_EXE': str(root / host.HOST_IMAGE), 'PROGRAMFILES': str(empty)}):
            process, info = host.start_host({'SV_A2S_HOST': str(engine)})
        try:
            if not host.owns_mcp(process, info['pid']) or Path(info['executable']) != engine:
                raise RuntimeError('专用宿主身份不符')
            if not info['window']['enabled'] or info['window']['otherWindows'] or any(info['project'].values()):
                raise RuntimeError('专用宿主不是空白工程或存在额外窗口')
            if not any(p['name'] == 'drive.dll' and p['ok'] for p in info['plugins']):
                raise RuntimeError(f"测试插件加载失败，{info['plugins']}")
            host.call_tool('sv_eval', {'source': SETUP, 'args': {'blank': blank}})
            for clip in clips:
                host.call_tool('sv_add_audio_track', {'path': str(clip)})
            host.call_tool('sv_eval', {'source': '''
local p = SV:getProject()
p:newUndoRecord()
p:getTrack(2):getGroupReference(1):setTimeOffset(2 * SV.QUARTER)
return true
'''})
            before = host.call_tool('sv_project_overview')['tracks']
            signal = root / 'start.tmp'
            _ = signal.write_text(f"{info['pid']} {len(clips)} {int(lyrics)} {language}", encoding='ascii')
            _ = signal.rename(root / 'a2s-start')
            deadline = time.monotonic() + 180
            expected = 1 + 2 * len(clips) - int(blank)
            while True:
                if process.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError('提取未完成，测试实例已退出或超时')
                if (root / 'a2s-error').exists():
                    raise RuntimeError((root / 'a2s-error').read_text('utf-8'))
                tracks = host.call_tool('sv_project_overview')['tracks']
                if len(tracks) >= expected:
                    break
                time.sleep(0.25)
            sources = tracks[1:1 + len(clips)]
            if len(tracks) != expected or not all(t['instrumental'] and t['audioExists'] for t in sources):
                raise RuntimeError('提取后的轨道数或原始音频轨不符合预期')
            args = {'blank': blank, 'names': [clip.stem for clip in clips]}
            result = host.call_tool('sv_eval', {'source': VERIFY, 'args': args})
            if lyrics and language == 'japanese':
                for clip, output in zip(clips, result, strict=True):
                    with clip.open('rb') as stream:
                        expected = JAPANESE_CASES.get(hashlib.file_digest(stream, 'sha256').hexdigest())
                    if expected:
                        count, index, lyric = expected
                        notes = output['notes']
                        if len(notes) != count or notes[index - 1]['lyric'] != lyric:
                            raise RuntimeError(f'{clip.name} 应有 {count} 个音符，第 {index} 个应为「{lyric}」')
            for step, done in [('undo', 'undone'), ('redo', 'redone')]:
                (root / f'a2s-{step}').touch()
                response = root / f'a2s-{done}'
                while not response.exists():
                    if process.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError(f'没有收到 {step} 的执行结果')
                    time.sleep(0.1)
                ok, windows, frames, fallbacks = map(int, response.read_text('ascii').split())
                if not ok or windows < len(clips) or frames <= 0 or fallbacks:
                    raise RuntimeError(f'{step} 结果 {ok}，窗口 {windows}，帧 {frames}，回退 {fallbacks}')
                expected_tracks = before if step == 'undo' else tracks
                actual_tracks = host.call_tool('sv_project_overview')['tracks']
                if actual_tracks != expected_tracks:
                    raise RuntimeError(f'{step} 后的轨道与预期不一致，预期 {expected_tracks}，实际 {actual_tracks}')
            if host.call_tool('sv_eval', {'source': VERIFY, 'args': args}) != result:
                raise RuntimeError('重做后各轨的音符、歌词或偏移与提取结果不一致')
            if (root / 'audio2score.dnni').read_bytes() != model:
                raise RuntimeError('测试宿主的原模型被修改')
            print(f'整批撤销和重做通过。新版分析完成 {windows} 个窗口，共 {frames} 帧，回退 {fallbacks} 次。')
        finally:
            code = host.stop_host(process)
            if code != 0:
                raise RuntimeError(f'专用宿主退出码为 {code}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    _ = parser.add_argument('clips', type=Path, nargs='+')
    _ = parser.add_argument('--blank', action='store_true', help='验证空白首轨只复用一次')
    _ = parser.add_argument('--lyrics', action='store_true', help='启用歌词识别')
    _ = parser.add_argument('--language', choices=EXTRACTION_LANGUAGES, default='japanese', help='提取语言，默认日语')
    options = parser.parse_args()
    check([clip.resolve(strict=True) for clip in options.clips], options.blank, options.lyrics, options.language)
