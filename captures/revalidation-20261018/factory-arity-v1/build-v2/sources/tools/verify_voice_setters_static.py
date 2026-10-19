"""Independent bounded static replay for acoustic setter review; no host calls."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
from audit_c_abi_ida import without_comments

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/voice-setters-v1'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--sources',type=Path)
    parser.add_argument('--checkpoint',type=Path)
    args=parser.parse_args();out=args.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'limits':['STATIC only; no acoustic setter or notify helper was executed.',
              'Inherited labels, calling conventions and decompiler integer types are not evidence.',
              'Old SDK acoustic path remains unfixed; input dictionary ownership and live behavior need verification.']}
    def load(path):return json.loads(Path(path).read_bytes())
    def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    def check(label,value):
        report['checks'].append({'label':label,'passed':bool(value)});assert value,label
    raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    def at(va,count):return raw[va-0x140000000:va-0x140000000+count]
    def call(va,target):
        body=at(va,5)
        check(f'direct call {va:x}->{target:x}',body[0]==0xe8 and va+5+struct.unpack('<i',body[1:])[0]==target)
    try:
        check('authoritative input',hashlib.sha256(raw).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        for folder in ('static-v1','static-v2'):
            index=load(BATCH/folder/'index.json')
            check('IDA input '+folder,index['input_sha256']==hashlib.sha256(raw).hexdigest())
            for row in index['functions']:
                evidence=load(BATCH/folder/(row['label']+'.json'))
                start,end=int(evidence['va'],16),int(evidence['end_va'],16)
                check('whole function '+row['label'],evidence['bytes_equal_flat_rva'] and bytes.fromhex(evidence['bytes_hex'])==at(start,end-start))
        slots=struct.unpack('<3Q',at(0x141599AC0,24))
        check('closure slot2 is B8DB40',slots==(0x140B8DB00,0x140B8DB20,0x140B8DB40))
        check('closure advances to env cell',at(0x140B8DB46,4)==bytes.fromhex('4883c108'))
        call(0x140B8DB4D,0x140BAB510)
        check('closure returns result pointer',at(0x140B8DB52,3)==bytes.fromhex('488bc3'))
        check('typed Track pending guard',at(0x140BAB6D1,7)==bytes.fromhex('83b81806000000'))
        call(0x140BAB746,0x140C118F0);call(0x140BAB756,0x140C10350)
        call(0x140BACB66,0x140C0CD60);call(0x140BACB81,0x140C0F780)
        check('notify takes Ref and byte1',at(0x140BACB61,5)==bytes.fromhex('b201498bcc'))
        check('index main flag test',at(0x140C118F4,4)==bytes.fromhex('80795000'))
        check('index provider field',at(0x140C11901,4)==bytes.fromhex('4c8b4128'))
        check('index provider slot4 and plus1',at(0x140C1191F,5)==bytes.fromhex('ff5020ffc0'))
        check('spacing lower constant',struct.unpack('<f',at(0x1415EB054,4))[0]==0.5)
        check('spacing/consonant upper constant',struct.unpack('<f',at(0x1415EB680,4))[0]==2.0)
        check('spacing uses ordered lower branch then min upper',at(0x140BAC99C,12)==bytes.fromhex('0f2fc177070f28c6f30f5dc1'))
        body=load(BATCH/'static-v1/refSetVoiceInvoker.json')
        instructions={int(r['ea'],16):re.sub(r'\s+',' ',r['text'].split(';')[0].strip()) for r in body['instructions']}
        for va,offset in [(0x140BAB8B8,'0F0'),(0x140BABA34,'0F4'),(0x140BABBB4,'0F8'),(0x140BABD34,'0FC'),(0x140BABEB4,'100'),(0x140BACB3B,'10C'),(0x140BAC9A8,'18C')]:
            check('field store '+offset,'[r12+'+offset+'h]' in instructions[va])
        current=ROOT/'sdk/backend/live/sv_scalar_setters.cpp'
        code=without_comments(current.read_text(encoding='utf-8'))
        voice=code[code.index('void voice_main('):code.index('sv_error_t host_bind_database(')]
        check('legacy mainRef address subtraction',voice.count('reinterpret_cast<uintptr_t>(call.ref) - SV_TRACK_FIELD_MAIN_REF')==1 and 'reinterpret_cast<uintptr_t>(ref) - SV_TRACK_FIELD_MAIN_REF' in voice)
        check('legacy hardcoded reference index0','SV_VA_TRACK_PREPARE_REF_UNDO)(track, 0)' in voice and 'SV_VA_TRACK_COMMIT_REF_UNDO)(track, 0, -1, 1)' in voice)
        check('legacy mismatched postcommit notification',voice.index('SV_VA_TRACK_COMMIT_REF_UNDO')<voice.index('SV_VA_NOTE_MARK_DIRTY') and 'SV_VA_NOTE_MARK_DIRTY)(grp)' in voice)
        check('legacy eight raw acoustic assignments',len(re.findall(r'\*reinterpret_cast<(?:float|int32_t)\*>\(r \+ SV_REF_VOICE_',voice))==8)
        before=BATCH/'before-v1'
        for row in load(before/'manifest.json'):
            path=Path(row['path']);check('baseline retained '+row['path'],sha(before/path)==row['sha256'])
            if path.suffix in ('.dll','.a'):check('product output unchanged '+row['path'],sha(ROOT/path)==row['sha256'])
            elif path.parts[:3]==('sdk','backend','live') and path.suffix in ('.c','.cpp','.h'):
                check('current behavior tokens unchanged '+row['path'],re.findall(r'"(?:\\.|[^"\\])*"|\w+|[^\s]',without_comments((before/path).read_text(encoding='utf-8')))==re.findall(r'"(?:\\.|[^"\\])*"|\w+|[^\s]',without_comments((ROOT/path).read_text(encoding='utf-8'))))
        def macros(path):return dict(re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',without_comments(path.read_text(encoding='utf-8')),re.M))
        check('373 layout values unchanged',len(macros(before/'sdk/backend/live/sv_layout.h'))==373 and macros(before/'sdk/backend/live/sv_layout.h')==macros(ROOT/'sdk/backend/live/sv_layout.h'))
        if args.checkpoint:
            cp=load(args.checkpoint)
            check('IDA four saved notes read back',cp['status']=='saved_and_readback_passed' and cp['readback_count']==4 and sha(cp['idb_path'])==cp['idb_sha256'] and sha(cp['notes_path'])==cp['notes_sha256'])
        if args.sources:
            for row in load(args.sources/'manifest.json'):check('final source '+row['path'],sha(args.sources/row['path'])==sha(ROOT/row['path'])==row['sha256'])
        report['status']='passed_static_legacy_defects_unfixed'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'status':report['status'],'checks':len(report['checks'])}))


if __name__=='__main__':main()
