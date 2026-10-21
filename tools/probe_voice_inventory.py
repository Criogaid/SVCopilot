"""Observe initialized voice manager on GUI under its verified WinAPI lock.

Exact owned test host only. No refresh, initialization, license operation,
model write or project reload. An explicit flag permits a separately recorded
finish of the SDK session created by cold getters before the read action.
"""
import argparse
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import struct
import subprocess

import probe_track_removal_native as transport
from revalidate_live_readonly import snapshot

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/voice-inventory-live-v1'
PRIOR = ROOT / 'captures/revalidation-20261018/voice-inventory-v1'


def load(path):
    return json.loads(Path(path).read_bytes().rstrip(b'\0'))


def sha(path):
    return transport.reads.sha(Path(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--owned-report', type=Path, required=True)
    parser.add_argument('--helpers', type=Path, required=True)
    parser.add_argument('--reference-report', type=Path, help='Closed exact-owner native reference required by registry-headers')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--finish-cold-session', action='store_true',
                        help='Explicitly finish the observed SDK getter session on this ownership-proven test host before the read')
    modes=parser.add_mutually_exclusive_group()
    modes.add_argument('--registry-state', action='store_true', help='Also observe raw registry phase/flag in the publication batch; never invokes its callbacks')
    modes.add_argument('--project-singers',action='store_true',help='Observe public project-binding C queries on GUI, including exact/substring counterexamples')
    modes.add_argument('--session-presence',action='store_true',help='Read only the presence boolean of the in-memory registry credential and raw phase/gate; no manager/filesystem/cache/network work')
    modes.add_argument('--registry-headers',action='store_true',help='Read only existing ProductRegistry identity and two16B headers on GUI; no manager or record access')
    modes.add_argument('--catalogue-fetch',action='store_true',help='Run the verified normal host catalogue request once, with retained completion ownership; mutates catalogue, no authentication/cache operation')
    parser.add_argument('--observe-response',action='store_true',help='With catalogue-fetch, observe only response length/JSON validity/API status and restore the native response slot before unload')
    parser.add_argument('--installed-query',action='store_true',help='Also retain the installed-singer RPC result or typed error, without asserting readiness')
    args = parser.parse_args()
    if args.observe_response and not args.catalogue_fetch:parser.error('--observe-response requires --catalogue-fetch')
    if args.registry_headers and (not args.reference_report or args.finish_cold_session or args.installed_query):
        parser.error('--registry-headers requires --reference-report and excludes session finish / installed query')
    output_batch = ROOT/'captures/revalidation-20261018/voice-registry-publish-v1' if args.registry_state else BATCH
    if args.project_singers:output_batch=ROOT/'captures/revalidation-20261018/project-singers-v1'
    if args.session_presence or args.catalogue_fetch:output_batch=ROOT/'captures/revalidation-20261019/inventory-source'
    if args.registry_headers:output_batch=ROOT/'captures/revalidation-20261020/registry-headers'
    out = args.out.resolve()
    if out.exists() or not out.is_relative_to(output_batch):
        raise ValueError('Use NEW inventory live batch output')
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    report = {'status': 'incomplete', 'utc': datetime.now(timezone.utc).isoformat(),
              'calls': [], 'checks': [], 'steps': [],
              'limits': ['Native current-state snapshot; installed/activated interpretation requires separate evidence.',
                         'No model mutation or license/activation request; no arbitrary concurrent replacement proof.',
                         'Optional cold SDK session finish is a separate lifecycle action, not a read-only operation.']}
    process = None
    pending = False
    def save():
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        if not value:
            raise AssertionError(label)
    def rpc(method,allow_error=False):
        check('RPC exact process still alive', process.state() == (True, None))
        request = {'jsonrpc': '2.0', 'id': len(report['calls'])+1, 'method': method, 'params': {}}
        row = {'request': request}
        report['calls'].append(row)
        connection = http.client.HTTPConnection('127.0.0.1', 28765, timeout=5)
        try:
            connection.request('POST', '/', json.dumps(request).encode(), {'Content-Type': 'application/json'})
            response = connection.getresponse()
            body = response.read(65537)
            row.update(http_status=response.status, response=body.decode('utf-8'))
            value = json.loads(body)
            check('RPC complete typed response', response.status == 200 and len(body) <= 65536 and value.get('id') == request['id'] and (allow_error or 'error' not in value))
            return value.get('result',value.get('error'))
        except Exception as exc:
            row['failure'] = repr(exc)
            raise
        finally:
            connection.close()
            save()
    try:
        owner_path = args.owned_report.resolve()
        owner = load(owner_path)
        check('ownership report', owner_path.is_relative_to(ROOT / 'captures') and owner['status'] == 'deployed_and_open_readback_passed' and owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        check('current listener identity', snapshot() == owner['after'])
        process = transport.Process(owner['new_pid'])
        fixture = Path(owner['fixture']['copy']).resolve()
        report.update(pid=owner['new_pid'], identity=owner['after'], creation_filetime=transport.filetime(process),
                      ownership={'path': str(owner_path), 'sha256': sha(owner_path)},
                      fixture={'path': str(fixture), 'sha256': sha(fixture)})
        if args.registry_headers:
            reference_path=args.reference_report.resolve();reference=load(reference_path)
            check('closed reference below captures',reference_path.is_relative_to(ROOT/'captures'))
            check('exact closed reference identity',reference['restored'] is True and
                  reference['pending_remote_completion'] is False and reference['identity']==report['identity'] and
                  reference['pid']==report['pid'] and reference['creation_filetime']==report['creation_filetime'])
            check('held executable matches closed owner',process.path.resolve()==Path(owner['after']['path']).resolve())
            report['reference_report']={'path':str(reference_path),'sha256':sha(reference_path)}
            report['limits']=['Existing ProductRegistry identity and two16B headers only; no record data or manager reads.',
                              'Both headers and roots reread within each GUI callback; no independent registry lock or concurrent snapshot guarantee.',
                              'Any nonzero count proves raw records only; no installed/activated or local-version readiness claim.',
                              'No accessor/constructor, refresh, credentials, account/cache, filesystem inventory, project write/reopen or history action.']
        check('source/copy unchanged', sha(fixture) == sha(owner['fixture']['source']) == owner['fixture']['sha256'])
        for path in (process.path.with_name('dwmapi.dll'), ROOT / 'adapter/dwmapi.dll'):
            check('deployed DLL ' + str(path), sha(path) == owner['installed_after_sha256'])
        info = rpc('sv_get_project_info')
        check('owned loaded fixture', Path(info['fileName']).resolve() == fixture and info['trackCount'] == len(load(fixture)['tracks']))
        initial_active = rpc('session.status')['active']
        report['initial_session_active'] = initial_active
        check('inactive or explicitly finish owned cold session', initial_active is False or args.finish_cold_session)
        helpers = args.helpers.resolve()
        check('helpers below batch', helpers.is_relative_to(output_batch))
        build = load(helpers / 'report.json')
        check('helper build passed', build['status'] == 'passed')
        for item in build['sources'] + build['outputs']:
            check('frozen helper provenance ' + item['path'], sha(item.get('snapshot', item['path'])) == item['sha256'])
            if args.registry_headers:check('current helper applicability '+item['path'],sha(ROOT/item['path'])==item['sha256'])
        if args.registry_headers:check('helper includes history snapshot','timeaxis' in build['features'])
        report['helper_build'] = {'path': str(helpers / 'report.json'), 'sha256': sha(helpers / 'report.json')}
        paths = [PRIOR / name for name in ('manager-static-v1/managerAccessor.json', 'manager-static-v1/managerCtor.json',
                 'manager-static-v2/managerRefresh.json', 'manager-static-v2/entryFromPath.json')]
        paths += [BATCH / name for name in ('version-static-v1/versionOwnedFactory.json', 'version-static-v3/versionReady.json',
                  'state-static-v2/entryProductRecord.json', 'state-static-v1/pickerStateRefresh.json', 'state-static-v1/entryCacheWriter.json',
                  'roots-static-v1/productManagerCtor.json', 'roots-static-v1/voiceDataRoot.json', 'roots-static-v2/hostDataRoot.json')]
        if args.registry_state:
            source_batch=ROOT/'captures/revalidation-20261018/voice-registry-source-v1'
            paths += [source_batch/'callbacks-static-v1/productRegistryTimer.json',source_batch/'state-static-v1/productRegistryStateStep.json']
            paths += [output_batch/'publish-static-v1'/f'{name}.json' for name in ('productsResponse','productsResponseParser','productsArraySwap','registryChangedCallback','listenerDispatch','registryReset')]
            paths += [output_batch/'parse-static-v1/productsJsonParse.json']
        if args.session_presence or args.catalogue_fetch:
            paths=[output_batch/'catalogue-publication-static'/f'{name}.json' for name in
                   ('registryRequestHeaders','cataloguePageRequest','cataloguePublish','catalogueRequest')]
        if args.registry_headers:
            paths=[PRIOR/'records-static-v1/mergedVoiceRecords.json',
                   ROOT/'captures/revalidation-20261018/voice-registry-publish-v1/publish-static-v1/productsArraySwap.json',
                   PRIOR/'records-static-v1/applicationAccessor.json']
            checkpoint_path=output_batch/'static-v1/checkpoint.json';checkpoint=load(checkpoint_path)
            check('current bounded static checkpoint',checkpoint['status']=='passed_registry_header_static_reuse_checkpoint')
            report['static_checkpoint']={'path':str(checkpoint_path),'sha256':sha(checkpoint_path)}
        if args.catalogue_fetch:
            check('helper catalogue feature enabled','catalogue' in build['features'])
            index=load(output_batch/'catalogue-callback-static/index.json')
            paths += [output_batch/'catalogue-callback-static'/(row['label']+'.json') for row in index['functions']]
            if args.observe_response:
                observed=ROOT/'captures/revalidation-20261020/voice-properties-acceptance/response-static-v1'
                paths += [observed/(row['label']+'.json') for row in load(observed/'index.json')['functions']]
            report['limits']=['Normal native catalogue request, not a local installed/activated inventory query.',
                              'Callback completion does not prove HTTP success; count is the published catalogue record count.',
                              'No credential contents, cache parsing/modification, authentication request or model setter.',
                              'Native completion owns context/code until final destroy and a later GUI barrier; never unload/retry over a pending call.']
        image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        if args.registry_headers:check('authoritative image unchanged',sha(ROOT/'captures/synthv-unpacked-fixed.exe')==checkpoint['input_sha256'])
        report['static_evidence'] = []
        ranges = []
        for path in paths:
            evidence = load(path)
            start, end = int(evidence['va'], 16), int(evidence['end_va'], 16)
            check('static whole bytes ' + evidence['label'], evidence['bytes_hex'] == image[start-0x140000000:end-0x140000000].hex())
            ranges.append({'label': evidence['label'], 'address': start, 'hex': evidence['bytes_hex']})
            report['static_evidence'].append({'path': str(path), 'sha256': sha(path)})
        literals={'rows':[]}
        if not args.registry_headers:
            literal_path = BATCH / 'root-literals-v1.json'
            literals = load(literal_path)
            report['root_literals'] = {'path': str(literal_path), 'sha256': sha(literal_path)}
        for item in literals['rows']:
            start = int(item['va'], 16)
            data = bytes.fromhex(item['hex'])
            check('native root literal ' + item['value'], data == image[start-0x140000000:start-0x140000000+len(data)] and data == item['value'].encode()+b'\0')
            ranges.append({'label': 'root literal ' + item['value'], 'address': start, 'hex': item['hex']})
        request_path, target = out / '000-request.json', out / '000-native.json'
        request = {'action': 'read', 'argument': 'project', 'index': 0, 'explicit': False, 'extended': False,
                   'voiceState': False, 'sdkVoice': False, 'inventory': True, 'expectedPath': str(fixture),
                   'output': str(target), 'ranges': ranges}
        if args.observe_response:request['catalogueObserveResponse']=True
        if args.registry_state:request['registryState']=True
        if args.registry_headers:request['registryHeadersOnly']=True
        if args.session_presence or args.catalogue_fetch:request['registrySessionPresenceOnly']=True
        if args.catalogue_fetch:request['action']='catalogue-fetch'
        if args.project_singers:
            saved=load(fixture)
            names=list(dict.fromkeys(ref['database']['name'] for track in saved['tracks'] for ref in [track['mainRef']]+track['groups'] if ref['database']['name']))
            request.update(projectSingers=True,workerSingers=True,singerQueries=[None,'','__missing_voice__']+names+['__prefix__'+name+'__suffix__' for name in names])
        if initial_active:
            # The cold root getter creates an SDK environment. This is a
            # separate lifecycle action, never reported as a read-only query.
            finish_request = dict(request, action='finish', projectSingers=False,
                                  workerSingers=False, output=str(out/'cold-finish-native.json'))
            finish_path = out/'cold-finish-request.json'
            finish_path.write_text(json.dumps(finish_request)+'\n', encoding='utf-8')
            finish_row = {'request':str(finish_path), 'request_sha256':sha(finish_path)}
            report['cold_session_finish'] = finish_row
            pending = True
            save()
            result = subprocess.run([str(helpers/'probe_track_removal_native.exe'), str(report['pid']), str(process.path),
                    str(report['creation_filetime']), str(helpers/'probe_track_removal_native.dll'), str(finish_path)],
                    capture_output=True, text=True, encoding='utf-8', timeout=110)
            finish_row.update(driver_exit=result.returncode, driver_stdout=result.stdout, driver_stderr=result.stderr)
            check('cold finish driver terminal/unload', result.returncode==0 and 'run terminal 0\nunload thread ' in result.stdout and result.stdout.endswith('unload terminal 1\n'))
            pending = False
            finished = load(finish_request['output'])
            finish_row.update(output=finish_request['output'], output_sha256=sha(finish_request['output']))
            check('cold finish GUI/status', finished['snapshotValid'] and finished['pid']==report['pid'] and
                  finished['guiBefore']==finished['guiAfter']!=finished['worker'] and
                  finished['status']==finished['setupStatus']==finished['cleanupStatus']==0)
            check('cold finish loaded bytes', len(finished['loadedByteChecks'])==len(ranges) and
                  all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(finished['loadedByteChecks'],ranges)))
            before, after = dict(finished['before']), dict(finished['after'])
            check('cold session completed', before.pop('sessionActive') is True and after.pop('sessionActive') is False)
            check('cold finish retains snapshot', before==after)
            check('inactive after cold finish', rpc('session.status')['active'] is False)
        request_path.write_text(json.dumps(request) + '\n', encoding='utf-8')
        row = {'request': str(request_path), 'request_sha256': sha(request_path)}
        report['steps'].append(row)
        pending = True
        save()
        result = subprocess.run([str(helpers / 'probe_track_removal_native.exe'), str(report['pid']), str(process.path),
                str(report['creation_filetime']), str(helpers / 'probe_track_removal_native.dll'), str(request_path)],
                capture_output=True, text=True, encoding='utf-8', timeout=110)
        row.update(driver_exit=result.returncode, driver_stdout=result.stdout, driver_stderr=result.stderr)
        (out / '000-driver.log').write_text(result.stdout+result.stderr, encoding='utf-8')
        # A typed setup/action rejection can still terminate and unload cleanly.
        # Preserve that evidence without inventing an outstanding remote call.
        if 'run terminal ' in result.stdout and result.stdout.endswith('unload terminal 1\n'):
            pending=False
        check('driver terminal/unload', result.returncode == 0 and 'run terminal 0\nunload thread ' in result.stdout and result.stdout.endswith('unload terminal 1\n'))
        pending = False
        native = load(target)
        row.update(output=str(target), output_sha256=sha(target))
        check('all loaded code bytes', len(native['loadedByteChecks']) == len(ranges) and all(x['match'] and x['actualHex'] == y['hex'] for x, y in zip(native['loadedByteChecks'], ranges)))
        check('GUI snapshot completed', native['pid'] == report['pid'] and native['guiBefore'] == native['guiAfter'] and native['guiBefore'] != native['worker'] and native['snapshotValid'])
        check('read action status', native['status'] == native['setupStatus'] == native['cleanupStatus'] == 0)
        before,after=dict(native['before']),dict(native['after'])
        if args.registry_headers:
            before.pop('voiceInventory');after.pop('voiceInventory')
        check('no model/session change',before==after and before['sessionActive'] is False)
        inventory = native['before']['voiceInventory']
        if args.registry_headers:
            observations=[]
            for label in ('before','after'):
                data=native[label];value=data['voiceInventory']
                check(label+' registry header-only schema',set(value)=={'registryHeadersOnly','registry','registryVtable',
                      'registryReadback','registryVtableReadback','productsHeader','catalogueHeader','stable'} and
                      value['registryHeadersOnly'] is True and value['stable'] is True)
                check(label+' registry identity stable',value['registry']>0 and value['registry']==value['registryReadback'] and
                      value['registryVtable']==value['registryVtableReadback']==int(checkpoint['header_contract']['registry_tag'],16))
                counts={}
                for key in ('products','catalogue'):
                    head=value[key+'Header'];raw=bytes.fromhex(head['rawHex'])
                    check(label+' '+key+' complete stable header',len(raw)==16 and head['readbackHex']==head['rawHex'])
                    pointer,capacity,count=struct.unpack('<Qii',raw)
                    check(label+' '+key+' decoded header',[pointer,capacity,count]==[head['data'],head['capacity'],head['count']] and
                          0<=count<=capacity and (pointer!=0 or capacity==count==0))
                    counts[key]=count
                check(label+' preferred fixture model',data['tracks']==transport.projection(load(fixture)))
                check(label+' closed reference TimeAxis/history',data['timeaxis']==load(reference['steps'][-1]['output'])['after']['timeaxis'])
                observations.append({'stage':label,'counts':counts,'raw_inputs_empty':all(n==0 for n in counts.values())})
            report['registry_headers']=observations
            report['restored']=True
            check('inactive after',rpc('session.status')['active'] is False)
            report['status']='checks_passed_cleanup_pending'
            return
        if args.session_presence or args.catalogue_fetch:
            check('presence payload contains only boolean and raw phase/gate',set(inventory)=={'hasSessionCredential','registryState'} and type(inventory['hasSessionCredential']) is bool)
            if args.catalogue_fetch:
                call=native['catalogueFetch'];report['catalogue_fetch']=call
                check('native completion/owner released',call['started'] and call['sourceConsumed'] and call['barrier'] and call['fault']==0 and call['remaining']==0 and call['invokes']==1)
                check('native completion GUI',call['gui']==call['callbackThread']==native['guiBefore'])
                check('copy/move ownership balanced',call['copies']>0 and call['moves']>0 and call['destroys']==1+call['copies']+call['moves'])
                if args.observe_response:check('native response slot restored before unload',call['responseHookRestored'])
            report['registry_prerequisite']=inventory
            report['restored']=True
            check('inactive after',rpc('session.status')['active'] is False)
            report['status']='checks_passed_cleanup_pending'
            return
        check('manager lock gated and released', inventory['lockApiMatches'] and inventory['lockAcquired'] and inventory['lockReleased'])
        report['counts'] = {'manager_entries': len(inventory['entries']), 'versions': sum(len(e['versions']) for e in inventory['entries']),
                            'products': len(inventory['products']), 'catalogue': len(inventory['catalogue'])}
        if args.project_singers:
            rpc('sv_list_singers')
            rpc('sv_list_installed_singers',allow_error=True)
        elif args.installed_query:
            report['installed_query']=rpc('sv_list_installed_singers',allow_error=True)
        segments = [item['value'] for item in literals['rows']]
        check('ordered host path derivation', segments == ['Dreamtonics', 'Synthesizer V Studio 2', 'databases'])
        data_root = Path(inventory['roamingAppData']).joinpath(*segments)
        report['filesystem'] = {'root': str(data_root), 'exists': data_root.exists(), 'entries': [],
                                'limits': ['Three directory levels, at most512 entries each; no metadata content or license-cache read.']}
        def observe_directory(path, depth):
            children = sorted(path.iterdir(), key=lambda child: child.name.casefold())
            check('bounded native-derived folder ' + str(path), len(children) <= 512)
            for child in children:
                info = child.stat()
                linked = child.is_symlink() or child.is_junction()
                row = {'relative': child.relative_to(data_root).as_posix(), 'directory': child.is_dir(),
                       'linked': linked, 'size': info.st_size, 'mtime_ns': info.st_mtime_ns}
                report['filesystem']['entries'].append(row)
                if row['directory'] and not linked and depth < 2:
                    check('resolved folder stays below native root', child.resolve().is_relative_to(data_root.resolve()))
                    observe_directory(child, depth+1)
        if data_root.is_dir():
            observe_directory(data_root, 0)
        check('inactive after', rpc('session.status')['active'] is False)
        report['status'] = 'checks_passed_cleanup_pending'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        if process:
            report['pending_remote_completion'] = pending
            report['host_after'] = dict(zip(('alive', 'exit_code'), process.state(10000)))
            try:
                check('exact host survives', report['host_after'] == {'alive': True, 'exit_code': None})
                check('same listener after', snapshot() == report['identity'])
                modules = subprocess.run(['powershell.exe', '-NoLogo', '-NoProfile', '-NonInteractive', '-Command',
                    f"$ErrorActionPreference='Stop'; @(Get-Process -Id {report['pid']} | Select-Object -ExpandProperty Modules | Select-Object -ExpandProperty FileName) | ConvertTo-Json"],
                    capture_output=True, text=True, encoding='utf-8', check=True, timeout=20)
                report['module_paths'] = json.loads(modules.stdout)
                check('probe module unloaded', not any('probe_track_removal_native' in path.casefold() for path in report['module_paths']))
                check('source/copy still unchanged', sha(fixture) == sha(owner['fixture']['source']) == owner['fixture']['sha256'])
            except Exception as exc:
                report.update(status='cleanup_failed', cleanup_failure=repr(exc))
            finally:
                process.close()
        if report['status'] == 'checks_passed_cleanup_pending':
            report['status'] = 'passed'
        save()
        print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'counts': report.get('counts')}))


if __name__ == '__main__':
    main()
