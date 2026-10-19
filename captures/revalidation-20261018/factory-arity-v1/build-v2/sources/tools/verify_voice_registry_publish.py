"""Publication-specific evidence checks used by the shared inventory replay owner."""
import re
import struct
from pathlib import Path
from audit_c_abi_ida import without_comments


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
