"""Replay bounded registry-source evidence; never calls the host or reads its session cache."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/voice-registry-source-v1'
ADDED = {'SV_VA_VOICE_DB_REFRESH_NOTIFY': '0x140718420ULL',
         'SV_VA_PRODUCT_SESSION_RESTORE': '0x140AF55F0ULL',
         'SV_VA_PRODUCT_SESSION_DATE': '0x140AF2640ULL',
         'SV_VA_PRODUCT_REGISTRY_TIMER': '0x140AE6C80ULL'}


def verify_catalogue_publication(out,live,request_mode=False):
    """Replay actual presence bytes/GUI completion; never inspect credentials."""
    assert not out.exists() and out.is_relative_to(ROOT/'captures')
    out.mkdir(parents=True);checks=[];inputs=[]
    def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    def load(path):
        path=Path(path);inputs.append(dict(path=str(path),sha256=sha(path)))
        return json.loads(path.read_bytes().rstrip(b'\0'))
    def check(label,value):checks.append(dict(label=label,passed=bool(value)))
    raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    static=ROOT/'captures/revalidation-20261019/inventory-source/catalogue-publication-static'
    index=load(static/'index.json')
    check('authoritative static input',hashlib.sha256(raw).hexdigest()==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
    for item in index['functions']:
        row=load(static/(item['label']+'.json'));start,end=int(row['va'],16),int(row['end_va'],16)
        check('complete body '+row['label'],bytes.fromhex(row['bytes_hex'])==raw[start-0x140000000:end-0x140000000])
    check('eight separate functions',{int(r['va'],16) for r in index['functions']}==
          {0x140AECA40,0x1407318B0,0x140731C80,0x140AF6900,0x1407317E0,0x140AF3FA0,0x1407310F0,0x140735FD0})
    if request_mode:
        callbacks=static.with_name('catalogue-callback-static');callback_index=load(callbacks/'index.json')
        check('callback original identity',callback_index['input_sha256']==index['input_sha256'])
        for item in callback_index['functions']:
            row=load(callbacks/(item['label']+'.json'));a,z=int(row['va'],16)-0x140000000,int(row['end_va'],16)-0x140000000
            check('complete callback body '+row['label'],bytes.fromhex(row['bytes_hex'])==raw[a:z])
        for row in callback_index['tables']:
            a=int(row['va'],16)-0x140000000;body=bytes.fromhex(row['bytes_hex'])
            check('callback table prefix '+row['va'],raw[a:a+len(body)]==body)
        check('native no-op invoke is retn0',raw[0xAE0B40:0xAE0B43]==bytes.fromhex('c20000'))
        pe=struct.unpack_from('<I',raw,0x3C)[0];rva,size=struct.unpack_from('<II',raw,pe+24+112+3*8)
        check('missing run body recovered from pdata',(0x72F680,0x72FF9D) in [struct.unpack_from('<III',raw,p)[:2] for p in range(rva,rva+size,12)])
    def exact(va,body,label):check(label,raw[va-0x140000000:va-0x140000000+len(body)]==body)
    def call(va,target):
        body=raw[va-0x140000000:va-0x140000000+5]
        check('call '+hex(va),body[0]==0xE8 and va+5+struct.unpack('<i',body[1:])[0]==target)
    exact(0x140AF3FEC,bytes.fromhex('488d5330'),'credential String at registry+30')
    exact(0x1407317F1,bytes.fromhex('4881c1b8000000'),'catalogue destination+B8')
    exact(0x140731830,bytes.fromhex('4881c1c8000000'),'listener list+C8')
    exact(0x140731800,bytes.fromhex('488b4f68'),'mandatory completion target+68')
    exact(0x140731813,bytes.fromhex('ff5010'),'completion invokes virtual slot2')
    for va,target in [(0x140731C29,0x140AF3FA0),(0x140731C3E,0x14072F180),
                      (0x140731FFC,0x140AF6900),(0x1407317FB,0x140732E80),(0x14073183C,0x1407269F0)]:call(va,target)
    for site,literal in [(0x140AF3FDB,'Bearer '),(0x140AF403E,'Authorization'),
                         (0x140731A42,'page'),(0x140731AB2,'100'),(0x140731AC4,'page_size')]:
        offset=site-0x140000000;body=raw[offset:offset+7];target=offset+7+struct.unpack('<i',body[3:])[0]
        check('RIP literal '+literal,body[:3]==bytes.fromhex('488d15') and raw[target:target+len(literal)+1]==literal.encode()+b'\0')
    run=load(live/'report.json');owner=load(run['ownership']['path'])
    check('owned identity',run['identity']==owner['after'] and run['pid']==owner['new_pid'])
    check('unmutated files',sha(run['fixture']['path'])==sha(owner['fixture']['source'])==owner['fixture']['sha256'])
    check('completed observation',run['status']=='passed' and run['restored'] is True and run['pending_remote_completion'] is False)
    check('one native action and no cold session',len(run['steps'])==1 and 'cold_session_finish' not in run)
    helper=load(run['helper_build']['path'])
    check('strict helper build',helper['status']=='passed' and all(r['exit']==0 for r in helper['commands']))
    if request_mode:check('catalogue build feature','catalogue' in helper['features'] and '-DSV_PROBE_CATALOGUE' in helper['commands'][0]['argv'])
    for row in helper['sources']+helper['outputs']:check('frozen helper '+row['path'],sha(row.get('snapshot',row['path']))==row['sha256'])
    for row in helper['sources']:
        current=ROOT/row['path'];frozen=Path(row['snapshot'])
        check('current compiled helper consumer '+row['path'],without_comments(current.read_text(encoding='utf-8')).split()==without_comments(frozen.read_text(encoding='utf-8')).split())
    test_path=Path(run['helper_build']['path']).with_name('completion-test.json' if request_mode else 'synthetic-test.json')
    if request_mode and not test_path.exists():
        test_path=ROOT/'captures/revalidation-20261019/inventory-source/catalogue-helpers/completion-test.json'
    test=load(test_path)
    check('actual-helper completion lifetime regression' if request_mode else 'actual-helper privacy/refusal regression',test['status']=='passed' and len(test['commands'])==2 and all(c['exit']==0 for c in test['commands']))
    for row in test['sources']:check('privacy test source',sha(row['path'])==row['sha256'])
    check('tested executable',sha(test['commands'][-1]['argv'][0])==test['output_sha256'])
    if request_mode:
        check('unchanged tested callable owner',sha(test_path.parent/'src/probe_catalogue.h')==sha(ROOT/'adapter/tests/probe_catalogue.h'))
        check('tested private layout contract',without_comments((test_path.parent/'src/sv_layout.h').read_text(encoding='utf-8')).split()==without_comments((ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')).split())
    step=run['steps'][0];request=load(step['request']);native=load(step['output'])
    check('native provenance',sha(step['request'])==step['request_sha256'] and sha(step['output'])==step['output_sha256'])
    check('scoped action, no broad inventory scan',request['action']==('catalogue-fetch' if request_mode else 'read') and request['registrySessionPresenceOnly'] is True)
    check('loaded consumer contracts present',{'registryRequestHeaders','cataloguePageRequest','cataloguePublish','catalogueRequest'}<=set(r['label'] for r in request['ranges']))
    check('completed/unloaded driver',step['driver_exit']==0 and 'run terminal 0\nunload thread ' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
    check('GUI snapshots',native['pid']==run['pid'] and native['guiBefore']==native['guiAfter']!=native['worker'] and native['snapshotValid'])
    check('success status',native['status']==native['setupStatus']==native['cleanupStatus']==0)
    check('snapshots unchanged/inactive',native['before']==native['after'] and native['before']['sessionActive'] is False)
    check('loaded full functions/literals',len(native['loadedByteChecks'])==len(request['ranges']) and all(row['match'] and row['actualHex']==r['hex'] for row,r in zip(native['loadedByteChecks'],request['ranges'])))
    for r in request['ranges']:
        start=r['address']-0x140000000;data=bytes.fromhex(r['hex']);check('original range '+r['label'],raw[start:start+len(data)]==data)
    presence=native['before']['voiceInventory'];state=presence['registryState']
    check('only boolean/raw phase/gate payload',set(presence)=={'hasSessionCredential','registryState'} and type(presence['hasSessionCredential']) is bool)
    check('phase/gate decoding',set(state)=={'phase','phaseHex','timerGate','timerGateHex'} and struct.unpack('<i',bytes.fromhex(state['phaseHex']))[0]==state['phase'] and bytes.fromhex(state['timerGateHex'])==bytes([state['timerGate']]))
    completion=None;rejection=None
    if request_mode:
        completion=native['catalogueFetch']
        check('completion on original GUI',completion['gui']==completion['callbackThread']==native['guiBefore'])
        check('owned callback complete/consumed/barrier',all(completion[k] is True for k in ('started','sourceConsumed','barrier')) and completion['fault']==completion['remaining']==0 and completion['invokes']==1)
        check('inline owner balance',completion['copies']>0 and completion['moves']>0 and completion['destroys']==1+completion['copies']+completion['moves'])
        check('published count represented',type(completion['records']) is int and completion['records']>=0)
        failed=load(ROOT/'captures/revalidation-20261019/inventory-source/catalogue-live/report.json');failure=failed['steps'][0]
        old_build=load(failed['helper_build']['path'])
        check('prior rejected build identity',sha(failed['helper_build']['path'])==failed['helper_build']['sha256'])
        for row in old_build['sources']+old_build['outputs']:check('prior rejected build '+row['path'],sha(row.get('snapshot',row['path']))==row['sha256'])
        check('prior attempt terminal rejection/unload',failure['driver_exit']==9 and 'run terminal 20\nunload thread ' in failure['driver_stdout'] and failure['driver_stdout'].endswith('unload terminal 1\n'))
        prior=ROOT/'captures/revalidation-20261019/inventory-source/catalogue-helpers/src/probe_track_removal_native.c'
        code=without_comments(prior.read_text(encoding='utf-8'));start=code.index('DWORD WINAPI sv_probe_run(')
        check('prior action rejected before snapshot/load API','"catalogue-fetch"' not in code[start:code.index('yyjson_mut_doc* d=',start)])
        rejection=dict(status='closed_action_rejection_before_host_call',original_report_pending_flag=failed['pending_remote_completion'],remote_pending=False,
                       evidence='run terminal20, unload1, exact host alive, frozen entry rejects catalogue-fetch before load_api/snapshot')
    report=dict(status='passed_catalogue_publication_and_presence_inventory_unresolved' if all(c['passed'] for c in checks) else 'failed',checks=checks,inputs=inputs,presence=presence,tool_sha256=sha(__file__),
                limits=['Presence is not account/license validity. No HTTP request was made; anonymous server acceptance and the historical empty-registry cause are unproven.',
                        'No credential content/address, cache reads, native catalogue/refresh/init calls, filesystem scan or model mutation. Installed/activated inventory and real F0 remain open.'])
    if request_mode:
        report.update(completion=completion,prior_rejection=rejection,
                      limits=['One normal native catalogue request completed; callback lifetime/GUI barrier and unchanged basic project/session snapshot, not HTTP success or all cancellation/shutdown cases.',
                              'Zero published records is not zero installed/activated or proof of anonymous rejection. No authentication/cache operation, credential content/address or model setter. Real inventory/F0 remain open.'])
        if all(c['passed'] for c in checks):report['status']='passed_normal_catalogue_request_completed_inventory_unresolved'
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status=report['status'],failures=[c for c in checks if not c['passed']])))
    return int(report['status']=='failed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--sources', type=Path)
    parser.add_argument('--catalogue-publication',action='store_true')
    parser.add_argument('--catalogue-request',action='store_true',help='Replay the normal request completion and scoped callback owner')
    parser.add_argument('--live',type=Path,help='Retained presence-only observation; no new host calls')
    args = parser.parse_args()
    out = args.out.resolve()
    if args.catalogue_publication or args.catalogue_request:
        if not args.live:parser.error('Catalogue replay requires --live')
        return verify_catalogue_publication(out,args.live.resolve(),args.catalogue_request)
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'complete_inventory_verified': False,
              'limits': ['Static instructions and provenance, no new live ABI or element coverage.',
                         'Cause of empty host registry remains unproven; no session/cache/native methods invoked.']}
    def sha(path):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    def load(path):
        return json.loads(Path(path).read_bytes())
    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        assert value, label
    try:
        raw = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative input', hashlib.sha256(raw).hexdigest() == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        bodies = {}
        for folder in ('source-static-v1', 'callbacks-static-v1', 'state-static-v1'):
            index = load(BATCH / folder / 'index.json')
            check('input identity ' + folder, index['input_sha256'] == hashlib.sha256(raw).hexdigest())
            for item in index['functions']:
                row = load(BATCH / folder / (item['label'] + '.json'))
                start, end = int(row['va'], 16), int(row['end_va'], 16)
                check('whole function ' + row['label'], row['bytes_hex'] == raw[start-0x140000000:end-0x140000000].hex())
                bodies[row['label']] = row
            for table in index['tables']:
                va = int(table['va'], 16); body = bytes.fromhex(table['bytes_hex'])
                check('raw table window ' + folder + '/' + table['va'], body == raw[va-0x140000000:va-0x140000000+len(body)])
        check('ten distinct static functions', len(bodies) == 10 and len({row['va'] for row in bodies.values()}) == 10)
        def bytes_at(va, expected, label):
            check(label, raw[va-0x140000000:va-0x140000000+len(expected)] == expected)
        def branch(va, opcode, target, label):
            body = raw[va-0x140000000:va-0x140000000+5]
            check(label, len(body) == 5 and body[0] == opcode and va+5+struct.unpack('<i', body[1:])[0] == target)
        bytes_at(0x140718420, bytes.fromhex('4883c1f8'), 'secondary this subtract8')
        branch(0x140718424, 0xE9, 0x140AA6FE0, 'notification tail-jump refresh')
        for site, value in ((0x14158F170,0x140718420),(0x141592E88,0x140AE6C80)):
            bytes_at(site, struct.pack('<Q', value), 'callback table pointer ' + hex(site))
        bytes_at(0x140AFCB74, bytes.fromhex('4d8d86a8000000498d5630498d4e68'), 'ctor supplies product output A8 and session outputs30/68')
        branch(0x140AFCB83,0xE8,0x140AF55F0,'ctor restores optional product records')
        bytes_at(0x140AE6CDF,bytes.fromhex('488d5730488d4f684533c0'),'timer session restore has NULL product output')
        for site,target in ((0x140AE6CEA,0x140AF55F0),(0x140AE6CF8,0x140AF2640),
                            (0x140AE6D27,0x140AE5E00),(0x140AE6D79,0x140AE1570),
                            (0x140AF5637,0x140A8CCD0),(0x140AF5C95,0x140AF5E80),(0x140AF5CC7,0x140717550)):
            branch(site,0xE8,target,'direct call ' + hex(site))
        bytes_at(0x140AF2653,bytes.fromhex('488b4130803800'),'session String empty gate')
        bytes_at(0x140AF2675,bytes.fromhex('488b5940'),'session timestamp field40')
        bytes_at(0x140AF267E,bytes.fromhex('4881c3a015ffff'),'session threshold minus60000')
        bytes_at(0x140AF26A3,bytes.fromhex('0f9fc0'),'session predicate signed greater')
        for name in ('productSessionRefreshRequest', 'productRegistryStateStep'):
            check('partial analysis explicitly labeled ' + name, name in bodies)
        before = BATCH / 'before-v1'
        for item in load(before / 'manifest.json'):
            check('preserved baseline ' + item['path'], sha(before/item['path']) == item['sha256'])
            relative = Path(item['path'])
            if relative.suffix in ('.dll','.a'):
                check('product build unchanged ' + item['path'], sha(ROOT/relative) == item['sha256'])
            elif relative.parts[0] in ('sdk','adapter') and 'tests' not in relative.parts and relative.suffix in ('.c','.cpp','.h','.bat','.def'):
                current, old = without_comments((ROOT/relative).read_text(encoding='utf-8')), without_comments((before/relative).read_text(encoding='utf-8'))
                if relative.name == 'sv_layout.h':
                    def macros(text):
                        return dict(re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)', text, re.M))
                    prior, latest = macros(old), macros(current)
                    check('367 prior macro values preserved',len(prior) == 367 and all(latest.get(k) == v for k,v in prior.items()))
                    check('four scoped additions',len(latest) == 371 and {k: v.strip() for k,v in latest.items() if k not in prior} == ADDED)
                    for key in ADDED:
                        current = re.sub(r'^#define[ \t]+'+key+r'[^\r\n]*', '', current, flags=re.M)
                check('product tokens unchanged ' + item['path'],re.findall(r'\S', current) == re.findall(r'\S', old))
        for folder in (ROOT/'sdk/backend/live',ROOT/'adapter/src'):
            for path in folder.iterdir():
                if path.name == 'sv_layout.h' or path.suffix not in ('.c','.cpp','.h'):continue
                code = without_comments(path.read_text(encoding='utf-8'))
                check('new addresses unused in product ' + path.name,not any(re.search(r'\b'+key+r'\b',code) for key in ADDED))
        cp = load(BATCH/'ida-checkpoint-v1.json')
        check('saved IDA10 readback',cp['status'] == 'saved_and_readback_passed' and cp['readback_count'] == 10 and sha(cp['idb_path']) == cp['idb_sha256'] and sha(cp['notes_path']) == cp['notes_sha256'])
        notes = load(cp['notes_path'])['rows']
        for row in notes:
            check('annotation evidence ' + row['va'],sha(row['evidence']) == row['evidence_sha256'] and row['before'] in row['after'] and 'STATIC' in row['after'])
        if args.sources:
            for item in load(args.sources/'manifest.json'):
                check('final source ' + item['path'],sha(args.sources/item['path']) == sha(ROOT/item['path']) == item['sha256'])
        report.update(status='passed_static_inventory_unresolved',functions=10,layout_macros=371)
    except Exception as exc:
        report.update(status='failed',failure=repr(exc))
        raise
    finally:
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'status':report['status'],'checks':len(report['checks'])}))


if __name__ == '__main__':
    raise SystemExit(main())
