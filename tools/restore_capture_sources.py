"""Verify or restore capture source copies from maintained Git history.

Default: verify every indexed historical version without creating files.
Use --all to restore copies from the cleanup-time HEAD, or --path PATH for
one copy. --sha256 selects an older recorded version of that path.
"""
import argparse,hashlib,json,subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
INDEX=ROOT/'captures/source-index.json'

def digest(data):return hashlib.sha256(data).hexdigest()

def load_blob(oid):
    return subprocess.run(['git','cat-file','blob',oid],cwd=ROOT,capture_output=True,check=True).stdout

def restore(args):
    data=json.loads(INDEX.read_bytes())
    if data['format']!=2:raise ValueError('Unsupported capture source index format')
    entries=[{**copy,'git_blob':source['git_blob']} for source in data['sources'] for copy in source['copies']]
    if args.sha256 and not args.path:raise ValueError('--sha256 requires --path')
    if args.path:
        name=Path(args.path).as_posix();entries=[x for x in entries if x['path']==name and (x['sha256']==args.sha256 if args.sha256 else x.get('head',True))]
        if len(entries)!=1:raise ValueError('Select one indexed version with --sha256')
    elif args.all:entries=[x for x in entries if x.get('head',True)]
    blobs={};verified=0;written=0
    for entry in entries:
        oid=entry['git_blob']
        if oid not in blobs:blobs[oid]=load_blob(oid)
        raw=blobs[oid]
        if entry['transform']=='lf_to_crlf':raw=raw.replace(b'\n',b'\r\n')
        elif entry['transform']!='identity':raise ValueError('Unknown byte transform')
        if len(raw)!=entry['bytes'] or digest(raw)!=entry['sha256']:raise ValueError('Git bytes differ: '+entry['path'])
        verified+=1
        if args.all or args.path:
            path=(ROOT/entry['path']).resolve()
            if not path.is_relative_to(ROOT/'captures'):raise ValueError('Capture path escapes workspace')
            if path.exists():
                if not path.is_file() or path.read_bytes()!=raw:raise ValueError('Existing capture differs; retained: '+str(path))
                continue
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw);written+=1
    print(json.dumps({'verified_versions':verified,'restored_files':written,'mode':'restore' if args.all or args.path else 'verify'}))

def main():
    parser=argparse.ArgumentParser(description=__doc__);group=parser.add_mutually_exclusive_group();group.add_argument('--all',action='store_true');group.add_argument('--path');parser.add_argument('--sha256');restore(parser.parse_args())

if __name__=='__main__':main()
