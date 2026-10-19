"""Publication-specific evidence checks used by the shared inventory replay owner."""
import re
import struct
import json
import hashlib
from pathlib import Path
from audit_c_abi_ida import without_comments


def verify_license_types(root, directory, out):
    """Check the parser's license_type field; never execute license methods."""
    raw=(root/'captures/synthv-unpacked-fixed.exe').read_bytes();checks=[];inputs=[]
    def check(label,value):checks.append(dict(label=label,passed=bool(value)))
    def load(path):
        inputs.append(dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        return json.loads(path.read_text(encoding='utf-8'))
    index=load(directory/'index.json')
    check('original input identity',hashlib.sha256(raw).hexdigest()==index['input_sha256'])
    bodies=[directory/(row['label']+'.json') for row in index['functions']]
    bodies += [root/'captures/revalidation-20261018/voice-registry-publish-v1/parse-static-v1/productsJsonParse.json']
    bodies += [root/'captures/revalidation-20261018/voice-inventory-live-v1/state-static-v2'/name
               for name in ('entryStatePredicate.json','voiceTrialStatus.json')]
    for path in bodies:
        body=load(path);a,b=int(body['va'],16),int(body['end_va'],16)
        check('whole original function '+body['label'],body['bytes_hex']==raw[a-0x140000000:b-0x140000000].hex())
    for item in load(directory/'literals.json'):
        site,va=int(item['site'],16),int(item['va'],16);encoded=bytes.fromhex(item['site_hex'])
        check('RIP relative literal '+item['value'],len(encoded)==7 and encoded[:2]==b'\x48\x8d' and
              site+7+struct.unpack('<i',encoded[3:])[0]==va and raw[site-0x140000000:site-0x140000000+7]==encoded)
        check('literal bytes '+item['value'],item['bytes_hex']==(item['value'].encode()+b'\0').hex()==raw[va-0x140000000:va-0x140000000+len(item['value'])+1].hex())
    def exact(address,hex_string,label):
        body=bytes.fromhex(hex_string);offset=address-0x140000000
        check(label,raw[offset:offset+len(body)]==body)
    # Independent machine encodings: not inherited pseudocode variable names.
    exact(0x140AF8120,'85c00f8529010000c7859000000001000000e93b010000','trial equality stores1 at RBP+90')
    exact(0x140AF8260,'33c985c0b8020000000f44c8898d90000000','permanent equality stores2 else0 at RBP+90')
    exact(0x140AF88BB,'488d5560','record copy receives source at RBP+60')
    check('license field displacement',0x90-0x60==0x30)
    check('shared String comparison target',0x140AF811B+5+struct.unpack('<i',raw[0xAF811C:0xAF8120])[0]==
          0x140AF825B+5+struct.unpack('<i',raw[0xAF825C:0xAF8260])[0])
    header=without_comments((root/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8'))
    check('retained private offset',re.search(r'^#define[ \t]+SV_PRODUCT_FIELD_STATE[ \t]+0x30[ \t]*$',header,re.M) is not None)
    relative='adapter/tests/probe_track_removal_native.c'
    original=root/'captures/revalidation-20261019/ref-offsets/helpers/src/probe_track_removal_native.c'
    check('diagnostic payload code unchanged',without_comments((root/relative).read_text(encoding='utf-8')).split()==without_comments(original.read_text(encoding='utf-8')).split())
    report=dict(status='passed_static_license_type_not_activation' if all(c['passed'] for c in checks) else 'failed',
                checks=checks,inputs=inputs,tool_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                conclusion='Product+30h is license_type: trial1, permanent2, other0; not a general activation or installed predicate.',
                limits=['No host methods, sessions, caches, refreshes or network calls. Real nonempty products/activation and installed inventory remain unverified.',
                        'AFD180 is an editor-product classification; missing0/present nontrial2 must not be exposed as generic activation validity.'])
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status=report['status'],failures=[c for c in checks if not c['passed']])))
    return int(report['status']=='failed')


def verify(root,batch,raw,native,request,check,sha,load):
    check('raw registry state explicitly requested',request.get('registryState') is True)
    state=native['before']['voiceInventory']['registryState']
    check('no speculative in-flight field',state.keys()=={'phase','phaseHex','timerGate','timerGateHex'})
    phase=bytes.fromhex(state['phaseHex']);gate=bytes.fromhex(state['timerGateHex'])
    check('signed raw phase decoded',len(phase)==4 and struct.unpack('<i',phase)[0]==state['phase'])
    check('canonical raw timer gate decoded',len(gate)==1 and gate[0] in (0,1) and type(state['timerGate']) is bool and state['timerGate']==bool(gate[0]))
    check('phase0 gate0 observation only',state['phase']==0 and state['timerGate'] is False)
    bodies={}
    for folder in ('publish-static-v1','parse-static-v1'):
        index=load(batch/folder/'index.json')
        check('static input '+folder,index['input_sha256']==sha(root/'captures/synthv-unpacked-fixed.exe'))
        for item in index['functions']:
            row=load(batch/folder/(item['label']+'.json'))
            start,end=int(row['va'],16),int(row['end_va'],16)
            check('whole publication function '+row['label'],bytes.fromhex(row['bytes_hex'])==raw[start-0x140000000:end-0x140000000])
            bodies[row['label']]=row
    check('seven distinct publication functions',len(bodies)==7 and len({row['va'] for row in bodies.values()})==7)
    def exact(va,body,label):
        check(label,raw[va-0x140000000:va-0x140000000+len(body)]==body)
    def call(site,target):
        body=raw[site-0x140000000:site-0x140000000+5]
        check('direct call '+hex(site),len(body)==5 and body[0]==0xE8 and site+5+struct.unpack('<i',body[1:])[0]==target)
    for site,target in ((0x140AEDBE2,0x140AF7070),(0x140AEDC0A,0x140732E80),(0x140AEDC75,0x1407269F0),
                        (0x140732EF4,0x1407176B0),(0x140732F09,0x140A16150),(0x140AE1278,0x140AF4F30)):
        call(site,target)
    exact(0x140736AC0,bytes.fromhex('488b01ff6010'),'listener tail-dispatch vtable+10')
    exact(0x140AEDBFF,bytes.fromhex('488d8ea8000000'),'destination is registry products+A8')
    exact(0x140AE15A8,bytes.fromhex('8b416085c0'),'raw registry phase read and zero test')
    body=raw[0xAE15AD:0xAE15AD+6]
    check('phase0 skips phase request branches',body[:2]==bytes.fromhex('0f84') and 0x140AE15AD+6+struct.unpack('<i',body[2:])[0]==0x140AE1AB9)
    literals=load(batch/'contracts-static-v1/literals.json')
    check('five independently located response keys',len(literals['rows'])==5)
    for row in literals['rows']:
        site,va=int(row['site'],16),int(row['va'],16)
        body=bytes.fromhex(row['site_hex']);literal=bytes.fromhex(row['hex'])
        check('RIP relative literal '+row['value'],body[:3]==bytes.fromhex('488d05') and site+7+struct.unpack('<i',body[3:])[0]==va and raw[site-0x140000000:site-0x140000000+7]==body)
        check('literal bytes '+row['value'],literal==row['value'].encode()+b'\0' and raw[va-0x140000000:va-0x140000000+len(literal)]==literal)
    expected={'SV_APP_FIELD_REGISTRY_PHASE':'0x60','SV_APP_FIELD_TIMER_GATE':'0x90'}
    before=without_comments((batch/'before-v1/sdk/backend/live/sv_layout.h').read_text(encoding='utf-8'))
    current=without_comments((root/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8'))
    for key,value in expected.items():
        check('exact new field '+key,re.search(r'^#define[ \t]+'+key+r'[ \t]+'+value+r'[ \t]*$',current,re.M) is not None)
        current=re.sub(r'^#define[ \t]+'+key+r'[^\r\n]*','',current,flags=re.M)
    check('remaining layout tokens unchanged',re.findall(r'\S',before)==re.findall(r'\S',current))
    test=load(batch/'synthetic-test-v2/report.json')
    check('isolated serializer test actually ran',test['status']=='passed' and len(test['commands'])==2 and all(row['exit']==0 for row in test['commands']) and 'synthetic cases passed' in test['commands'][1]['stdout'])
    for row in test['sources']:
        check('frozen actual isolated source '+row['path'],sha(row['snapshot'])==row['sha256'])
        archived=without_comments(Path(row['snapshot']).read_text(encoding='utf-8'))
        current_source=without_comments((root/row['path']).read_text(encoding='utf-8'))
        check('isolated source tokens still current '+row['path'],re.findall(r'\S',archived)==re.findall(r'\S',current_source))
    check('isolated assertions enabled','-DNDEBUG' not in test['commands'][0]['argv'])
    check('isolated executable identity',sha(Path(test['commands'][1]['argv'][0]))==test['exe_sha256'])
    return state


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description='Replay bounded static product license-type evidence; no host calls.')
    parser.add_argument('--license-types',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();root=Path(__file__).resolve().parents[1];out=args.out.resolve()
    if out.exists() or not out.is_relative_to(root/'captures') or not args.license_types.resolve().is_relative_to(root/'captures'):
        parser.error('Use retained captures evidence and a NEW captures output')
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    raise SystemExit(verify_license_types(root,args.license_types.resolve(),out))
