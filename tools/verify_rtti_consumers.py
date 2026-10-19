"""Replay selected RTTI identities and actual Win64 cast operands from the PE.

Static binary proof plus unchanged C consumers; no new host execution and no
claim that a readable/vptr-matching pointer has valid RTTI or a live owner.
"""
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess

from capstone import Cs, CS_ARCH_X86, CS_MODE_64, CS_GRP_JUMP
from capstone.x86_const import X86_OP_IMM, X86_OP_MEM, X86_OP_REG, X86_REG_RIP, X86_REG_RSP
from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261019/rtti-current'
SELECTED = ('NESTED_OBJECT', 'PARENT_OBJECT', 'GROUP_REF', 'TRACK', 'PROJECT',
            'NOTE', 'NOTE_GROUP', 'MIXER', 'TIMEAXIS', 'AUTOMATION', 'PLAYBACK',
            'JEFUHNTJ', 'MIDUYS')
METHOD_TYPES = {
    'NestedObject_getIndexInParent': ('NestedObject', 'PARENT_OBJECT'),
    'Note_getPitch': ('Note', 'NOTE'), 'NoteGroup_addNote': ('NoteGroup', 'NOTE_GROUP'),
    'Track_getGroupReference': ('Track', 'TRACK'), 'Project_getTimeAxis': ('Project', 'PROJECT'),
    'TrackMixer_getGainDecibel': ('TrackMixer', 'MIXER'),
    'Automation_getType': ('Automation', 'AUTOMATION'),
    'PlaybackControl_getStatus': ('PlaybackControl', 'PLAYBACK'),
    'TimeAxis_getAllTempoMarks': ('TimeAxis', 'TIMEAXIS'),
    'GroupRef_getTimeOffset': ('NoteGroupReference', 'GROUP_REF'),
}


def zero_states(instructions, reg, reg32):
    """Prove a nonvolatile zero along every ordinary path to an instruction.

    Distinguishes an arity-error arm's clobber followed by return from a path
    reaching a cast. Calls preserve the selected Win64 nonvolatile register;
    exceptional exits do not establish a normal path back to a cast.
    """
    by_address={x.address:x for x in instructions}
    states={instructions[0].address:False};pending=[instructions[0].address]
    while pending:
        address=pending.pop();ins=by_address[address];value=states[address]
        if any(ins.reg_name(r) in (reg,reg32) for r in ins.regs_access()[1]):
            value=ins.mnemonic=='xor' and ins.op_str in (reg+', '+reg,reg32+', '+reg32)
        if ins.mnemonic in ('ret','retf','int3','ud2'):
            continue
        targets=[]
        if ins.group(CS_GRP_JUMP):
            if ins.operands and ins.operands[0].type==X86_OP_IMM:targets.append(ins.operands[0].imm)
            if ins.mnemonic!='jmp':targets.append(address+ins.size)
        else:targets.append(address+ins.size)
        for target in targets:
            if target not in by_address:continue
            merged=value if target not in states else states[target] and value
            if target not in states or merged!=states[target]:states[target]=merged;pending.append(target)
    return states


def main():
    report = {'status': 'incomplete', 'checks': [], 'inputs': [], 'castSites': [],
              'limits': ['Selected type descriptors/call operands and unchanged current C code only.',
                         'Existing C model/history evidence is retained; no new host operation.',
                         'Flag0 is not an arbitrary-pointer/RTTI lifetime or exception-free guarantee.']}

    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        if not value:
            raise AssertionError(label)

    def read(path):
        path = Path(path); data = path.read_bytes()
        report['inputs'].append({'path': str(path.relative_to(ROOT)), 'sha256': hashlib.sha256(data).hexdigest()})
        return data

    try:
        raw = read(ROOT/'captures/synthv-unpacked-fixed.exe'); base = 0x140000000
        check('authoritative image', hashlib.sha256(raw).hexdigest() == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        layout = without_comments(read(ROOT/'sdk/backend/live/sv_layout.h').decode('utf8'))
        macros = dict(re.findall(r'^#define\s+(SV_\w+)\s+(0x[\da-fA-F]+)(?:ULL)?\b', layout, re.M))
        address = {name: int(macros['SV_TD_'+name],16) for name in SELECTED}
        cast = int(macros['SV_VA_DYNAMIC_CAST'],16)
        descriptors = json.loads(read(BATCH/'descriptors.json'))
        check('descriptor database identity', Path(descriptors['idb']).resolve() == ROOT/'captures/synthv-unpacked-fixed.exe.i64')
        for row in descriptors['descriptors']:
            name = row['name'].removeprefix('SV_TD_')
            if name not in address:
                continue
            ea = address[name]; body = bytes.fromhex(row['hex'])
            check(name+' address/complete descriptor', int(row['va'],16)==ea and body==raw[ea-base:ea-base+len(body)])
            check(name+' original encoded name', body[16:]==row['typeName'].encode('ascii')+b'\0')
        decoder = Cs(CS_ARCH_X86, CS_MODE_64); decoder.detail = True
        captured = {}
        for directory in ('static-v2', 'ref-static'):
            index = json.loads(read(BATCH/directory/'index.json'))
            check(directory+' image/database', index['input_sha256']==descriptors['imageSHA256'] and Path(index['idb_path']).resolve()==ROOT/'captures/synthv-unpacked-fixed.exe.i64')
            for entry in index['functions']:
                row = json.loads(read(BATCH/directory/(entry['label']+'.json')))
                a,b = int(row['va'],16),int(row['end_va'],16)
                check(row['label']+' complete original body', bytes.fromhex(row['bytes_hex'])==raw[a-base:b-base])
                captured[row['label']] = row
                if row['label']=='dynamicCast':
                    continue
                ins = list(decoder.disasm(bytes.fromhex(row['bytes_hex']),a)); sites=[]
                calls=[x for x in ins if x.mnemonic=='call' and x.operands[0].type==X86_OP_IMM and x.operands[0].imm==cast]
                check(row['label']+' cast sites present',bool(calls))
                if row['label']=='Track_getGroupReference':
                    check('arity-failure clobber cannot reach casts',all(zero_states(ins,'rsi','esi').get(x.address,False) for x in calls))
                    definition=next(x for x in ins if x.mnemonic=='xor' and x.op_str=='esi, esi')
                    check('negative-control instruction width',definition.size==2)
                    changed=bytearray.fromhex(row['bytes_hex']);changed[definition.address-a+1]^=1
                    altered=list(decoder.disasm(bytes(changed),a))
                    check('reachable zero-definition corruption rejected',not any(zero_states(altered,'rsi','esi').get(x.address,False) for x in calls))
                # Some BODYs keep zero in a nonvolatile register. An arity
                # failure arm may overwrite it and return before the cast.
                zero={}
                for reg in ('rbx','rbp','rsi','rdi','r12','r13','r14','r15'):
                    reg32={'rbx':'ebx','rbp':'ebp','rsi':'esi','rdi':'edi'}.get(reg,reg+'d')
                    zero[reg32]=zero_states(ins,reg,reg32)
                for i,call in enumerate(ins):
                    if call.mnemonic!='call' or call.operands[0].type!=X86_OP_IMM or call.operands[0].imm!=cast:
                        continue
                    args={}; flag=False; delta=False
                    for previous in ins[max(0,i-8):i]:
                        ops=previous.operands
                        written={previous.reg_name(r) for r in previous.regs_access()[1]}
                        for reg in ('r8','r9'):
                            if written & {reg,reg+'d',reg+'w',reg+'b'}:args.pop(reg,None)
                        if written & {'rdx','edx','dx','dl','dh'}:delta=False
                        if previous.mnemonic=='call':args.clear();delta=False
                        if previous.mnemonic=='lea' and len(ops)==2 and ops[1].type==X86_OP_MEM and ops[1].mem.base==X86_REG_RIP:
                            args[previous.reg_name(ops[0].reg)]=previous.address+previous.size+ops[1].mem.disp
                        if ops and ops[0].type==X86_OP_MEM and ops[0].mem.base==X86_REG_RSP and ops[0].mem.disp==0x20 and previous.mnemonic!='cmp':
                            flag=previous.mnemonic=='mov' and len(ops)==2 and ops[0].size>=4 and ((ops[1].type==X86_OP_IMM and ops[1].imm==0) or (ops[1].type==X86_OP_REG and zero.get(previous.reg_name(ops[1].reg),{}).get(previous.address,False)))
                        if previous.mnemonic=='xor' and previous.op_str=='edx, edx':delta=True
                    check(row['label']+' cast register/stack operands', 'r8' in args and 'r9' in args and flag and delta)
                    sites.append((args['r8'],args['r9']))
                    report['castSites'].append({'body':row['label'],'site':hex(call.address),'source':hex(args['r8']),'target':hex(args['r9']),'vfDelta':0,'reference':0})
                check(row['label']+' wrapper direction', (address['JEFUHNTJ'],address['MIDUYS']) in sites)
                if row['label'] in METHOD_TYPES:
                    cls,target=METHOD_TYPES[row['label']]
                    check(row['label']+' class literal', '"'+cls+'"' in '\n'.join(row['pseudocode']))
                    check(row['label']+' model direction', (address['NESTED_OBJECT'],address[target]) in sites)
                if row['label']=='NoteGroup_addNote':
                    check('addNote argument Note identity', (address['NESTED_OBJECT'],address['NOTE']) in sites)
        # Bounds use PE exception-directory records, not inherited IDA types.
        pe=struct.unpack_from('<I',raw,0x3c)[0]
        rva,size=struct.unpack_from('<II',raw,pe+24+112+24)
        runtime = [(a+base,b+base) for a,b,_ in struct.iter_unpack('<III',raw[rva:rva+size])]
        check('dynamicCast complete unwind bounds', (cast,int(captured['dynamicCast']['end_va'],16)) in runtime)
        repair=json.loads(read(BATCH/'boundary-repair.json'))
        check('old merged boundary disproved', (cast,int(repair['before']['end'],16)) not in runtime)
        check('adjacent independent function', (int(repair['after']['adjacentStart'],16),int(repair['after']['adjacentEnd'],16)) in runtime)
        current = json.loads(read(ROOT/'captures/revalidation-20261019/edit-note-json/live/report.json'))
        check('retained actual C model/history restored', current['status']=='passed_deployed_edit_remove_note_rpc' and current['restored'] and not current['pending_remote_completion'])
        for path,sha in current['sources'].items():
            if path.endswith('/sv_layout.h') or not path.startswith('sdk/'):
                continue
            check('unchanged current C consumer '+path, hashlib.sha256(read(ROOT/path)).hexdigest()==sha)
        # Header/thunk modifications are comments only, including all macros,
        # signatures and the correctly ordered current wrapper cast call.
        for relative in ('sdk/backend/live/sv_layout.h','sdk/backend/live/sv_thunk.c'):
            old=subprocess.check_output(['git','show','b6ac222:'+relative],cwd=ROOT).decode('utf8')
            new=read(ROOT/relative).decode('utf8')
            check('unchanged execution tokens '+relative, re.findall(r'\S+',without_comments(old))==re.findall(r'\S+',without_comments(new)))
        report['status']='passed_selected_rtti_and_current_consumers'
    finally:
        (BATCH/'replay.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(report['status'])


if __name__=='__main__':
    main()
