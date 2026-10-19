"""Retain source baseline and inspect official creation/attachment via IDA MCP.

No live host calls, model writes, deployment or IDB modification. Source
snapshots preserve the pre-existing dirty worktree instead of using HEAD.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/object-creation-v1'


def snapshot(output, built=False, batch=BATCH, extra=()):
    out = Path(output).resolve()
    batch = Path(batch).resolve()
    if not batch.is_relative_to(ROOT / 'captures') or out.exists() or not out.is_relative_to(batch):
        raise ValueError('Use NEW output below the selected captures batch')
    out.mkdir(parents=True)
    files = [p for p in (ROOT / 'sdk/backend/live').glob('*') if p.suffix in ('.c', '.cpp', '.h')]
    files += [ROOT / rel for rel in ('sdk/include/sv_sdk.h', 'sdk/backend/live/AGENTS.md',
              'adapter/dwmapi.def', 'sdk/tests/run_native_regressions.py',
              'docs/C_ABI_REVALIDATION.md', 'docs/REVALIDATION.md', 'docs/SESSION_STATE.md')]
    files += [ROOT / 'tools' / name for name in (
        'audit_object_creation_ida.py', 'audit_c_abi_ida.py',
        'probe_object_factory.py', 'verify_object_factory.py',
        'annotate_object_creation_ida.py', 'revalidate_sample_reads.py',
        'revalidate_live_readonly.py', 'probe_model_text_reads.py',
        'probe_var_lifetimes.py', 'probe_track_creation_cases.py', 'verify_track_creation_c.py',
        'deploy_abi_read_fixes.py', 'test_deploy_resume.py', 'check_editor_build.py',
        'annotate_track_creation_c_ida.py')]
    files += [ROOT / rel for rel in ('sdk/build_sdk.bat', 'adapter/build.bat', 'docs/BRIDGE_JSON.md',
              'sdk/tests/test_track_creation.c', 'sdk/tests/test_rpc_track_add.c',
              'sdk/tests/test_session_lifecycle.c', 'sdk/tests/test_thunk_object_setter.c',
              'sdk/tests/test_native_offsets.c', 'sdk/tests/test_layout_semantics.c')]
    if built:
        files += [ROOT / rel for rel in ('adapter/dwmapi.dll', 'sdk/lib/libsv_live.a', 'sdk/lib/sv_mock.dll')]
    for relative in extra:
        path = (ROOT / relative).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            raise ValueError('Extra snapshot source must be an existing workspace file')
        files.append(path)
    manifest = []
    for source in sorted(set(files)):
        rel = source.relative_to(ROOT)
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        manifest.append({'path': rel.as_posix(), 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()})
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    return {'sources': len(manifest), 'output': str(out)}


def capture(db, output):
    import ida_bytes
    from audit_c_abi_ida import capture_functions
    targets = {'factory_invoker': 0x140B865B0, 'track_add_ref_invoker': 0x140B8E4E0,
               'project_add_track_invoker': 0x140B8FDA0,
               'track_add_ref_body': 0x140BA88D0, 'project_add_track_body': 0x140B9F300}
    tables = {0x14159A9A8: 3, 0x14159AB78: 3, 0x14159AF08: 3}
    assert all(int.from_bytes(ida_bytes.get_bytes(ea + 16, 8), 'little') == target for ea, target in (
        (0x14159A9A8, targets['factory_invoker']), (0x14159AB78, targets['track_add_ref_invoker']),
        (0x14159AF08, targets['project_add_track_invoker'])))
    return capture_functions(db, output, targets, tables)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot', type=Path, required=True)
    parser.add_argument('--built', action='store_true')
    parser.add_argument('--batch', type=Path, default=BATCH)
    parser.add_argument('--include', type=Path, nargs='*', default=[])
    args = parser.parse_args()
    print(json.dumps(snapshot(args.snapshot, args.built, args.batch, args.include)))
