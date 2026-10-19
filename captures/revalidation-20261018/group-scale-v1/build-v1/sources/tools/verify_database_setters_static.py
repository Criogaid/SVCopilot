"""Replay DB binding ownership/history bytes and unchanged unsafe consumers.

Read-only offline verifier. No live calls; source findings are lexical and do
not establish a crash or all descriptor/transaction semantics.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from audit_c_abi_ida import without_comments

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/database-setters-v1'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--checkpoint',type=Path);p.add_argument('--sources',type=Path)
    a=p.parse_args();out=a.out.resolve();assert not out.exists() and out.is_relative_to(BATCH)
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],
            'limits':['Static bytes/source defects only; no new host setter call or runtime ownership trace.',
                      'static-v1 labels databaseActionUndo/Perform were inverted; offsets and slots determine actual history direction.']}
    def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
    def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    def check(label,condition):
        report['checks'].append({'label':label,'passed':bool(condition)})
        assert condition,label
    def code(path):return without_comments(Path(path).read_text(encoding='utf-8'))
    def tokens(path):return re.findall(r'"(?:\\.|[^"\\])*"|\w+|[^\s]',code(path))
    try:
        raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative unpacked input',hashlib.sha256(raw).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        def image(address,count):return raw[address-0x140000000:address-0x140000000+count]
        cs=Cs(CS_ARCH_X86,CS_MODE_64);functions={}
        expected={'databaseSetter':0x140C0F490,'descriptorEqual':0x140C187D0,
                  'descriptorAssign':0x140767DB0,'descriptorCopy':0x14070A830,
                  'databaseActionUndo':0x140C144E0,'databaseActionPerform':0x140C145B0,
                  'databasePanelApply':0x140D7A380,'databasePanelSelection':0x140D7AE00,
                  'actionPerformBridge':0x140D9A530}
        for folder,count in [('static-v1',8),('static-v2',1)]:
            index=load(BATCH/folder/'index.json');check(folder+' function count',len(index['functions'])==count)
            check(folder+' input identity',index['input_sha256']==hashlib.sha256(raw).hexdigest())
            for row in index['functions']:
                e=load(BATCH/folder/(row['label']+'.json'));start,end=int(e['va'],16),int(e['end_va'],16)
                check(row['label']+' complete bytes',start==expected[row['label']] and bytes.fromhex(e['bytes_hex'])==image(start,end-start))
                instructions=list(cs.disasm(bytes.fromhex(e['bytes_hex']),start));functions[row['label']]=instructions
                check(row['label']+' instruction starts',all(any(i.address==int(site['ea'],16) for i in instructions) for site in e['instructions']))
            for table in index['tables']:
                start=int(table['va'],16);body=bytes.fromhex(table['bytes_hex'])
                check(folder+' table bytes',start==0x14159D7C0 and image(start,len(body))==body)
                check(folder+' table slots',[hex(v) for v in struct.unpack('<'+'Q'*(len(body)//8),body)]==table['slots'])
        def at(address):
            found=[i for seq in functions.values() for i in seq if i.address==address]
            assert found,hex(address)
            return found[0]
        def instruction(label,address,mnemonic,operands):
            i=at(address);check(label,i.mnemonic==mnemonic and i.op_str==operands)
        def target(label,address,expected_target):
            i=at(address);check(label,i.mnemonic in ('call','jmp') and i.op_str==hex(expected_target))
        instruction('only low mode byte saved',0x140C0F490,'mov','byte ptr [rsp + 0x18], r8b')
        target('descriptor equality first',0x140C0F4BF,0x140C187D0)
        instruction('equal branch to input consume',0x140C0F4C6,'jne','0x140c0f75d')
        instruction('nonzero mode guard',0x140C0F566,'cmp','byte ptr [rsp + 0xc0], 0')
        instruction('mode zero skips history action',0x140C0F56E,'je','0x140c0f679')
        instruction('history action allocation184',0x140C0F58B,'mov','ecx, 0xb8')
        instruction('initial perform skip flag',0x140C0F5BA,'mov','byte ptr [r12 + 0x40], 1')
        instruction('action old descriptor offset72',0x140C0F5CB,'mov','qword ptr [r12 + 0x48], r13')
        instruction('action new descriptor offset128',0x140C0F649,'lea','rcx, [r12 + 0x80]')
        target('copy new descriptor into action',0x140C0F659,0x14070A830)
        target('assign before event',0x140C0F688,0x140767DB0)
        instruction('event allocation136',0x140C0F68D,'mov','ecx, 0x88')
        target('copy descriptor into event',0x140C0F739,0x14070A830)
        target('publish host event',0x140C0F74C,0x140D9B120)
        target('release previous snapshot',0x140C0F757,0x140709AF0)
        target('unconditional input consumption tail',0x140C0F770,0x140709AF0)
        check('copy seven independent retains',sum(i.mnemonic=='lock inc' for i in functions['descriptorCopy'])==7)
        check('assignment seven retains/swaps/releases',all(sum(i.mnemonic==mnemonic for i in functions['descriptorAssign'])==7 for mnemonic in ('lock inc','lock xadd','xchg')))
        check('assignment decrement source',any(i.mnemonic=='mov' and i.op_str=='edi, 0xffffffff' for i in functions['descriptorAssign']))
        table=struct.unpack('<7Q',image(0x14159D7C0,56))
        check('action perform bridge/undo/redo slots',table[1]==0x140D9A530 and table[2]==0x140C145B0 and table[6]==0x140C144E0)
        bridge=functions['actionPerformBridge'];check('first perform skips redo',bridge[0].mnemonic=='cmp' and bridge[0].op_str=='byte ptr [rcx + 0x40], 0' and bridge[-1].mnemonic=='jmp' and bridge[-1].op_str=='qword ptr [rax + 0x30]')
        for label,offset in [('databaseActionUndo','0x80'),('databaseActionPerform','0x48')]:
            sequence=functions[label]
            check(label+' actual descriptor direction',any(i.mnemonic=='lea' and i.op_str.endswith(' + '+offset+']') for i in sequence))
            check(label+' no recursive history',any(i.mnemonic=='xor' and i.op_str=='r8d, r8d' for i in sequence) and any(i.mnemonic=='call' and i.op_str=='0x140c0f490' for i in sequence))
        for site,flag_site in [(0x140D7A96B,0x140D7A960),(0x140D7B0A6,0x140D7B09C),(0x140D7B514,0x140D7B50A),(0x140D7B6AD,0x140D7B6A3)]:
            target('UI call '+hex(site),site,0x140C0F490);instruction('UI boolean mode '+hex(flag_site),flag_site,'mov','r8b, 1')
        before=BATCH/'before-v1'
        for row in load(before/'manifest.json'):
            frozen=before/row['path'];check('preserved '+row['path'],sha(frozen)==row['sha256'])
            path=ROOT/row['path']
            if path.suffix in ('.c','.cpp','.h','.dll','.a'):
                check('unchanged product '+row['path'],tokens(path)==tokens(frozen) if path.suffix in ('.c','.cpp','.h') else sha(path)==sha(frozen))
        scalar=code(ROOT/'sdk/backend/live/sv_scalar_setters.cpp');live=code(ROOT/'sdk/backend/live/sv_live.c')
        bind=scalar.split('void bind_main(void* param) {',1)[1].split('\n}\n',1)[0]
        public=live.split('sv_error_t sv_group_ref_set_database(',1)[1].split('\n}\n',1)[0]
        report['findings']={'bind_gui_without_rtti':not any(term in bind for term in ('SvHostDynamicCastFn','SV_TD_GROUP_REF','SV_TD_TRACK')),
                            'public_unbounded_utf8':bool(re.search(r'MultiByteToWideChar\([^;]*fields\[i\],\s*-1',public)) and 'memchr' not in public,
                            'model_check_before_gui':'sv_is_host_object(ref, SV_REF_ACCESS_BYTES)' in public,
                            'mode_is_byte_not_pointer':True,'action_labels_inverted':True}
        check('retained consumer defects',all(report['findings'].values()))
        if a.checkpoint:
            cp=load(a.checkpoint);check('saved annotations',cp['status']=='saved_and_readback_passed' and cp['readback_count']==7 and sha(cp['idb_path'])==cp['idb_sha256'] and sha(cp['notes_path'])==cp['notes_sha256'])
        if a.sources:
            for row in load(a.sources/'manifest.json'):check('final '+row['path'],sha(a.sources/row['path'])==sha(ROOT/row['path'])==row['sha256'])
        report['status']='passed_static_with_unfixed_consumer_defects'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'status':report['status'],'checks':len(report['checks']),'findings':report.get('findings')}))


if __name__=='__main__':main()
