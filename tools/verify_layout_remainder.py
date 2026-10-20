"""Offline applicability check of the remaining private-address/layout scope.

Reuses complete original semantic owners; static entry/data identity never
stands in for a new callable ABI, mutable state, license or audio acceptance.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct

from audit_c_abi_ida import without_comments
from generate_thunk_catalogue import render
from revalidate_layout_remainder import BATCH,ROOT,REVIEWED_NAMES,BODY_ALIASES,DATA_SLOTS,definitions


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def tokens(text):return re.findall(r'"(?:\\.|[^"\\])*"|\w+|[^\w\s]',without_comments(text))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    result={'status':'incomplete','inputs':{},'checks':[],'scope':sorted(REVIEWED_NAMES),'limits':[
        'Only applicable static declarations/roles; current supported public C behavior keeps its existing domain acceptance.',
        'Unused raw entry aliases are not callable support; imported slots/mutable globals are not immutable loaded-code gates.',
        'Audio ctor/ratio/init effective ignored-return signatures are not a new direct audio initialization test.',
        'No license/session-cache restore, refresh, directory creation, callback or historic unsafe diagnostic execution.']}
    def check(label,value):
        result['checks'].append({'label':label,'passed':bool(value)});assert value,label
    def load(path):
        path=Path(path);result['inputs'][str(path.resolve())]=sha(path)
        return json.loads(path.read_bytes().rstrip(b'\0'))
    try:
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();base=0x140000000
        check('authoritative original identity',hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        captured=load(BATCH/'static-v1/report.json')
        check('current complete IDA boundaries',captured['status']=='captured_remaining_layout_current_originals' and not captured['boundary_changes'])
        for path,digest in captured['original_inputs'].items():check('original semantic owner '+path,sha(path)==digest)
        index=load(BATCH/'static-v1/functions/index.json');bodies={}
        for row in index['functions']:
            body=load(BATCH/'static-v1/functions'/(row['label']+'.json'));bodies[row['label']]=body
            a,b=int(body['va'],16)-base,int(body['end_va'],16)-base
            check('full original bytes '+row['label'],body['bytes_hex']==image[a:b].hex() and body['bytes_equal_flat_rva'])
        for row in index['tables']:
            a=int(row['va'],16)-base
            check('original table prefix '+row['va'],row['bytes_hex']==image[a:a+len(row['bytes_hex'])//2].hex())
        layout=(ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf8')
        frozen=ROOT/'captures/revalidation-20261020/remaining-catalogue/build-v1/sources/sdk/backend/live/sv_layout.h'
        check('current declaration/function tokens match built header',tokens(layout)==tokens(frozen.read_text(encoding='utf8')))
        current=definitions(layout)
        check('reviewed macros unchanged since current IDA capture',all(current[name]==value for name,value in captured['definitions'].items()))
        check('scope includes all declared macros',len(captured['definitions'])==105)
        code=without_comments(layout)
        for name in REVIEWED_NAMES-captured['definitions'].keys():
            check('typed declaration retained '+name,bool(re.search(r'\(\*'+name+r'\)\s*\(',code)) if name!='SvHostRttiLocator' else
                  bool(re.search(r'uint32_t signature, offset, constructor_displacement;\s*uint32_t type_descriptor_rva, hierarchy_rva, self_rva;',code)))
        for name in BODY_ALIASES:check('BODY explicitly distinct from raw core '+name,captured['address_roles'][name]['role']=='script BODY alias, not raw model core')
        for name in DATA_SLOTS:check('non-callable mutable/import location '+name,'entry' not in captured['address_roles'][name]['role'])
        imports=load(ROOT/'captures/revalidation-20261018/inline-signatures-v1/import-abi-v3/report.json')
        check('scoped import observation',imports['status']=='passed_runtime_import_and_owned_process_lock_abi' and
              {(r['name'],r['slot_va']) for r in imports['imports']}=={('RtlEnterCriticalSection','0x1411fb4b0'),('RtlLeaveCriticalSection','0x1411fb4f8')})
        # Map each legacy BODY alias through the independently extracted
        # registration/slot2 chain rather than accepting its old C-like name.
        catalogue=load(ROOT/'captures/revalidation-20261020/remaining-catalogue/static-v1/registrations.json')
        for symbol,method in {
            'SV_VA_GROUP_ADD_NOTE':'NoteGroup.addNote','SV_VA_GROUP_GET_NOTE':'NoteGroup.getNote',
            'SV_VA_GROUP_GET_NUM_NOTES':'NoteGroup.getNumNotes','SV_VA_GROUP_REMOVE_NOTE':'NoteGroup.removeNote',
            'SV_VA_PROJECT_NEW_UNDO_RECORD':'Project.newUndoRecord'}.items():
            check('registered BODY identity '+symbol,int(captured['address_roles'][symbol]['va'],16)==int(catalogue['methods'][method]['body'],16))
        maps={k:load(ROOT/'captures'/('thunk-'+k+'.json')) for k in ('tables','arities','returns')}
        check('generated table remains exact',render(maps['tables'],maps['arities'],maps['returns'])==(ROOT/'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf8'))
        for symbol,method in {
            'SV_THUNK_TBL_SV_GET_PROJECT':'SV.getProject','SV_THUNK_TBL_PROJECT_GET_TRACK':'Project.getTrack',
            'SV_THUNK_TBL_TRACK_GET_GROUP_REFERENCE':'Track.getGroupReference',
            'SV_THUNK_TBL_SV_GET_COMPUTED_PITCH':'SV.getComputedPitchForGroup',
            'SV_DIAG_FX_SETTER_CLOSURE_TABLE':'TrackMixer.setFxParams'}.items():
            check('closure alias is table, not entry '+symbol,int(captured['address_roles'][symbol]['va'],16)==int(maps['tables'][method],16))
        # The Text address is distinct from its16B prefix. Native constructor
        # and release owners are captured completely, not inferred from a name.
        a=int(captured['address_roles']['SV_VA_EMPTY_STRING_SINGLETON']['va'],16)-base
        check('empty JUCE String header/text',struct.unpack('<2Q',image[a-16:a])==(0,1) and image[a:a+1]==b'\0')
        # A second, independent raw COL decode checks the six-DWORD aggregate
        # against original primary locators for all11 reviewed concrete types.
        hierarchy=load(ROOT/'captures/revalidation-20261020/nested-bindings/types-v1/report.json')
        records={int(r['va'],16):bytes.fromhex(r['bytes_hex']) for r in hierarchy['ranges']}
        for name,row in hierarchy['types'].items():
            va=int(row['col'],16);data=records[va];col=struct.unpack('<6I',data)
            check('six DWORD locator '+name,len(data)==24 and col[0]==1 and col[2]==0 and col[5]+base==va and col[3]+base==int(row['target_type'],16))
        for name in ('SV_DIAG_PTR_FLOOR','SV_DIAG_PTR_CEILING'):
            check('pointer plausibility remains a policy '+name,name not in captured['address_roles'])
        for suffix in ('NUMBER','BOOL','INT64','DOUBLE','OBJECT','VOID','STRING','ARRAY'):
            name='SV_THUNK_TAG_'+suffix;va=int(re.match(r'0x[\da-fA-F]+',current[name])[0],16)
            check('opaque metadata not String identity '+name,image[va-base+0x0a]==0)
        wrong_index=load(ROOT/'captures/revalidation-20261018/navigation-v1/baseline-v1/report.json')
        mismatches=wrong_index['index_mismatches']
        check('retained actual wrong Track index interpretation',wrong_index['status']=='baseline_index_mismatch_confirmed' and len(mismatches)==11 and
              all(r['SDK']!=r['expected'] and r['official']==r['expected']+1 for r in mismatches))
        # Negative interpretations are retained explicitly; do not promote an
        # unchanged number into the disproved index/inventory interpretation.
        result['negative_interpretations']={
            'SV_TRACK_FIELD_INDEX':'Historical+10h is not a Track index; official provider+28h virtual+20h supplies it.',
            'SV_APP_FIELD_NUM_USED_VOICES':'Registry+B4 is product-record count, not installed/activated voice count.',
            'SV_VAR_TAG_METADATA_0A_OFFSET':'Opaque zero metadata for all8 observed tags; not String identity.',
            'SV_VA_JUCE_STRING_CTOR':'Narrow-byte constructor, not the verified owned UTF-8 producer.',
            'SV_VA_APPLICATION':'Historical name for ProductRegistry* slot, not voice inventory owner.'}
        # SDK types/layout are unchanged; only annotations are allowed here.
        build=load(ROOT/'captures/revalidation-20261020/remaining-catalogue/build-v1/report.json')
        for row in build['sources']:
            path=row['path']
            if path=='sdk/backend/live/sv_layout.h':continue
            if path.startswith(('sdk/','adapter/')):check('unchanged built consumer '+path,sha(ROOT/path)==row['sha256'])
        for row in build['outputs']:check('same built artifact '+row['path'],sha(ROOT/row['path'])==row['sha256'])
        result['status']='passed_remaining_private_declarations_static_applicability'
    except Exception as exc:result.update(status='failed',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'status':result['status'],'scope':len(result['scope'])}))


if __name__=='__main__':main()
