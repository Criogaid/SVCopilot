"""Replay bounded scalar setter admission; no host calls or live pass claims."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import capstone
from capstone.x86_const import X86_OP_IMM, X86_OP_MEM
from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/mixer-setters-v1'
BASE = 0x140000000
def load(path): return json.loads(Path(path).read_bytes())
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def tokens(path): return re.findall(r'\w+|[^\w\s]', without_comments(Path(path).read_text(encoding='utf-8-sig')))

p = argparse.ArgumentParser()
p.add_argument('--out', type=Path, required=True)
p.add_argument('--checkpoint', type=Path)
p.add_argument('--sources', type=Path)
a = p.parse_args()
out = a.out.resolve()
assert out.is_relative_to(BATCH) and not out.exists()
out.mkdir(parents=True)
(out/'tool.py').write_bytes(Path(__file__).read_bytes())
report = {'status': 'incomplete', 'checks': [], 'inputs': [],
          'limits': ['Static admission with consumer gaps unfixed; no new C live setter/session/undo/pending/FX-preservation or audible proof.']}
def check(label, condition):
    report['checks'].append({'label': label, 'passed': bool(condition)})
    assert condition, label
def read(path):
    report['inputs'].append({'path': str(path), 'sha256': sha(path)})
    return load(path)

try:
    image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    digest = hashlib.sha256(image).hexdigest()
    check('authoritative input', digest == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
    rows = {}
    tables = 0
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    decoder.detail = True
    instructions = {}
    for n in range(1, 6):
        folder = BATCH/f'static-v{n}'
        index = read(folder/'index.json')
        check('phase input '+str(n), index['input_sha256'] == digest and Path(index['idb_path']).resolve() == ROOT/'captures/synthv-unpacked-fixed.exe.i64')
        for item in index['functions']:
            row = read(folder/(item['label']+'.json'))
            start, end = int(row['va'], 16), int(row['end_va'], 16)
            raw = bytes.fromhex(row['bytes_hex'])
            check('whole function '+row['label'], raw == image[start-BASE:end-BASE] and row['va'] == item['va'])
            rows[row['label']] = row
            instructions[row['label']] = list(decoder.disasm(raw, start))
        for table in index['tables']:
            start = int(table['va'], 16)
            raw = bytes.fromhex(table['bytes_hex'])
            check('table range '+table['va'], raw == image[start-BASE:start-BASE+len(raw)] and
                  table['slots'] == [hex(x[0]) for x in struct.iter_unpack('<Q', raw)])
            tables += 1
    check('20 whole functions and seven table ranges', len(rows) == 20 and tables == 7)
    methods = read(BATCH/'static-v1/methods.json')
    registration = read(BATCH/'registrations-v1/registrations.json')
    def calls(label):
        return [i.operands[0].imm for i in instructions[label] if i.mnemonic == 'call' and i.operands[0].type == X86_OP_IMM]
    def writes(label, offset, size):
        return any(i.operands and i.operands[0].type == X86_OP_MEM and i.operands[0].mem.disp == offset and
                   i.operands[0].size == size and i.mnemonic.startswith('mov') for i in instructions[label])
    for short, name, offset, size in (('gain','TrackMixer.setGainDecibel',0x38,8),('pan','TrackMixer.setPan',0x40,8),
                                    ('mute','TrackMixer.setMuted',0x48,1),('solo','TrackMixer.setSolo',0x49,1),('bounced','Track.setBounced',0x48,1)):
        method, entry = methods[name], registration['methods'][name]
        table, closure, body = (int(method[k],16) for k in ('table','closure','body'))
        check(name+' literal/closure/body registration', entry['table'] == method['table'] and entry['body'] == method['body'] and
              entry['arity'] == 1 and entry['body_hex'] == rows[short+'Body']['bytes_hex'] and
              struct.unpack_from('<Q',image,table-BASE+16)[0] == closure and calls(short+'Closure') == [body])
        for field in ('table_site','name_site'):
            site = int(entry[field],16)
            raw = image[site-BASE:site-BASE+7]
            check(name+' RIP LEA '+field, raw[0:2] == b'\x48\x8d' and raw[2]&0xc7 == 0x05)
            target = site+7+int.from_bytes(raw[3:7],'little',signed=True)
            check(name+' literal/table target '+field, target == table if field == 'table_site' else
                  image[target-BASE:target-BASE+len(name.split('.')[1])+1] == name.split('.')[1].encode()+b'\0')
        factory = int(entry['factory_call'],16)
        check(name+' registration factory call', image[factory-BASE] == 0xe8 and
              factory+5+int.from_bytes(image[factory-BASE+1:factory-BASE+5],'little',signed=True) == 0x140f360e0)
        check(name+' expected scalar field store', writes(short+'Body',offset,size))
        if short != 'bounced': check(name+' prepares and commits', 0x140c11cf0 in calls(short+'Body') and 0x140c11b30 in calls(short+'Body'))
    check('bounced separate notification path', 0x140d9b120 in calls('bouncedBody') and
          0x140c11cf0 not in calls('bouncedBody') and 0x140c11b30 not in calls('bouncedBody'))
    for address, value in ((0x1415ec210,-24.0),(0x1415eb8b8,24.0),(0x1415ec190,-1.0),(0x1415eb590,1.0)):
        check('raw double constant '+hex(address), struct.unpack_from('<d',image,address-BASE)[0] == value)
    check('owned snapshot prepare/clear stores', writes('mixerPrepare',0xc8,8) and writes('mixerCommit',0xc8,8) and 0x140c0e9e0 in calls('mixerPrepare'))
    for label in ('actionUndo','actionRedo'):
        check(label+' restores/publishes', 0x140c0be50 in calls(label) and 0x140c11b30 in calls(label))
    action = load(BATCH/'static-v4/index.json')['tables'][0]['slots']
    check('seven action slots only', len(action) == 7 and action[1] == '0x140d9a530' and action[2] == '0x140c14760' and action[6] == '0x140c14670')
    for name in ('sdk/backend/live/sv_access.c','sdk/backend/live/sv_live.c','sdk/backend/live/sv_scalar_setters.cpp','sdk/include/sv_sdk.h'):
        check('consumer execution tokens unchanged '+name, tokens(BATCH/'before-v1'/name) == tokens(ROOT/name))
    def macros(path):
        return {k:v.strip() for k,v in re.findall(r'^\s*#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',without_comments(Path(path).read_text(encoding='utf-8-sig')),re.M)}
    old, current = macros(BATCH/'before-v1/sdk/backend/live/sv_layout.h'), macros(ROOT/'sdk/backend/live/sv_layout.h')
    check('375 existing macros retained plus snapshot', len(old) == 375 and len(current) == 376 and
          all(current.get(k) == v for k,v in old.items()) and current['SV_MIXER_FIELD_UNDO_STATE'] == '0xC8')
    for compiler, standard, language in (('gcc','c11','c'),('g++','c++20','c++')):
        result = subprocess.run([compiler,'-std='+standard,'-Wall','-Wextra','-Werror','-fsyntax-only',
                                 '-I','sdk/include','-I','sdk/backend/live','-x',language,'-'],
                                input='#include "sv_sdk.h"\n#include "sv_layout.h"\n',text=True,
                                cwd=ROOT,capture_output=True)
        check('current headers '+standard, result.returncode == 0)
    if a.checkpoint:
        checkpoint = read(a.checkpoint)
        check('IDA saved and readback', checkpoint['status'] == 'saved_and_readback_passed' and checkpoint['readback_count'] == 10 and
              sha(checkpoint['idb_path']) == checkpoint['idb_sha256'] and sha(checkpoint['notes_path']) == checkpoint['notes_sha256'])
    if a.sources:
        for row in load(a.sources/'manifest.json'):
            check('current final source '+row['path'], sha(a.sources/row['path']) == row['sha256'] == sha(ROOT/row['path']))
    report['status'] = 'passed_static_admission_consumer_gaps_unfixed'
finally:
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'status':report['status'],'checks':len(report['checks'])}))
