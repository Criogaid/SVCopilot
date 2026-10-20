"""Offline replay of the reviewed remaining catalogue and its real C/bridge proof."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import subprocess

from extract_structured_bindings_ida import extract_entry_arity
from generate_thunk_catalogue import render
from revalidate_remaining_catalogue import verify_global_absence
from audit_c_abi_ida import without_comments

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261020/remaining-catalogue'
# Explicit review scope from static-v1; future catalogue additions stay pending.
REVIEWED_METHODS=frozenset((
    "ArrangementSelectionState.clearAll",
    "ArrangementSelectionState.clearGroups",
    "ArrangementSelectionState.getSelectedGroups",
    "ArrangementSelectionState.hasSelectedContent",
    "ArrangementSelectionState.hasSelectedGroups",
    "ArrangementSelectionState.hasUnfinishedEdits",
    "ArrangementSelectionState.registerClearCallback",
    "ArrangementSelectionState.registerSelectionCallback",
    "ArrangementSelectionState.selectGroup",
    "ArrangementSelectionState.unselectGroup",
    "ArrangementView.getNavigation",
    "ArrangementView.getSelection",
    "Automation.simplify",
    "CoordinateSystem.getTimePxPerUnit",
    "CoordinateSystem.getTimeViewRange",
    "CoordinateSystem.getValuePxPerUnit",
    "CoordinateSystem.getValueViewRange",
    "CoordinateSystem.setTimeLeft",
    "CoordinateSystem.setTimeRight",
    "CoordinateSystem.setTimeScale",
    "CoordinateSystem.setValueCenter",
    "CoordinateSystem.snap",
    "CoordinateSystem.t2x",
    "CoordinateSystem.v2y",
    "CoordinateSystem.x2t",
    "CoordinateSystem.y2v",
    "GroupSelection.clearGroups",
    "GroupSelection.getSelectedGroups",
    "GroupSelection.hasSelectedGroups",
    "GroupSelection.selectGroup",
    "GroupSelection.unselectGroup",
    "MainEditorView.getNavigation",
    "Note.clone",
    "Note.getEnd",
    "Note.getMusicalType",
    "Note.getRapAccent",
    "Note.getRetakes",
    "Note.setDetune",
    "Note.setLanguageOverride",
    "Note.setMusicalType",
    "Note.setRapAccent",
    "Note.setTimeRange",
    "NoteGroup.clone",
    "NoteGroup.getParameter",
    "NoteGroupReference.clone",
    "NoteGroupReference.getDuration",
    "NoteGroupReference.getEnd",
    "NoteGroupReference.getOnset",
    "NoteGroupReference.isMain",
    "NoteGroupReference.isMuted",
    "NoteGroupReference.setMuted",
    "NoteGroupReference.setTarget",
    "NoteGroupReference.setTimeRange",
    "PitchControlCurve.clone",
    "PitchControlCurve.getValueAt",
    "PitchControlPoint.clone",
    "PlaybackControl.loop",
    "PlaybackControl.stop",
    "Project.addNoteGroup",
    "Project.newUndoRecord",
    "Project.removeNoteGroup",
    "RetakeList.deleteTake",
    "RetakeList.generateTake",
    "RetakeList.getNumTakes",
    "RetakeList.setActiveTake",
    "SV.blackKey",
    "SV.blickRoundTo",
    "SV.finish",
    "SV.getComputedAttributesForGroup",
    "SV.getHostClipboard",
    "SV.getHostInfo",
    "SV.getPhonemesForGroup",
    "SV.print",
    "SV.refreshSidePanel",
    "SV.scaleNotes",
    "SV.scaleTypes",
    "SV.setHostClipboard",
    "SV.setTimeout",
    "SV.showCustomDialog",
    "SV.showCustomDialogAsync",
    "SV.showInputBox",
    "SV.showInputBoxAsync",
    "SV.showMessageBox",
    "SV.showMessageBoxAsync",
    "SV.showOkCancelBox",
    "SV.showOkCancelBoxAsync",
    "SV.showYesNoCancelBox",
    "SV.showYesNoCancelBoxAsync",
    "SelectionStateBase.clearAll",
    "SelectionStateBase.hasSelectedContent",
    "SelectionStateBase.hasUnfinishedEdits",
    "SelectionStateBase.registerClearCallback",
    "SelectionStateBase.registerSelectionCallback",
    "TimeAxis.clone",
    "TimeAxis.getBlickFromSeconds",
    "TimeAxis.getMeasureAt",
    "TimeAxis.getMeasureMarkAt",
    "TimeAxis.getMeasureMarkAtBlick",
    "TimeAxis.getSecondsFromBlick",
    "TimeAxis.getTempoMarkAt",
    "Track.clone",
    "Track.getDisplayColor",
    "Track.getDisplayOrder",
    "Track.getDuration",
    "Track.removeGroupReference",
    "Track.setDisplayColor",
    "TrackInnerSelectionState.clearGroups",
    "TrackInnerSelectionState.clearPitchControls",
    "TrackInnerSelectionState.getSelectedGroups",
    "TrackInnerSelectionState.getSelectedPitchControls",
    "TrackInnerSelectionState.hasSelectedGroups",
    "TrackInnerSelectionState.hasSelectedPitchControls",
    "TrackInnerSelectionState.registerClearCallback",
    "TrackInnerSelectionState.registerSelectionCallback",
    "TrackInnerSelectionState.selectGroup",
    "TrackInnerSelectionState.selectPitchControls",
    "TrackInnerSelectionState.unselectGroup",
    "TrackInnerSelectionState.unselectPitchControls",
    "WidgetValue.getEnabled",
    "WidgetValue.getValue",
    "WidgetValue.setEnabled",
    "WidgetValue.setValue",
    "WidgetValue.setValueChangeCallback",
))


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def independent_arity(body):
    """Decode numeric guards from original bytes, without IDA text/parser."""
    import capstone
    from capstone.x86_const import X86_OP_IMM, X86_OP_MEM, X86_OP_REG
    decoder=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);decoder.detail=True
    code=list(decoder.disasm(bytes.fromhex(body['bytes_hex']),int(body['va'],16)))
    for i,ins in enumerate(code[:96]):
        if ins.address-code[0].address>=256 or ins.group(capstone.CS_GRP_CALL) or ins.group(capstone.CS_GRP_JUMP) or ins.group(capstone.CS_GRP_RET):break
        args=ins.operands
        if ins.mnemonic not in ('mov','movsxd') or len(args)!=2 or args[0].type!=X86_OP_REG or args[1].type!=X86_OP_MEM:continue
        mem=args[1]
        if mem.size!=4 or ins.reg_name(mem.mem.base)!='r8' or mem.mem.index or mem.mem.disp!=16:continue
        reg=ins.reg_name(args[0].reg)
        if ins.mnemonic=='movsxd':reg={'rbx':'ebx','rax':'eax','rcx':'ecx','rdx':'edx','rdi':'edi','rsi':'esi'}.get(reg,reg+'d')
        j=i+1
        if code[j].mnemonic=='lea' and code[j].op_str.startswith('rcx, [rsp'):j+=1
        cmp,branch=code[j:j+2];ops=cmp.operands
        if len(ops)!=2 or ops[0].type!=X86_OP_REG or cmp.reg_name(ops[0].reg)!=reg:continue
        if branch.mnemonic in ('je','jne'):
            if cmp.mnemonic=='test' and ops[1].type==X86_OP_REG and ops[0].reg==ops[1].reg:return 0
            if cmp.mnemonic=='cmp' and ops[1].type==X86_OP_IMM:return ops[1].imm
        if branch.mnemonic!='jge' or cmp.mnemonic!='cmp' or ops[1].type!=X86_OP_IMM or branch.operands[0].type!=X86_OP_IMM:continue
        upper=next((k for k,x in enumerate(code) if x.address==branch.operands[0].imm),None)
        if upper is None:continue
        hi,accepted=code[upper:upper+2];hop=hi.operands
        if hi.mnemonic=='cmp' and accepted.mnemonic=='jle' and len(hop)==2 and hop[0].type==X86_OP_REG and hi.reg_name(hop[0].reg)==reg and hop[1].type==X86_OP_IMM:
            return {'min':ops[1].imm,'max':hop[1].imm}
    return None


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    result={'status':'incomplete','checks':[],'inputs':{},'limits':[
        'Catalogue binding/closure/arity static acceptance is separate from model behavior/history acceptance.',
        'Actual new optional mutation cases are detached simplify and first-index library insert only.',
        'Dialogs, widget callbacks, clipboard, asynchronous execution and arbitrary stale inputs are static only.']}
    def check(label,value):
        result['checks'].append({'label':label,'passed':bool(value)});assert value,label
    def load(path):
        path=Path(path);result['inputs'][str(path.resolve())]=sha(path)
        return json.loads(path.read_bytes().rstrip(b'\0'))
    try:
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('target identity',hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        static=load(BATCH/'static-v1/functions/index.json');bodies={}
        for r in static['functions']:
            f=load(BATCH/'static-v1/functions'/(r['label']+'.json'));bodies[r['label']]=f
            a,b=int(f['va'],16)-0x140000000,int(f['end_va'],16)-0x140000000
            check('complete original '+r['label'],f['bytes_hex']==image[a:b].hex())
        for r in static['tables']:
            a=int(r['va'],16)-0x140000000
            check('original closure table '+r['va'],r['bytes_hex']==image[a:a+len(r['bytes_hex'])//2].hex())
        registrations=load(BATCH/'static-v1/registrations.json')
        check('explicit reviewed bindings',registrations['bindings'].keys()==REVIEWED_METHODS)
        verify_global_absence(registrations,'SV.pitch2freq',ROOT/'captures/synthv-unpacked-fixed.exe')
        for name in ('Project.addNoteGroup','Automation.simplify','SV.getComputedAttributesForGroup',
                     'SV.showMessageBoxAsync','SV.showInputBox','SV.showInputBoxAsync','SV.getHostClipboard','SV.setHostClipboard'):
            body=bodies[name.replace('.','_')+'_body']
            check('independent raw numeric guard '+name,independent_arity(body)==registrations['methods'][name]['arity'])
        # Check inherited selection aliases against the actual addressed calls.
        for label,required in (('register_TrackInnerSelectionState',{0x140B9EDD0,0x140B9DDE0}),
                               ('wrap_nested',{0x140B9EDD0,0x140B9DDE0})):
            body=bodies[label];calls=set()
            for ins in body['instructions']:
                ea=int(ins['ea'],16);offset=ea-0x140000000
                if image[offset:offset+1]==b'\xe8':
                    calls.add(ea+5+int.from_bytes(image[offset+1:offset+5],'little',signed=True))
            check(label+' inherited selection registration',required<=calls)
        for name,row in registrations['methods'].items():
            label=name.replace('.','_')+'_body'
            if label not in bodies:continue
            observed,evidence=extract_entry_arity(bodies[label]['instructions'])
            check('arity extraction '+name,observed==row['arity'] and evidence==row['arity_evidence'])
        refresh=registrations['methods']['SV.refreshSidePanel']
        check('virtual call is inline invoker, not BODY0x40',refresh['body_is_invoker'] and refresh['body']==refresh['invoker']=='0x140b899f0')
        async_body=bodies['SV_showInputBoxAsync_body']['instructions']
        check('signed argc low-DWORD range',extract_entry_arity(async_body)[0]=={'min':3,'max':4})
        for stop in ('call rax','jmp loc_140BC5962','ret','int3'):
            altered=copy.deepcopy(async_body);altered[0]['text']=stop
            check('conservative scan stops at '+stop,extract_entry_arity(altered)==(None,[]))
        clipboard=bodies['SV_getHostClipboard_body']['instructions']
        check('nonclobbering LEA permits zero guard',extract_entry_arity(clipboard)[0]==0)
        altered=copy.deepcopy(clipboard)
        pos=next(i for i,r in enumerate(altered) if '[r8+10h]' in r['text'])
        altered[pos+1]['text']='mov ebx, 0'
        check('argc clobber is refused',extract_entry_arity(altered)==(None,[]))
        maps={k:load(ROOT/'captures'/('thunk-'+k+'.json')) for k in ('tables','arities','returns')}
        check('exact generated C',render(maps['tables'],maps['arities'],maps['returns'])==(ROOT/'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf8'))
        delta=load(BATCH/'catalogue-v1/report.json')
        check('reviewed change scope',set(delta['additions'])=={'SV.scaleTypes','SV.scaleNotes'} and set(delta['removals'])=={'SV.pitch2freq'} and len(delta['corrections'])==6 and not delta['table_corrections'])
        for kind,data in maps.items():
            old=json.loads(subprocess.check_output(['git','show','3c5b5f9:captures/thunk-'+kind+'.json'],cwd=ROOT))
            old.pop('SV.pitch2freq',None)
            for name,row in delta['additions'].items():
                if kind=='tables':old[name]=row['table']
                if kind=='arities':old[name]=row['arity']
            if kind=='arities':
                for name,row in delta['corrections'].items():old[name]=row['after']
            check('only reviewed '+kind+' changes',old==data)
        for name,row in registrations['bindings'].items():
            check('current method table '+name,int(maps['tables'][name],16)==int(row['table'],16))
            if row['arity'] is not None:check('current method arity '+name,maps['arities'][name]==row['arity'])
        for folder,wanted in (('live-before-verified','observed_old_catalogue_registration_errors'),('live-after','passed_catalogue_scales_and_optional_mutations')):
            live=load(BATCH/folder/'report.json')
            check(folder+' closed/restored',live['status']==wanted and live['restored'] and not live['pending_remote_completion'] and all(x['passed'] for x in live['checks']))
            first=load(BATCH/folder/'catalogue-baseline-native.json')['after'];last=load(BATCH/folder/'catalogue-final-native.json')['after']
            check(folder+' full attached model',first['tracks']==last['tracks'])
            check(folder+' clean history',last['history']['count']==last['history']['cursor']==0 and not last['history']['stampMismatch'] and not last['sessionActive'])
            oracle=load(BATCH/folder/'catalogue-official-oracle-native.json')
            check(folder+' real C official Lua',all(oracle[k]==0 for k in ('setupStatus','status','cleanupStatus')) and (BATCH/folder/'official-lua.txt').read_text(encoding='utf8').endswith('\nok'))
            for step in live['steps']:
                request=load(step['request']);value=load(step['output'])
                check(folder+' terminal C/unload',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
                check(folder+' loaded original code',[r['actualHex'] for r in value['loadedByteChecks']]==[r['hex'] for r in request['ranges']] and all(r['match'] for r in value['loadedByteChecks']))
            for row in live['inputs']:check(folder+' retained input '+row['path'],sha(row['path'])==row['sha256'])
        build=load(BATCH/'build-v1/report.json')
        check('SDK/adapter and offline regressions',build['status']=='passed_sdk_and_adapter_builds_sources_frozen' and all(r['exit']==0 for r in build['commands']))
        for r in build['sources']:
            if r['path']=='sdk/backend/live/sv_layout.h':
                frozen=BATCH/'build-v1/sources'/r['path']
                check('original compiled layout hash',sha(frozen)==r['sha256'])
                check('current layout annotations preserve compiled code',without_comments((ROOT/r['path']).read_text(encoding='utf8')).split()==without_comments(frozen.read_text(encoding='utf8')).split())
            elif r['path'].startswith(('sdk/','adapter/')):check('current built source '+r['path'],sha(ROOT/r['path'])==r['sha256'])
        for r in build['outputs']:check('built output '+r['path'],sha(BATCH/'build-v1/outputs'/r['path'])==r['sha256'])
        result['status']='passed_remaining_catalogue_static_and_optional_paths'
    except Exception as exc:result.update(status='failed',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'status':result['status'],'checks':len(result['checks'])}))


if __name__=='__main__':main()
