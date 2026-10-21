"""Independently replay current native containers and their filesystem counterexample.

No host calls. Empty manager plus physical files is explicitly unresolved
inventory, never proof of no installed/activated voices.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
from audit_c_abi_ida import without_comments

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/voice-inventory-live-v1'



def verify_registry_headers(live, out, checkpoint=None):
    """Replay only the two registry Array headers; never interpret their records."""
    import copy
    from verify_owner_publication import filetime
    from verify_retake import verify_diagnostic_layout

    batch = ROOT / 'captures/revalidation-20261020/registry-headers'
    if not live.is_relative_to(batch) or not out.is_relative_to(batch) or out.exists():
        raise ValueError('Use NEW registry-headers batch output')
    out.mkdir(parents=True)
    for name in ('verify_voice_inventory.py', 'verify_owner_publication.py', 'verify_retake.py', 'audit_c_abi_ida.py'):
        (out / name).write_bytes((ROOT / 'tools' / name).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'inputs': {}, 'counts': {},
              'complete_inventory_verified': False,
              'limits': ['Two point-in-time raw input headers only; nonzero does not identify Voice Database records or ready local versions.',
                         'No manager, records, credential, state, folder, account, refresh or synthesis observation.',
                         'Non-extended captures contain no native history. This run verifies captured model fields, TimeAxis markers, current, session and RPC commit counter; prior native history coverage remains only in the closed reference.',
                         'Main Group UUID identity is reused from the closed reference; saved extra Group UUIDs and all captured Note fields are independently derived from the fixture.']}
    def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    def read(path):
        path = Path(path)
        report['inputs'][str(path.resolve())] = sha(path)
        return json.loads(path.read_bytes().rstrip(b'\0'))
    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        if not value: raise AssertionError(label)
    def retained(row):
        check('retained input ' + row['path'], sha(row['path']) == row['sha256'])
        return read(row['path'])
    try:
        r = read(live / 'report.json')
        check('completed restored read-only runner', r['status'] == 'passed' and r['restored'] is True
              and r['pending_remote_completion'] is False and not r.get('cleanup_failure')
              and 'cold_session_finish' not in r and 'filesystem' not in r)
        check('actual executed runner source', sha(live / 'tool.py') == sha(ROOT / 'tools/probe_voice_inventory.py'))
        reference_path = ROOT / 'captures/revalidation-20261020/clear-callback/live-v1/report.json'
        check('exact completed reference report', Path(r['reference_report']['path']).resolve() == reference_path.resolve())
        reference = retained(r['reference_report'])
        check('reference restored and not pending', reference['status'] == 'passed_clear_callbacks'
              and reference['restored'] is True and reference['pending_remote_completion'] is False)
        owner = retained(r['ownership'])
        check('exact detached host and FILETIME continuity', owner['status'] == 'deployed_and_open_readback_passed'
              and owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP'
              and r['pid'] == owner['new_pid'] == reference['pid'] and r['identity'] == owner['after'] == reference['identity']
              and r['creation_filetime'] == reference['creation_filetime']
              and filetime(r['identity']['started']) // 10 == r['creation_filetime'] // 10)
        check('ownership input independently retained by closed reference', any(
            Path(x['path']).resolve() == Path(r['ownership']['path']).resolve() and x['sha256'] == r['ownership']['sha256']
            for x in reference['inputs']))
        fixture = retained(r['fixture'])
        check('source and copied sample unchanged', Path(r['fixture']['path']).resolve() == Path(owner['fixture']['copy']).resolve()
              and sha(owner['fixture']['source']) == sha(owner['fixture']['copy']) == owner['fixture']['sha256'] == r['fixture']['sha256'])
        build_path = ROOT / 'captures/revalidation-20261020/installed-database-descriptor/build-v1/report.json'
        build = read(build_path)
        check('closed reference exact frozen product input', any(Path(x['path']).resolve() == build_path.resolve()
              and x['sha256'] == sha(build_path) for x in reference['inputs']))
        check('successful original product build', build['status'] == 'passed_sdk_and_adapter_builds_sources_frozen'
              and len(build['commands']) == 2 and all(x['exit'] == 0 and sha(x['log']) == x['log_sha256'] for x in build['commands']))
        for category in ('before', 'sources', 'outputs'):
            for x in build[category]:
                check('frozen build ' + category + '/' + x['path'], sha(build_path.parent / category / x['path']) == x['sha256'])
        check('exact four unchanged product artifacts', {x['path'] for x in build['outputs']} == {
            'adapter/dwmapi.dll', 'sdk/lib/libsv_live.a', 'sdk/lib/libsv_mock.a', 'sdk/lib/sv_mock.dll'}
              and all(sha(ROOT / x['path']) == x['sha256'] for x in build['outputs']))
        for path in (ROOT / 'adapter/dwmapi.dll', Path(r['identity']['path']).with_name('dwmapi.dll')):
            check('deployed DLL matches frozen product ' + str(path), sha(path) == owner['installed_after_sha256'])
        helper = retained(r['helper_build'])
        check('successful timeaxis helper', helper['status'] == 'passed' and helper['features'] == ['timeaxis']
              and len(helper['commands']) == 2 and all(x['exit'] == 0 and not x['stderr']
                  and '-Werror' in x['argv'] for x in helper['commands']))
        for x in helper['sources'] + helper['outputs']:
            check('frozen executed helper ' + x['path'], sha(x.get('snapshot', x['path'])) == x['sha256'])
        for x in helper['sources']:
            check('helper source equals current ' + x['path'], sha(ROOT / x['path']) == x['sha256'])
        # Reuse the closed complete product-header projection, but associate its
        # identical bytes with this helper's own frozen header snapshot.
        proof = copy.deepcopy(reference['diagnostic_layout'])
        header = [x for x in helper['sources'] if x['path'] == 'sdk/backend/live/sv_layout.h']
        check('one identical diagnostic layout source', len(header) == 1 and header[0]['sha256'] == proof['current_sha256'])
        proof['current_path'] = header[0].get('snapshot', header[0]['path'])
        verify_diagnostic_layout(proof, build, helper, reference, check)
        for x in build['sources']:
            path = x['path']
            if path.startswith(('sdk/', 'adapter/')) and not path.startswith(('sdk/tests/', 'adapter/tests/')) and path != 'sdk/backend/live/sv_layout.h':
                check('unchanged compiled product source ' + path, sha(ROOT / path) == x['sha256'])
        layout = without_comments((ROOT / 'sdk/backend/live/sv_layout.h').read_text('utf-8'))
        for name, want in {'SV_VA_APPLICATION': 0x14191CD28, 'SV_TAG_PRODUCT_REGISTRY': 0x141592E80,
                           'SV_APP_FIELD_PRODUCTS': 0xA8, 'SV_APP_FIELD_CATALOGUE': 0xB8}.items():
            match = re.search(r'^#define[ \t]+' + name + r'[ \t]+(0x[0-9A-Fa-f]+|[0-9]+)', layout, re.M)
            check('exact compiled raw-header constant ' + name, match is not None and int(match[1], 0) == want)
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        digest = hashlib.sha256(image).hexdigest()
        check('authoritative original PE', digest == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        cp_path = batch / 'static-v1/checkpoint.json'
        check('exact retained registry-header checkpoint', Path(r['static_checkpoint']['path']).resolve() == cp_path.resolve()
              and (checkpoint is None or checkpoint.resolve() == cp_path.resolve())
              and sha(cp_path) == '4beb8905e4c57fe3413ab6b5d271c2a2eb38b819a86a40b7538e69f3b5fe5970')
        cp = retained(r['static_checkpoint'])
        check('bounded static reuse checkpoint', cp['status'] == 'passed_registry_header_static_reuse_checkpoint'
              and cp['input_sha256'] == digest and cp['idb_modified'] is False and cp['extracted_files_modified'] is False)
        paths = {'captures/revalidation-20261018/voice-inventory-v1/records-static-v1/' + name + '.json'
                 for name in ('mergedVoiceRecords', 'applicationAccessor')}
        paths.add('captures/revalidation-20261018/voice-registry-publish-v1/publish-static-v1/productsArraySwap.json')
        check('exact three complete function sources', len(r['static_evidence']) == len(cp['functions']) == 3
              and {Path(x['path']).resolve() for x in r['static_evidence']} == {ROOT / x for x in paths}
              and {x['path'] for x in cp['functions']} == paths)
        ranges = []
        for x in r['static_evidence']:
            body = retained(x); start, end = int(body['va'], 16), int(body['end_va'], 16)
            data = bytes.fromhex(body['bytes_hex'])
            cp_row = next(y for y in cp['functions'] if (ROOT / y['path']).resolve() == Path(x['path']).resolve())
            check('complete original header-related function ' + body['label'], len(data) == end - start
                  and data == image[start - 0x140000000:end - 0x140000000]
                  and sha(x['path']) == cp_row['file_sha256'] and hashlib.sha256(data).hexdigest() == cp_row['whole_bytes_sha256']
                  and cp_row['original_PE_bytes_equal'] is True and cp_row['current_IDA_bytes_equal'] is True
                  and cp_row['current_IDA_single_chunk'] == [body['va'], body['end_va']])
            ranges.append({'label': body['label'], 'address': start, 'hex': data.hex()})
        table = cp['registry_table_evidence']; source = read(ROOT / table['path'])
        check('retained registry tag source', sha(ROOT / table['path']) == table['file_sha256'])
        rows = [x for x in source['tables'] if x['va'] == table['source_table_va']]
        check('one original registry tag record', len(rows) == 1)
        raw = bytes.fromhex(rows[0]['bytes_hex']); address = int(table['source_table_va'], 16)
        check('original tag record bytes and bounded prefix', len(raw) == table['source_record_size']
              and hashlib.sha256(raw).hexdigest() == table['source_record_bytes_sha256']
              and raw == image[address - 0x140000000:address - 0x140000000 + len(raw)]
              and hashlib.sha256(raw[:16]).hexdigest() == table['verified_prefix_sha256']
              and list(struct.unpack('<QQ', raw[:16])) == [int(x, 16) for x in table['prefix_slots']])
        frames = r['calls']
        check('only three read-only RPCs', len(frames) == 3 and [x['request']['method'] for x in frames]
              == ['sv_get_project_info', 'session.status', 'session.status'])
        replies = []
        for i, x in enumerate(frames, 1):
            q, v = x['request'], json.loads(x['response'])
            check('raw read-only RPC ' + str(i), x['http_status'] == 200 and q['jsonrpc'] == v['jsonrpc'] == '2.0'
                  and q['id'] == v['id'] == i and q['params'] == {} and 'result' in v and 'error' not in v)
            replies.append(v['result'])
        check('project information matches saved fixture', Path(replies[0]['fileName']).resolve() == Path(owner['fixture']['copy']).resolve()
              and replies[0]['trackCount'] == len(fixture['tracks']))
        check('session and commit counter unchanged', replies[1] == replies[2] and replies[1]['active'] is False
              and r['initial_session_active'] is False)
        check('one native read and no extra native operations', len(r['steps']) == 1)
        step = r['steps'][0];q = retained({'path': step['request'], 'sha256': step['request_sha256']})
        native = retained({'path': step['output'], 'sha256': step['output_sha256']})
        want = {'action': 'read', 'argument': 'project', 'index': 0, 'explicit': False, 'extended': False,
                'voiceState': False, 'sdkVoice': False, 'inventory': True, 'registryHeadersOnly': True,
                'expectedPath': owner['fixture']['copy'], 'output': step['output'], 'ranges': ranges}
        check('exact header-only request with no other readers or operations', q == want
              and all(type(q[k]) is bool for k in ('explicit', 'extended', 'voiceState', 'sdkVoice', 'inventory', 'registryHeadersOnly')))
        check('actual GUI read completed and driver unloaded', step['driver_exit'] == 0
              and 'run terminal 0\nunload thread ' in step['driver_stdout']
              and step['driver_stdout'].endswith('unload terminal 1\n') and not step.get('driver_stderr')
              and native['pid'] == r['pid'] and native['worker'] != native['guiBefore'] == native['guiAfter']
              and native['status'] == native['setupStatus'] == native['cleanupStatus'] == 0 and native['snapshotValid'] is True)
        check('three actual whole-function loaded gates', len(native['loadedByteChecks']) == 3)
        for x, y in zip(native['loadedByteChecks'], ranges):
            check('loaded function ' + y['label'], x['match'] is True and x['actualHex'] == y['hex'] and x['label'] == y['label'])
        before, after = [copy.deepcopy(native[k]) for k in ('before', 'after')]
        ref_step = reference['steps'][-1]
        check('closed final native evidence retained', sha(ref_step['output']) == ref_step['output_sha256'])
        ref_native = read(ref_step['output'])['after']
        counts = {}
        for phase, model in (('before', before), ('after', after)):
            inventory = model.pop('voiceInventory')
            check(phase + ' strict raw-header payload', set(inventory) == {'registryHeadersOnly', 'registry', 'registryVtable',
                  'registryReadback', 'registryVtableReadback', 'productsHeader', 'catalogueHeader', 'stable'}
                  and inventory['registryHeadersOnly'] is True and inventory['stable'] is True
                  and type(inventory['registry']) is int and inventory['registry'] > 0
                  and inventory['registry'] == inventory['registryReadback']
                  and inventory['registryVtable'] == inventory['registryVtableReadback'] == 0x141592E80)
            counts[phase] = {}
            for key in ('productsHeader', 'catalogueHeader'):
                row = inventory[key]
                check(phase + key + ' strict independently decoded Array', set(row) == {'rawHex', 'readbackHex', 'data', 'capacity', 'count'}
                      and all(type(row[k]) is int for k in ('data', 'capacity', 'count')))
                raw = bytes.fromhex(row['rawHex'])
                check(phase + key + ' stable complete raw sixteen bytes', len(raw) == 16 and row['rawHex'] == row['readbackHex']
                      and struct.unpack('<Qii', raw) == (row['data'], row['capacity'], row['count'])
                      and 0 <= row['count'] <= row['capacity'] and (row['data'] > 0 or row['capacity'] == row['count'] == 0))
                counts[phase][key] = row['count']
            check(phase + ' closed TimeAxis markers and current retained', all(model[k] == ref_native[k] for k in ('path', 'timeaxis', 'current'))
                  and model['sessionActive'] is False)
            # The non-extended snapshot still reads every original Ref/Note.
            expected = []
            library = {g['uuid']: g for g in fixture['library']}
            for ti, saved in enumerate(fixture['tracks']):
                refs = []
                for ri, ref in enumerate([saved['mainRef']] + saved['groups']):
                    group = saved['mainGroup'] if ri == 0 else library[ref['groupID']]
                    notes = [{'pitch': n['pitch'], 'onset': n['onset'], 'duration': n['duration'], 'lyrics': n.get('lyrics', ''),
                              'phonemes': n.get('phonemes', ''), 'detune': n.get('detune', 0),
                              'language': n.get('attributes', {}).get('languageOverride', '')} for n in group['notes']]
                    refs.append({'uuid': ref_native['tracks'][ti]['refs'][0]['uuid'] if ri == 0 else group['uuid'],
                                 'name': group.get('name', ''), 'offset': ref.get('blickOffset', 0),
                                 'pitchOffset': ref.get('pitchOffset', 0), 'notes': notes})
                expected.append({'index': ti, 'name': saved.get('name', ''), 'refs': refs})
            check(phase + ' captured tracks Refs Notes match file with closed-reference main UUID identity', model['tracks'] == expected)
        check('all captured model marker current and session fields unchanged', before == after)
        check('postflight alive and fully unloaded', r['host_after'] == {'alive': True, 'exit_code': None}
              and isinstance(r['module_paths'], list) and bool(r['module_paths'])
              and not any('probe_track_removal_native' in x.casefold() for x in r['module_paths']))
        report['counts'] = counts
        report['conclusion'] = ('Both raw input header counts are zero at both GUI observations; no AFBE10 input records were available.'
                                if all(n == 0 for phase in counts.values() for n in phase.values()) else
                                'Nonzero raw input records exist in at least one observation; record type and readiness remain unexamined.')
        report['status'] = 'passed_registry_headers_raw_evidence_replay'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc));raise
    finally:
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(report['status'])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--checkpoint',type=Path);p.add_argument('--sources',type=Path)
    p.add_argument('--registry-headers',action='store_true',help='Replay only stable ProductRegistry raw products/catalogue headers')
    p.add_argument('--registry-publish',action='store_true',help='Replay the publication batch and its raw phase/timer gate')
    a=p.parse_args();live=a.live.resolve();out=a.out.resolve()
    if a.registry_headers:
        if a.registry_publish or a.sources:p.error('--registry-headers excludes --registry-publish and --sources')
        return verify_registry_headers(live,out,a.checkpoint)
    batch=ROOT/'captures/revalidation-20261018/voice-registry-publish-v1' if a.registry_publish else BATCH
    if not live.is_relative_to(batch) or not out.is_relative_to(batch) or out.exists():raise ValueError('Use NEW batch output')
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'counts':{},'complete_inventory_verified':False,
            'limits':['Actual entry/version/product-item branches not exercised by empty live containers.',
                      'Positive/malformed branches have synthetic evidence only; physical files are not activation proof.']}
    def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
    def check(label,value):
        report['checks'].append({'label':label,'passed':bool(value)})
        if not value:raise AssertionError(label)
    def same(label,x,y):
        if isinstance(y,dict):
            check(label+' keys',isinstance(x,dict) and x.keys()==y.keys())
            for key in y:same(label+'/'+key,x[key],y[key])
        elif isinstance(y,list):
            check(label+' count',isinstance(x,list) and len(x)==len(y))
            for i,(value,want) in enumerate(zip(x,y)):same(label+f'/{i}',value,want)
        else:check(label,x==y and (type(y) is not bool or type(x) is bool))
    try:
        r=load(live/'report.json');check('runner completed',r['status']=='passed' and not r['pending_remote_completion'])
        check('executed runner preserved',sha(live/'tool.py')==sha(ROOT/'tools/probe_voice_inventory.py'))
        owner=load(r['ownership']['path']);check('exact owned detached host',sha(r['ownership']['path'])==r['ownership']['sha256'] and owner['new_pid']==r['pid'] and owner['after']==r['identity'] and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        fixture=load(r['fixture']['path']);check('source/copy unchanged',sha(r['fixture']['path'])==sha(owner['fixture']['source'])==r['fixture']['sha256']==owner['fixture']['sha256'])
        for path in (ROOT/'adapter/dwmapi.dll',Path(r['identity']['path']).with_name('dwmapi.dll')):check('deployed DLL identity '+str(path),sha(path)==owner['installed_after_sha256'])
        frames=r['calls'];same('three read-only RPC methods',[x['request']['method'] for x in frames],['sv_get_project_info','session.status','session.status'])
        for i,row in enumerate(frames):
            reply=json.loads(row['response']);check('complete raw RPC '+str(i),row['http_status']==200 and reply['id']==row['request']['id'] and 'error' not in reply)
            if i:check('session inactive '+str(i),reply['result']['active'] is False)
        check('one native read',len(r['steps'])==1)
        step=r['steps'][0];q=load(step['request']);native=load(step['output'])
        check('raw requests and results retained',sha(step['request'])==step['request_sha256'] and sha(step['output'])==step['output_sha256'])
        same('no mutation flags',[q['action'],q['explicit'],q['sdkVoice'],q['inventory']],['read',False,False,True])
        check('native driver completed/unloaded',step['driver_exit']==0 and 'run terminal 0\nunload thread ' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
        check('native GUI identity',native['pid']==r['pid'] and native['worker']!=native['guiBefore']==native['guiAfter'])
        same('native action status',[native['status'],native['setupStatus'],native['cleanupStatus'],native['snapshotValid']],[0,0,0,True])
        same('full before/after equality',native['before'],native['after'])
        raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative binary',hashlib.sha256(raw).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        ranges=[]
        for item in r['static_evidence']:
            evidence=load(item['path']);start,end=int(evidence['va'],16),int(evidence['end_va'],16)
            check('whole static bytes '+evidence['label'],sha(item['path'])==item['sha256'] and evidence['bytes_hex']==raw[start-0x140000000:end-0x140000000].hex())
            ranges.append({'label':evidence['label'],'address':start,'hex':evidence['bytes_hex']})
        literal=load(r['root_literals']['path']);check('root derivation evidence',sha(r['root_literals']['path'])==r['root_literals']['sha256'] and literal['input_sha256']==hashlib.sha256(raw).hexdigest())
        for item in literal['rows']:
            start=int(item['va'],16);data=bytes.fromhex(item['hex'])
            check('whole root literal '+item['value'],data==item['value'].encode()+b'\0' and raw[start-0x140000000:start-0x140000000+len(data)]==data)
            ranges.append({'label':'root literal '+item['value'],'address':start,'hex':item['hex']})
        same('requested whole code/string ranges',q['ranges'],ranges)
        range_count=24 if a.registry_publish else 15
        check(f'{range_count} loaded byte contracts',len(ranges)==range_count and len(native['loadedByteChecks'])==range_count)
        for i,(actual,want) in enumerate(zip(native['loadedByteChecks'],ranges)):
            check('loaded bytes '+str(i),actual['match'] is True and actual['actualHex']==want['hex'] and actual['label']==want['label'])
        build=load(r['helper_build']['path']);check('executed helper provenance',sha(r['helper_build']['path'])==r['helper_build']['sha256'] and build['status']=='passed')
        for item in build['sources']+build['outputs']:check('frozen helper '+item['path'],sha(item.get('snapshot',item['path']))==item['sha256'])
        data=native['before'];inventory=data['voiceInventory']
        check('typed initialized registry roots',inventory['vtable']==0x14158F3B0 and inventory['applicationVtable']==0x141592E80 and inventory['manager']>0 and inventory['application']>0)
        for symbol in ('Initialize','Enter','Leave'):check('actual WinAPI import '+symbol,inventory['import'+symbol]==inventory['expected'+symbol] and inventory['import'+symbol]>0)
        check('same host folder API import',inventory['folderImport']==inventory['folderExpected'] and inventory['folderImport']>0)
        same('lock gates and release',[inventory['lockApiMatches'],inventory['lockAcquired'],inventory['lockReleased']],[True,True,True])
        for key,items in (('arrayHeaderHex','entries'),('productsHeaderHex','products'),('catalogueHeaderHex','catalogue')):
            header=bytes.fromhex(inventory[key]);check('raw empty native header '+key,len(header)==16 and struct.unpack('<Qii',header)==(0,0,0) and inventory[items]==[])
        folder=bytes.fromhex(inventory['roamingAppDataWideHex']).decode('utf-16-le')
        same('host user folder exact UTF16',folder,inventory['roamingAppData']+'\0')
        root=Path(inventory['roamingAppData']).joinpath(*(item['value'] for item in literal['rows']))
        same('filesystem root from native code and OS',str(root),r['filesystem']['root'])
        check('native-derived root exists',root.is_dir() and r['filesystem']['exists'] is True)
        retained={row['relative']:row for row in r['filesystem']['entries']};actual=set()
        queue=[(root,0)]
        while queue:
            directory,depth=queue.pop()
            for item in os.scandir(directory):
                path=Path(item.path);relative=path.relative_to(root).as_posix();actual.add(relative)
                check('retained filesystem item '+relative,relative in retained)
                value=retained[relative];info=path.stat();linked=path.is_symlink() or path.is_junction()
                same('filesystem metadata '+relative,[path.is_dir(),linked,info.st_size,info.st_mtime_ns],[value['directory'],value['linked'],value['size'],value['mtime_ns']])
                if path.is_dir() and not linked and depth<2:queue.append((path,depth+1))
        same('bounded directory contents complete',sorted(actual),sorted(retained))
        dnni=[row for row in retained.values() if not row['directory'] and row['relative'].lower().endswith('.dnni') and row['size']>0]
        check('nonvacuous empty-registry counterexample',len(dnni)>0)
        saved_names={ref['database']['name'] for track in fixture['tracks'] for ref in [track['mainRef']]+track['groups'] if ref['database']['name']}
        check('project descriptors are distinct evidence',len(saved_names)>0)
        expected=[];library={g['uuid']:g for g in fixture['library']}
        for i,track in enumerate(fixture['tracks']):
            refs=[]
            for j,ref in enumerate([track['mainRef']]+track['groups']):
                group=track['mainGroup'] if not j else library[ref['groupID']]
                notes=[{'pitch':note['pitch'],'onset':note['onset'],'duration':note['duration'],'lyrics':note.get('lyrics',''),
                        'phonemes':note.get('phonemes',''),'detune':note.get('detune',0),'language':note.get('attributes',{}).get('languageOverride','')} for note in group['notes']]
                refs.append({'uuid':group['uuid'],'name':group.get('name',''),'offset':ref.get('blickOffset',0),'pitchOffset':ref.get('pitchOffset',0),'notes':notes})
            expected.append({'index':i,'name':track.get('name',''),'refs':refs})
        observed=json.loads(json.dumps(data['tracks']))
        for i,track in enumerate(observed):
            check('main UUID valid '+str(i),re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',track['refs'][0]['uuid']) is not None)
            track['refs'][0]['uuid']=expected[i]['refs'][0]['uuid']
        same('actual model still matches source fixture',observed,expected)
        check('inactive clean termination',data['sessionActive'] is False and r['host_after']=={'alive':True,'exit_code':None} and not r.get('cleanup_failure') and not any('probe_track_removal_native' in value.casefold() for value in r['module_paths']))
        before=batch/'before-v1'
        for item in load(before/'manifest.json'):
            archived=before/item['path'];relative=Path(item['path'])
            check('preserved baseline '+item['path'],sha(archived)==item['sha256'])
            if relative.suffix in ('.dll','.a'):check('product build unchanged '+item['path'],sha(ROOT/relative)==item['sha256'])
            elif relative.parts[0] in ('sdk','adapter') and 'tests' not in relative.parts and relative.name!='sv_layout.h' and relative.suffix in ('.c','.cpp','.h','.bat','.def'):
                check('product tokens unchanged '+item['path'],re.findall(r'\S',without_comments(archived.read_text(encoding='utf-8')))==re.findall(r'\S',without_comments((ROOT/relative).read_text(encoding='utf-8'))))
        def macros(path):return {k:v.strip() for k,v in re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',without_comments(Path(path).read_text(encoding='utf-8')),re.M)}
        old,new=macros(before/'sdk/backend/live/sv_layout.h'),macros(ROOT/'sdk/backend/live/sv_layout.h')
        added=new.keys()-old.keys()
        prior_count,added_count=(371,2) if a.registry_publish else (333,34)
        check(f'{prior_count} prior layout values unchanged',len(old)==prior_count and all(new.get(k)==v for k,v in old.items()))
        check(f'{added_count} scoped diagnostic additions',len(new)==prior_count+added_count and len(added)==added_count and all(k.startswith(('SV_DB_','SV_VA_DB_','SV_TAG_DB_','SV_TAG_VOICE_DB_','SV_TAG_PRODUCT_','SV_APP_FIELD_','SV_PRODUCT_')) for k in added))
        for folder in (ROOT/'sdk/backend/live',ROOT/'adapter/src'):
            for path in folder.glob('*'):
                if path.suffix not in ('.c','.cpp','.h') or path.name=='sv_layout.h':continue
                code=without_comments(path.read_text(encoding='utf-8'))
                check('new fields unused in product '+path.name,not any(re.search(r'\b'+key+r'\b',code) for key in added|{'SvVoiceArrayHeader','SvVoiceSharedPair','SvVoiceVersionVector','SvVoiceVersionKey'}))
        proof=load(BATCH/'build-equivalence-v1/report.json')
        check('actual C/archive objects unchanged',proof['status']=='passed' and len(proof['objects'])==3 and all(row['equal'] and sha(row['archive'])==row['archive_sha256'] and sha(row['member'])==row['built_sha256'] and sha(row['source'])==row['sha256'] for row in proof['objects']))
        if a.checkpoint:
            count=7 if a.registry_publish else 18
            cp=load(a.checkpoint);check(f'saved IDA{count} readback',cp['status']=='saved_and_readback_passed' and cp['readback_count']==count and sha(cp['idb_path'])==cp['idb_sha256'] and sha(cp['notes_path'])==cp['notes_sha256'])
        if a.registry_publish:
            from verify_voice_registry_publish import verify
            report['registry_state']=verify(ROOT,batch,raw,native,q,check,sha,load)
        if a.sources:
            for item in load(a.sources/'manifest.json'):check('final source '+item['path'],sha(a.sources/item['path'])==sha(ROOT/item['path'])==item['sha256'])
        report['counts']={'loaded_contracts':len(ranges),'manager_entries':0,'versions':0,'products':0,'catalogue':0,'filesystem_entries':len(retained),'physical_dnni_files':len(dnni),'project_named_bindings':len(saved_names)}
        report['conclusion']='Native initialized registry containers are empty despite physical DNNI files in host-derived data root; no installed/activated conclusion follows from empty registry or project bindings.'
        report['status']='passed_with_unresolved_inventory'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'status':report['status'],'checks':len(report['checks']),'counts':report['counts']}))


if __name__=='__main__':main()
