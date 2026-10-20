"""Check playback admission dependencies against complete native and C evidence.

capture(db, output) runs in authoritative IDA. CLI only reads local evidence;
neither path calls the host, initializes audio, or changes the project.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from annotate_lock_imports_ida import identity
from audit_c_abi_ida import without_comments
from verify_model_scalars import compare_scalar_consumers

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / 'captures/revalidation-20261018/playback-v1'
BATCH = ROOT / 'captures/revalidation-20261019/playback-dependencies'
PHASES = ('static-v1', 'control-implementation-static-v1',
          'transport-dependencies-static-v1', 'transport-dependencies-static-v3',
          'init-dependencies-static-v1', 'control-sample-static-v1',
          'control-stream-static-v1', 'control-source-static-v1',
          'control-embedded-static-v1', 'control-embedded-static-v2',
          'control-stream-static-v2', 'control-audio-init-static-v1')

# Only the production admission/read consumers covered by this review.
DEPENDENCY_ABI = {
    'SV_PLAYBACK_' + suffix for suffix in (
        'AUDIO_INIT_PADDING_FRAMES', 'AUDIO_INIT_ALIGNMENT_FRAMES',
        'AUDIO_WRAPPER_ALLOCATION_BYTES', 'AUDIO_WRAPPER_FIELD_SOURCE',
        'AUDIO_WRAPPER_SLOT_DESTROY', 'AUDIO_WRAPPER_SLOT_INIT',
        'CONTROL_ACCESS_BYTES', 'FIELD_AUDIO_WRAPPER', 'FIELD_LOOP_ENABLED',
        'FIELD_LOOP_START', 'FIELD_OUTPUT_BLOCK_SIZE', 'FIELD_OUTPUT_CHANNELS',
        'FIELD_OUTPUT_RATE', 'FIELD_PAUSE_BEHAVIOR', 'INIT_CONTEXT_FIELD_SOURCE',
        'SAMPLE_FIELD_SOURCE', 'SAMPLE_SLOT_SET_POSITION',
        'STATE_LOOPING', 'STATE_NATIVE_PAUSED', 'STATE_PLAYING',
        'STREAM_ACCESS_BYTES', 'STREAM_FIELD_BLOCK_SIZE', 'STREAM_FIELD_CONTROL_MODE',
        'STREAM_FIELD_INIT_CONTEXT', 'STREAM_FIELD_POSITION_RESET',
        'STREAM_FIELD_SOURCE_RESET', 'STREAM_PREPARE_ACCESS_BYTES',
        'STREAM_SEEK_ACCESS_BYTES', 'STREAM_SLOT_PREPARE_CONTROL',
        'STREAM_SLOT_RESUME_CONTROL', 'STREAM_SLOT_STOP_CONTROL',
        'STREAM_STOP_ACCESS_BYTES')
} | {
    'SV_VA_PLAYBACK_' + suffix for suffix in (
        'AUDIO_WRAPPER_TABLE', 'SAMPLE_AUDIO_INIT', 'SAMPLE_SET_POSITION',
        'STREAM_AUDIO_INIT', 'STREAM_PREPARE_CONTROL', 'STREAM_RESUME_CONTROL',
        'STREAM_SET_POSITION', 'STREAM_STOP_CONTROL')
} | {
    'SV_AUDIO_LAYOUT_' + suffix for suffix in (
        'PROJECT_CHANNELS', 'PROJECT_CHANNELS_X2_A', 'PROJECT_CHANNELS_X2_B',
        'PROJECT_CHANNELS_X4', 'FOUR_CHANNELS', 'ONE_CHANNEL',
        'TWO_CHANNELS_A', 'TWO_CHANNELS_B')
} | {'SV_TD_DOCUMENT_ROOT', 'SV_DOC_FIELD_AUDIO_LAYOUT',
     'SV_VA_TIMEAXIS_SECONDS_FROM_BLICK_NATIVE', 'SvHostSecondsFromBlickFn'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def capture(db, output):
    import idautils
    import idc
    image, idb = identity(db)
    raw = image.read_bytes()
    out = Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    report = {'status': 'incomplete', 'image_sha256': sha(image), 'idb': str(idb),
              'inputs': {}, 'functions': {}, 'tables': {}, 'tool_sha256': sha(__file__)}
    try:
        bodies = {}
        for phase in PHASES:
            folder = OLD / phase
            index_path = folder / 'index.json'
            index = json.loads(index_path.read_bytes())
            assert index['input_sha256'] == report['image_sha256']
            report['inputs'][str(index_path)] = sha(index_path)
            for row in index['functions']:
                path = folder / (row['label'] + '.json')
                body = json.loads(path.read_bytes())
                lo, hi = int(body['va'], 16), int(body['end_va'], 16)
                f = db.functions.get_at(lo)
                assert f and (f.start_ea, f.end_ea) == (lo, hi), str(path)
                code = db.bytes.get_bytes_at(lo, hi - lo)
                assert code.hex() == body['bytes_hex'] and code == raw[lo - 0x140000000:hi - 0x140000000]
                report['inputs'][str(path)] = sha(path)
                report['functions'][hex(lo)] = {'end': hex(hi), 'sha256': hashlib.sha256(code).hexdigest()}
                bodies[row['label']] = body
            for row in index['tables']:
                va, code = int(row['va'], 16), bytes.fromhex(row['bytes_hex'])
                assert db.bytes.get_bytes_at(va, len(code)) == code == raw[va - 0x140000000:va - 0x140000000 + len(code)]
                report['tables'][hex(va)] = {'bytes': len(code), 'sha256': hashlib.sha256(code).hexdigest()}
        # Resolve the previously opaque slot9 EDX input at its actual caller.
        body = bodies['playCore']
        instructions = [{'ea': ea, 'op': idc.print_insn_mnem(ea).lower(),
                         'operands': [idc.print_operand(ea, n).lower().replace(' ', '') for n in (0, 1)]}
                        for ea in idautils.FuncItems(int(body['va'], 16))]
        load = next(i for i in instructions if i['op'] == 'mov' and i['operands'] == ['edx', '[rax+22f8h]'])
        call = next(i for i in instructions if i['ea'] > load['ea'] and i['op'] == 'call')
        assert call['operands'][0] == 'qwordptr[rax+48h]'
        between = [i for i in instructions if load['ea'] < i['ea'] < call['ea']]
        # This exact bounded switch has no implicit-register writers. CMP only
        # reads EDX; every other instruction must leave its aliases untouched.
        assert all(i['op'] in ('mov', 'cmp', 'jz', 'jnz', 'jmp', 'lea', 'cmovz', 'add') for i in between)
        assert not any(i['op'] != 'cmp' and i['operands'][0] in ('rdx', 'edx', 'dx', 'dl', 'dh') for i in between)
        report['slot9_input'] = {'load': hex(load['ea']), 'call': hex(call['ea']),
            'conclusion': 'EDX retains document audio-layout selector across the channel switch; it is not the derived channel count in EBX. Slot9 stores that int32 in stream+28/+741A0. No standalone control invocation.'}
        report['status'] = 'passed_complete_playback_dependencies_current_ida'
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    return {'status': report['status'], 'slot9_input': report['slot9_input']}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--static', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    out = a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    report = {'status': 'incomplete', 'inputs': {}, 'checks': [], 'commands': [],
              'limits': ['No new host calls, product build/deploy or audio/paint/lifetime claim.',
                         'Native dependency ABIs are static; original C control evidence is indirect and limited to loop0/pauseBehavior0, mode0, creation/reuse and full model/history restoration.',
                         'ACCESS_BYTES are SDK admission spans, not host allocation sizes; other virtual implementations retain dynamic guards, not universal ABI proof.']}

    def load(path):
        path = Path(path)
        report['inputs'][str(path)] = sha(path)
        return json.loads(path.read_bytes())

    def check(label, actual, expected=True):
        report['checks'].append({'label': label, 'passed': actual == expected})
        assert actual == expected, label

    try:
        static = load(a.static.resolve())
        check('complete static identity', static['status'], 'passed_complete_playback_dependencies_current_ida')
        for path, digest in static['inputs'].items():
            check('immutable native input ' + path, sha(path), digest)
        frozen = OLD / 'control-live-final-sources-v2'
        manifest = load(frozen / 'manifest.json')
        for row in manifest:
            check('frozen source ' + row['path'], sha(frozen / row['path']), row['sha256'])
        selected = {
            'sdk/backend/live/sv_live.c': ['playback_read_main', 'sv_playback_get_status',
                'sv_playback_get_playhead', 'sv_playback_play', 'sv_playback_pause'],
            'sdk/backend/live/sv_scalar_setters.cpp': ['playback_virtual_method',
                'playback_position_method', 'playback_seek_ready', 'playback_root_link',
                'playback_root', 'playback_stream_control_ready', 'playback_audio_init_ready',
                'playback_sample_target_ready', 'playback_loop_seconds', 'playback_channels',
                'playback_control_ready', 'playback_control_main', 'host_playback_control'],
            'sdk/backend/live/sv_cores.c': ['session_wire_gui', 'session_begin_gui',
                'session_finish_gui', 'session_call_main', 'session_call'],
            'sdk/backend/live/sv_layout.h': ['sv_memory_readable', 'sv_memory_executable',
                'sv_is_host_object', 'sv_playback_head_dependencies_readable',
                'sv_playback_sample_getter_readable'],
        }
        compare_scalar_consumers(frozen, selected, check)
        for name, pattern in (
            ('SessionFinish', r'class SessionFinish\s*\{.*?\n\};'),
            ('PlaybackControlCall', r'struct PlaybackControlCall\s*\{[^}]*\}\s*;'),
        ):
            def aggregate(folder):
                text = without_comments((folder / 'sdk/backend/live/sv_scalar_setters.cpp').read_text(encoding='utf8'))
                return re.findall(r'\w+|[^\w\s]', re.search(pattern, text, re.S)[0])
            check('callback/session layout ' + name, aggregate(ROOT), aggregate(frozen))
        # Replay the original C observations with the maintained raw oracle;
        # --reuse-current's unrelated generic-seek chain is outside this scope.
        argv = [sys.executable, '-X', 'utf8', str(ROOT / 'tools/verify_playback_control.py'),
                '--live', str(OLD / 'control-live-v1'), '--out', str(OLD / out.name)]
        check('raw replay output is new', not (OLD / out.name).exists())
        run = subprocess.run(argv, capture_output=True, text=True, timeout=90)
        report['commands'].append({'argv': argv, 'exit': run.returncode, 'stdout': run.stdout, 'stderr': run.stderr})
        check('raw replay terminal', run.returncode, 0)
        raw = load(OLD / out.name / 'report.json')
        check('actual C raw observations', raw['status'], 'passed_actual_c_control_raw_replay')
        for row in raw['inputs']:
            check('raw input hash ' + row['path'], sha(row['path']), row['sha256'])
        for tool in ('tools/verify_playback_control.py', 'tools/verify_model_scalars.py', __file__):
            path = ROOT / tool
            report['inputs'][str(path)] = sha(path)
        report['dependency_abi'] = sorted(DEPENDENCY_ABI)
        report['slot9_input'] = static['slot9_input']
        report['status'] = 'passed_current_playback_dependency_consumers'
    finally:
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    print(report['status'])


if __name__ == '__main__':
    main()
