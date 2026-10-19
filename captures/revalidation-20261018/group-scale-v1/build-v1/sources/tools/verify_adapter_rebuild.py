"""Rebuild frozen adapter privately; compare whole DLL except link metadata.

Does not deploy or contact a host. Only COFF/export timestamps and PE checksum
are excluded; all other bytes, including every section, must match exactly.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import pefile

ROOT = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser()
p.add_argument('--sources', type=Path, required=True); p.add_argument('--out', type=Path, required=True)
a = p.parse_args(); sources, out = a.sources.resolve(), a.out.resolve()
assert sources.is_relative_to(ROOT/'captures') and out.is_relative_to(sources.parent) and not out.is_relative_to(sources) and not out.exists()
out.mkdir(parents=True); (out/'tool.py').write_bytes(Path(__file__).read_bytes())
report = {'status':'incomplete','checks':[],'commands':[],
          'limits':['Whole rebuilt DLL provenance except three explicitly recorded volatile link fields; no live behavior proof.']}
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def check(label, condition):
    report['checks'].append({'label':label,'passed':bool(condition)}); assert condition,label
try:
    manifest = json.loads((sources/'manifest.json').read_bytes()); known = {r['path']:r['sha256'] for r in manifest}
    for row in manifest: check('frozen '+row['path'], sha(sources/row['path']) == row['sha256'])
    check('adapter entry source captured', 'adapter/src/main.c' in known)
    working = out/'working'; shutil.copytree(sources,working)
    command = ['cmd.exe','/d','/c','build.bat']
    with (out/'output.log').open('wb') as log:
        result = subprocess.run(command,cwd=working/'adapter',stdout=log,stderr=subprocess.STDOUT)
    report['commands'].append({'argv':command,'cwd':str(working/'adapter'),'exit_code':result.returncode})
    check('frozen complete adapter compiles',result.returncode == 0 and 'Build SUCCESS:' in (out/'output.log').read_text(encoding='utf-8'))
    def normalized(path):
        raw=bytearray(path.read_bytes())
        with pefile.PE(data=bytes(raw)) as pe:
            fields = [(pe.FILE_HEADER,'TimeDateStamp'),(pe.OPTIONAL_HEADER,'CheckSum'),(pe.DIRECTORY_ENTRY_EXPORT.struct,'TimeDateStamp')]
            masks = [{'field':type(obj).__name__+'.'+key,'offset':obj.get_field_absolute_offset(key),'value':getattr(obj,key)} for obj,key in fields]
        for row in masks: raw[row['offset']:row['offset']+4] = b'\0'*4
        return bytes(raw),masks
    actual, rebuilt = sources/'adapter/dwmapi.dll',working/'adapter/dwmapi.dll'
    original, original_masks = normalized(actual); generated, generated_masks = normalized(rebuilt)
    report.update(captured_sha256=sha(actual),rebuilt_sha256=sha(rebuilt),original_link_metadata=original_masks,rebuilt_link_metadata=generated_masks)
    check('same size and field positions',len(original) == len(generated) and [r['offset'] for r in original_masks] == [r['offset'] for r in generated_masks])
    report['difference_count'] = sum(x != y for x,y in zip(original,generated))
    check('whole DLL identical except link metadata', original == generated)
    report['normalized_sha256'] = hashlib.sha256(original).hexdigest()
    report['status'] = 'passed_whole_adapter_frozen_rebuild'
finally: (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'status':report['status'],'checks':len(report['checks']),'difference_count':report.get('difference_count')}))
