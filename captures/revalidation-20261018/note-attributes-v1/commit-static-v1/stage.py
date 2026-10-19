"""Stage only the static attribute milestone and new continuity paragraphs."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[4]
PREFIX = 'captures/revalidation-20261018/note-attributes-v1/'
OUT = ROOT / PREFIX / 'commit-static-v1'


def git(*args, data=None):
    return subprocess.run(['git', *args], cwd=ROOT, input=data, capture_output=True, check=True).stdout


def sha(data): return hashlib.sha256(data).hexdigest()


def main():
    assert ROOT == Path(r'E:\Github\SV2') and not git('diff', '--cached', '--name-only').strip()
    paths = ['sdk/backend/live/sv_layout.h', 'tools/extract_note_attributes_ida.py',
             'tools/verify_note_attributes_static.py', 'tools/annotate_note_attributes_ida.py',
             'tools/checkpoint_note_attributes.py', 'docs/NOTE_ATTRIBUTES_REVALIDATION.md', 'docs/MILESTONE_COMMITS.md']
    markers = [('docs/C_ABI_REVALIDATION.md', '**2026-10-19：Note属性setter静态复核。**'),
               ('docs/REVALIDATION.md', '**2026-10-19：Note.setAttributes静态里程碑。**'),
               ('docs/SESSION_STATE.md', '**2026-10-19 当前接续：Note属性setter静态复核。**')]
    prepared = {}
    for relative, marker in markers:
        data = (ROOT / relative).read_bytes()
        text = data.decode('utf-8').replace('\r\n', '\n')
        head = git('show', 'HEAD:' + relative).decode('utf-8').replace('\r\n', '\n')
        body = text.split('\n\n', 1)[1]
        assert body.startswith(marker)
        stop = body.index('\n\n**2026-10-19', len(marker))
        staged = head.split('\n\n', 1)[0] + '\n\n' + body[:stop] + '\n\n' + head.split('\n\n', 1)[1]
        target = OUT / Path(relative).name
        target.write_bytes(staged.encode('utf-8'))
        prepared[relative] = {'working_sha256': sha(data), 'staged_sha256': sha(target.read_bytes()), 'data': target.read_bytes()}
    git('add', '--', *paths, PREFIX)
    for relative, row in prepared.items():
        oid = git('hash-object', '-w', '--stdin', data=row['data']).decode('ascii').strip()
        git('update-index', '--cacheinfo', '100644', oid, relative)
    names = [name.decode('utf-8') for name in git('diff', '--cached', '--name-only', '-z').split(b'\0') if name]
    assert all(name.startswith(PREFIX) or name in paths or name in prepared for name in names)
    entries = {}
    for entry in git('ls-files', '--stage', '-z').split(b'\0'):
        if not entry: continue
        meta, name = entry.split(b'\t', 1)
        mode, oid, stage = meta.split()
        assert stage == b'0'
        entries[name.decode('utf-8')] = oid
    blobs = git('cat-file', '--batch', data=b'\n'.join(entries[name] for name in names) + b'\n')
    cursor, rows = 0, []
    for name in names:
        end = blobs.index(b'\n', cursor)
        oid, kind, size = blobs[cursor:end].split()
        size = int(size)
        assert oid == entries[name] and kind == b'blob'
        data = blobs[end + 1:end + 1 + size]
        cursor = end + 1 + size + 1
        working = (ROOT / name).read_bytes()
        if name in prepared:
            assert sha(data) == prepared[name]['staged_sha256'] and sha(working) == prepared[name]['working_sha256']
        elif name.startswith('captures/'): assert data == working, name
        else: assert data == working.replace(b'\r\n', b'\n'), name
        rows.append({'path': name, 'sha256': sha(data)})
    assert cursor == len(blobs)
    report = OUT / 'staging.json'
    report.write_text(json.dumps({'status': 'passed_scoped_index_and_raw_bytes', 'files_verified': len(rows), 'files': rows,
        'ledgers': {name: {key: value for key, value in row.items() if key != 'data'} for name, row in prepared.items()}}, indent=2) + '\n', encoding='utf-8')
    git('add', '--', report.relative_to(ROOT).as_posix())
    print(json.dumps({'status': 'passed_scoped_index_and_raw_bytes', 'files_verified': len(rows)}))


if __name__ == '__main__': main()
