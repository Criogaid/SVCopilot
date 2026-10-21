"""Exercise deployed SDK domains through the exact-owner native/RPC transport.

Each mode uses its retained static gates and independent sample expectations;
mutations finish notifications and restore the disposable fixture.
"""
import argparse
import copy
import http.client
import hashlib
import json
from pathlib import Path
import subprocess
import struct
import time

from probe_factory_arities import file_projection
from probe_track_removal_native import Process, filetime
from revalidate_sample_reads import sha as file_sha
from revalidate_live_readonly import snapshot

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return file_sha(Path(path))


def load(path):
    return json.loads(Path(path).read_bytes().rstrip(b'\0'))


def installed_database_ready_gates(retain, check, same):
    """Recheck original bytes for precisely the ready descriptor/F0 consumers."""
    image_path = ROOT / 'captures/synthv-unpacked-fixed.exe'
    image = image_path.read_bytes()
    ranges = {}

    def add(label, address, raw):
        start = address - 0x140000000
        same('ready complete original bytes ' + label, raw, image[start:start + len(bytes.fromhex(raw))].hex())
        if address in ranges:
            same('ready shared function has identical evidence', ranges[address]['hex'], raw)
        else:
            ranges[address] = dict(label=label, address=address, hex=raw)

    for relative in ('revalidation-20261019/computed-pitch/static',
                     'revalidation-20261020/installed-database-descriptor/static-v1'):
        directory = ROOT / 'captures' / relative
        index = retain(directory / 'index.json')
        same('ready original image identity', sha(image_path), index['input_sha256'])
        for row in index['functions']:
            body = retain(directory / (row['label'] + '.json'))
            address, end = int(body['va'], 16), int(body['end_va'], 16)
            same('ready complete function extent', len(bytes.fromhex(body['bytes_hex'])), end - address)
            add(body['label'], address, body['bytes_hex'])
        for table in index['tables']:
            add('table-' + table['va'], int(table['va'], 16), table['bytes_hex'])
    directory = ROOT / 'captures/revalidation-20261018/voice-inventory-v1/manager-static-v1'
    for label in ('descriptorLookup', 'lookupByNameVersion', 'managerCtor'):
        body = retain(directory / (label + '.json'))
        same('ready manager complete function extent', len(bytes.fromhex(body['bytes_hex'])),
             int(body['end_va'], 16) - int(body['va'], 16))
        add(label, int(body['va'], 16), body['bytes_hex'])
    proof = retain(ROOT / 'captures/revalidation-20261019/voice-current/ida-gate.json')
    same('ready setter complete IDA functions', proof['status'], 'complete_original_functions_match_authoritative_IDA')
    selected = {'databaseSetter', 'descriptorEqual', 'descriptorAssign', 'descriptorCopy',
                'databaseActionUndo', 'databaseActionPerform', 'actionPerformBridge',
                'resolvedDescriptor', 'releaseDescriptor', 'utf8_ctor', 'string_release'}
    same('ready setter evidence is complete', {row['label'] for row in proof['ranges']} & selected, selected)
    for row in proof['ranges']:
        if row['label'] in selected:
            add(row['label'], row['address'], row['hex'])
    check('bounded ready installed ABI gate', 0 < len(ranges) <= 64)
    return list(ranges.values())


def diagnostic_layout_proof(product_build_report, product_build, build, out, check, same):
    """Verify diagnostic additions leave the complete frozen product header unchanged."""
    same('Retake product baseline build',product_build['status'],'passed_sdk_and_adapter_builds_sources_frozen')
    layout_relative = 'sdk/backend/live/sv_layout.h'
    old_layout = product_build_report.resolve().parent/'sources'/layout_relative
    new_layout = Path(next(row['snapshot'] for row in build['sources'] if row['path']==layout_relative))
    begin,end = '/* SV_PROBE_RETAKES_LAYOUT_BEGIN */','/* SV_PROBE_RETAKES_LAYOUT_END */'
    original = old_layout.read_text(encoding='utf-8')
    current = new_layout.read_text(encoding='utf-8')
    check('one guarded diagnostic layout block',current.count(begin)==current.count(end)==1)
    first,last = current.index(begin),current.index(end)+len(end)
    check('diagnostic layout guard',current[first:last].splitlines()[1]=='#ifdef SV_PROBE_RETAKES')
    projection = current[:first]+current[last+1:]
    guards = ['SV_PROBE_RETAKES']
    additional_blocks = []
    for macro,marker,trailing in (('SV_PROBE_REF_RANGES','SV_PROBE_REF_RANGES',2),
                                 ('SV_PROBE_SELECTION_CALLBACKS','SV_PROBE_SELECTION_CALLBACKS',1),
                                 ('SV_PROBE_INSTALLED_SINGERS','SV_PROBE_VERSION_DATABASE',1)):
        extra = dict(macro=macro,begin='/* '+marker+'_LAYOUT_BEGIN */',end='/* '+marker+'_LAYOUT_END */')
        if extra['begin'] in current or extra['end'] in current:
            check('one extra diagnostic block '+macro,projection.count(extra['begin'])==projection.count(extra['end'])==1)
            start,stop = projection.index(extra['begin']),projection.index(extra['end'])+len(extra['end'])
            check('diagnostic guard '+macro,projection[start:stop].splitlines()[1]=='#ifdef '+macro)
            same('diagnostic exact trailing newlines '+macro,projection[stop:stop+trailing],'\n'*trailing)
            projection = projection[:start]+projection[stop+trailing:]
            guards.append(macro);additional_blocks.append(extra)
    same('unchanged complete product layout projection',projection,original)
    proof = dict(macro='SV_PROBE_RETAKES',begin=begin,end=end,
        baseline_path=str(old_layout),baseline_sha256=sha(old_layout),
        current_path=str(new_layout),current_sha256=sha(new_layout),projection_equal=True,preprocessed=[])
    if additional_blocks:proof['additional_blocks']=additional_blocks
    for category in ('sources','outputs'):
        for row in product_build[category]:
            relative = row['path']
            if not relative.startswith(('sdk/','adapter/')) or relative.startswith(('adapter/tests/','sdk/tests/')):continue
            if relative==layout_relative:
                same('Retake frozen baseline header',sha(old_layout),row['sha256']); continue
            same('Retake unchanged product '+relative,sha(ROOT/relative),row['sha256'])
            if category=='sources':
                check('diagnostic guards unused in product '+relative,
                      all(guard.encode('ascii') not in (ROOT/relative).read_bytes() for guard in guards))
    for compiler, language in (('gcc','c'),('g++','c++')):
        before,after = out/('layout-'+language.replace('+','p')+'-before.i'),out/('layout-'+language.replace('+','p')+'-after.i')
        argv_before = [compiler,'-E','-P','-x',language,str(old_layout),'-o',str(before)]
        argv_after = [compiler,'-E','-P','-x',language,str(new_layout),'-o',str(after)]
        first_run = subprocess.run(argv_before,capture_output=True,text=True,timeout=60)
        second_run = subprocess.run(argv_after,capture_output=True,text=True,timeout=60)
        item = dict(compiler=compiler,argv_before=argv_before,argv_after=argv_after,
            exit_before=first_run.returncode,exit_after=second_run.returncode,before=str(before),after=str(after),
            stderr_before=first_run.stderr,stderr_after=second_run.stderr)
        proof['preprocessed'].append(item)
        check('Retake product layout preprocess '+language,first_run.returncode==second_run.returncode==0)
        item.update(sha256_before=sha(before),sha256_after=sha(after))
        same('Retake identical product header preprocessing '+language,sha(before),sha(after))
    return proof


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('owned-report', 'helpers', 'out'):
        parser.add_argument('--' + key, type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--computed-pitch', action='store_true')
    mode.add_argument('--timeaxis-final', action='store_true')
    mode.add_argument('--f0-readiness', action='store_true')
    mode.add_argument('--track-creation', action='store_true')
    mode.add_argument('--reference-offsets', action='store_true')
    mode.add_argument('--voice-bindings', action='store_true')
    mode.add_argument('--automation-clear', action='store_true')
    mode.add_argument('--math',action='store_true')
    mode.add_argument('--initialization',action='store_true')
    mode.add_argument('--rpc-dispatch',action='store_true')
    mode.add_argument('--database-rpc',action='store_true')
    mode.add_argument('--voice-rpc',action='store_true')
    mode.add_argument('--batch-notes',action='store_true')
    mode.add_argument('--note-rpc',action='store_true')
    mode.add_argument('--null-result', action='store_true')
    mode.add_argument('--note-onset-signed',action='store_true')
    mode.add_argument('--note-pitch-conversion',action='store_true')
    mode.add_argument('--legacy-wrapper',action='store_true')
    mode.add_argument('--admission-roots',action='store_true')
    mode.add_argument('--installed-singers',action='store_true')
    mode.add_argument('--nested-bindings',action='store_true')
    mode.add_argument('--catalogue-reads',action='store_true')
    mode.add_argument('--write-scenarios',action='store_true')
    mode.add_argument('--native-cores',action='store_true')
    mode.add_argument('--structured-bridge',action='store_true')
    mode.add_argument('--rpc-followup',action='store_true')
    mode.add_argument('--owner-publication',action='store_true')
    mode.add_argument('--product-controls',action='store_true')
    mode.add_argument('--scalar-boundaries',action='store_true')
    mode.add_argument('--rpc-session-cleanup',action='store_true')
    mode.add_argument('--installed-database',action='store_true')
    mode.add_argument('--installed-database-ready',action='store_true',
                      help='Require three ready native versions, then query/bind/sample/history without project donors')
    mode.add_argument('--note-weak-lifetime',action='store_true')
    mode.add_argument('--track-weak-lifetime',action='store_true')
    mode.add_argument('--mixed-session',action='store_true')
    mode.add_argument('--callback-lifetime',action='store_true')
    mode.add_argument('--structured-writes',action='store_true')
    mode.add_argument('--curve-wire',action='store_true')
    mode.add_argument('--retakes',action='store_true')
    mode.add_argument('--process-audio',action='store_true')
    mode.add_argument('--note-time-range',action='store_true')
    mode.add_argument('--ref-time-range',action='store_true')
    mode.add_argument('--group-clone',action='store_true')
    mode.add_argument('--ref-clone',action='store_true')
    mode.add_argument('--track-clone',action='store_true')
    mode.add_argument('--ref-target',action='store_true')
    mode.add_argument('--point-clone',action='store_true')
    mode.add_argument('--curve-clone',action='store_true')
    mode.add_argument('--arrangement-selection',action='store_true')
    mode.add_argument('--selection-callbacks',action='store_true')
    mode.add_argument('--clear-callbacks',action='store_true')
    parser.add_argument('--capture-build-report',type=Path,help='Frozen exact-PID Windows process-loopback executable')
    parser.add_argument('--retake-read-control',action='store_true',help='With --retakes, compare the same getter chain before and after the read-only native snapshot; no Retake writes')
    parser.add_argument('--product-build-report',type=Path,help='Frozen SDK/adapter build required for Retake diagnostic-only layout equivalence')
    parser.add_argument('--expect-rpc-defects',action='store_true',help='Record callback delivery loss and false singer success on the previous deployed artifact')
    parser.add_argument('--expect-catalogue-errors',action='store_true')
    parser.add_argument('--expect-nested-errors',action='store_true',help='Record old wrong inherited index closures before the generated catalogue fix')
    parser.add_argument('--inventory-observe',action='store_true',help='With installed-singers, observe manager header once without worker scans')
    parser.add_argument('--voice-properties',action='store_true',help='With installed-singers, compare registered descriptive language/range with independent metadata')
    parser.add_argument('--callback-diagnostics',action='store_true',help='With structured-bridge, inspect fixed callback library/global prerequisites only')
    parser.add_argument('--expected-voices',type=Path,help='Independently decoded physical metadata; used only as the installed query test oracle')
    parser.add_argument('--expect-onset-rejection',action='store_true',help='Record the old installed C refusal, not a passing signed-onset implementation')
    parser.add_argument('--expect-pitch-rejection',action='store_true')
    parser.add_argument('--installed-f0-name',help='With --computed-pitch, temporarily bind this native-installed voice through the C descriptor setter')
    parser.add_argument('--inventory-live',type=Path,help='Completed native inventory capture supplying the installed F0 voice')
    parser.add_argument('--thunk-errors',action='store_true',help='With --note-rpc, verify protected native rejections before C CRUD/history')
    parser.add_argument('--diag-chain',action='store_true',help='With --batch-notes, check GUI diagnostic snapshots against actual C states')
    parser.add_argument('--expect-math-mismatch',action='store_true',help='Retain the original C/math discrepancy before deployment')
    args = parser.parse_args()
    if args.installed_database_ready and not (args.product_build_report and args.expected_voices):
        parser.error('--installed-database-ready requires --product-build-report and --expected-voices')
    if args.retakes and not args.product_build_report:parser.error('--retakes requires --product-build-report')
    if args.process_audio and not (args.product_build_report and args.capture_build_report):parser.error('--process-audio requires product and capture build reports')
    if args.note_time_range and not args.product_build_report:parser.error('--note-time-range requires --product-build-report')
    if args.ref_time_range and not args.product_build_report:parser.error('--ref-time-range requires --product-build-report')
    if args.group_clone and not args.product_build_report:parser.error('--group-clone requires --product-build-report')
    if args.ref_clone and not args.product_build_report:parser.error('--ref-clone requires --product-build-report')
    if args.track_clone and not args.product_build_report:parser.error('--track-clone requires --product-build-report')
    if args.ref_target and not args.product_build_report:parser.error('--ref-target requires --product-build-report')
    if args.point_clone and not args.product_build_report:parser.error('--point-clone requires --product-build-report')
    if args.curve_clone and not args.product_build_report:parser.error('--curve-clone requires --product-build-report')
    if args.arrangement_selection and not args.product_build_report:parser.error('--arrangement-selection requires --product-build-report')
    if (args.selection_callbacks or args.clear_callbacks) and not args.product_build_report:parser.error('--selection-callbacks/--clear-callbacks requires --product-build-report')
    if args.retake_read_control and not args.retakes:parser.error('--retake-read-control requires --retakes')
    if args.expect_rpc_defects and not args.rpc_followup:parser.error('--expect-rpc-defects requires --rpc-followup')
    if args.installed_f0_name and (not args.computed_pitch or not args.inventory_live):
        parser.error('--installed-f0-name requires --computed-pitch and --inventory-live')
    if args.voice_properties and not args.installed_singers:parser.error('--voice-properties requires --installed-singers')
    if args.callback_diagnostics and not args.structured_bridge:parser.error('--callback-diagnostics requires --structured-bridge')
    if args.installed_singers and not (args.expected_voices and args.inventory_live):
        parser.error('--installed-singers requires --expected-voices and --inventory-live')
    if args.expect_nested_errors and not args.nested_bindings:parser.error('--expect-nested-errors requires --nested-bindings')
    if args.expect_catalogue_errors and not args.catalogue_reads:parser.error('--expect-catalogue-errors requires --catalogue-reads')
    if args.expect_math_mismatch and not args.math:parser.error('--expect-math-mismatch requires --math')
    if args.thunk_errors and not args.note_rpc:parser.error('--thunk-errors requires --note-rpc')
    if args.diag_chain and not args.batch_notes:parser.error('--diag-chain requires --batch-notes')
    if args.expect_onset_rejection and not args.note_onset_signed:parser.error('--expect-onset-rejection requires --note-onset-signed')
    if args.expect_pitch_rejection and not args.note_pitch_conversion:parser.error('--expect-pitch-rejection requires --note-pitch-conversion')
    out = args.out.resolve()
    assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    report = {'status': 'incomplete', 'restored': False, 'pending_remote_completion': False,
              'calls': [], 'steps': [], 'checks': [], 'inputs': [],
              'limits': ['One attached sample curve; clone CRUD evidence is reused separately.',
                         'C zero-based point index; RPC signed blick bounds are half-open.',
                         'No arbitrary stale handles, concurrent access, OOM or visual repaint proof.']}
    process = None
    handles = []
    baseline = None
    needs_restore = False

    def save():
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    def check(label, value):
        report['checks'].append({'label': label, 'passed': bool(value)})
        save()
        if not value:
            raise AssertionError(label)

    def same(label, actual, expected):
        if actual != expected:
            report['difference'] = {'label': label, 'actual': actual, 'expected': expected}
        check(label, actual == expected)

    def retain(path):
        report['inputs'].append({'path': str(Path(path).resolve()), 'sha256': sha(path)})
        return load(path)

    def rpc(method, params=None, error=None, escape_name=False, escape_key=None):
        same('held process alive', process.state(), (True, None))
        request = {'jsonrpc': '2.0', 'id': len(report['calls']) + 1, 'method': method, 'params': params or {}}
        row = {'request': request}
        report['calls'].append(row)
        save()
        # A timed-out mutation is left pending; never retry/reload over it.
        report['pending_remote_completion'] = True
        save()
        connection = http.client.HTTPConnection('127.0.0.1', 28765, timeout=60 if method == 'ui.open_project' else 8)
        try:
            wire = json.dumps(request)
            if escape_name or escape_key:
                key = 'name' if escape_name else escape_key
                name = params[key]; units = name.encode('utf-16-be')
                escaped = '"' + ''.join('\\u%04x' % int.from_bytes(units[i:i+2], 'big') for i in range(0, len(units), 2)) + '"'
                original_name = json.dumps(key) + ': ' + json.dumps(name)
                same('unique encoded binding name', wire.count(original_name), 1)
                wire = wire.replace(original_name, json.dumps(key) + ': ' + escaped, 1)
                same('escaped request meaning', json.loads(wire), request)
                row['wire_json'] = wire
                save()
            connection.request('POST', '/', wire.encode('utf-8'), {'Content-Type': 'application/json'})
            response = connection.getresponse()
            body = response.read(262145)
            row.update(http_status=response.status, response=body.decode('utf-8'))
            frame = json.loads(body)
            check('RPC envelope', response.status == 200 and len(body) <= 262144 and frame.get('id') == request['id'])
            report['pending_remote_completion'] = False
            same('RPC error contract', frame.get('error', {}).get('code'), error)
            return frame['error'] if error is not None else frame['result']
        finally:
            connection.close()
            save()

    def finish():
        if rpc('session.status')['active']:
            same('finish notifications', rpc('session.finish')['ok'], True)

    def native(label, action='read', query=None, wanted=0, f0=None, timeaxis=None, explicit=False,
               voice_write=None, database_write=None, note_write=None, nested_expected=None,structured=None,preserve_session=False,fixture_override=None):
        same('native listener identity', snapshot(), owner['after'])
        if not preserve_session:finish()
        path = out / (label + '-request.json')
        target = out / (label + '-native.json')
        request = {'action': action, 'argument': 'project', 'index': 0, 'extended': True,
                   'voiceState': True, 'localDatabase': True, 'expectedPath': str(fixture_override or fixture_path),
                   'automationWrite': query or base_query, 'ranges': gate['ranges'], 'output': str(target)}
        if structured is not None:request.update(structured)
        if args.curve_wire or args.point_clone or args.curve_clone:request['pitchControlsRead']=True
        if args.retakes:request['retakesRead']=True
        if args.process_audio:request['playbackRead']=True
        if args.ref_time_range:request['refRangesRead']=True
        if args.group_clone:request['libraryRead']=True
        if args.ref_clone or args.track_clone or args.ref_target:request.update(libraryRead=True,refRangesRead=True)
        if f0 is not None:
            request['f0'] = f0
        if timeaxis is not None:
            request['timeaxis'] = timeaxis
        if voice_write is not None: request['voiceWrite'] = voice_write
        if database_write is not None: request['databaseWrite'] = database_write
        if note_write is not None: request['noteWrite'] = note_write
        request['explicit'] = explicit
        if args.f0_readiness:
            request['inventoryHeaderOnly'] = True
        if args.installed_singers and not args.inventory_observe:request['installedSingers']=True
        if args.inventory_observe:request['inventoryHeaderOnly']=True
        if nested_expected is not None:request['nestedExpected']=nested_expected
        if action=='nested-oracle':request['nestedOutput']=(out/'official-lua.txt').as_posix()
        if action=='write-oracle':request['writeOutput']=(out/(label+'-official.txt')).as_posix()
        if action=='catalogue-oracle':request['catalogueOutput']=(out/'official-lua.txt').as_posix()
        path.write_text(json.dumps(request) + '\n', encoding='utf-8')
        row = {'label': label, 'request': str(path), 'request_sha256': sha(path)}
        if args.ref_clone or args.track_clone or args.ref_target or args.point_clone or args.curve_clone or args.arrangement_selection or args.installed_database_ready or (args.selection_callbacks or args.clear_callbacks):row['rpc_cursor']=len(report['calls'])
        report['steps'].append(row)
        report['pending_remote_completion'] = True
        save()
        run = subprocess.run([str(helpers / 'probe_track_removal_native.exe'), str(report['pid']),
                              str(process.path), str(report['creation_filetime']),
                              str(helpers / 'probe_track_removal_native.dll'), str(path)],
                             capture_output=True, text=True, encoding='utf-8', timeout=110)
        row.update(driver_exit=run.returncode, driver_stdout=run.stdout, driver_stderr=run.stderr)
        terminal = 'run terminal ' in run.stdout and run.stdout.endswith('unload terminal 1\n')
        if terminal:
            report['pending_remote_completion'] = False
        check(label + ' terminal run/unload', run.returncode == 0 and terminal and 'run terminal 0\n' in run.stdout)
        value = load(target)
        row.update(output=str(target), output_sha256=sha(target))
        same(label + ' statuses', [value[k] for k in ('setupStatus', 'status', 'cleanupStatus')], [0, wanted, 0])
        check(label + ' GUI', value['snapshotValid'] and value['pid'] == report['pid']
              and value['guiBefore'] == value['guiAfter'] != value['worker'])
        same(label + ' loaded ABI bytes', [x['actualHex'] for x in value['loadedByteChecks']], [x['hex'] for x in gate['ranges']])
        check(label + ' bytes match', all(x['match'] for x in value['loadedByteChecks']))
        if not preserve_session:finish()
        if args.track_clone:value['rpc_cursor_after']=len(report['calls'])
        return value

    def points(label, state, expected):
        same(label + ' other model content', state['tracks'], baseline['tracks'])
        same(label + ' target type', state['automation']['type'], 'mouthOpening')
        same(label + ' actual C points', state['automation']['points'], expected)

    def axis_state(label, state, expected):
        same(label + ' other model content', state['tracks'], baseline['tracks'])
        same(label + ' actual C TimeAxis', state['timeaxis'], expected)

    def bridge(method, handle=None, values=None, error=None):
        params = {'method': method, 'args': values or []}
        if handle is not None:
            params['handle'] = handle
        return rpc('bridge.call', params, error)

    def obj(method, handle=None, values=None):
        token = bridge(method, handle, values)['__handle__']
        handles.append(token)
        return token

    def restore_lifetime_fixture(prefix, normalize=None, projector=file_projection):
        nonlocal needs_restore
        for token in reversed(handles):
            same('free '+prefix+' owner',rpc('bridge.free',{'handle':token}),{'freed':True})
        handles.clear(); finish()
        rpc('ui.open_project',{'path':str(fixture_path)})
        final = native(prefix+'-final')['after']; projector(final,fixture,check)
        initial_content = normalize(baseline) if normalize else baseline
        final_content = normalize(final) if normalize else final
        for key in ('tracks','timeaxis','current'):
            same('restored '+prefix+' '+key,final_content[key],initial_content[key])
        if args.group_clone or args.ref_clone or args.track_clone or args.ref_target:same('restored '+prefix+' complete library',final_content['library'],initial_content['library'])
        same('clean '+prefix+' history',[final['history'][key] for key in ('count','cursor','stampMismatch')],[0,0,False])
        needs_restore = False
        for path in (fixture_path,Path(owner['fixture']['source'])):
            same(prefix+' source/copy bytes',sha(path),owner['fixture']['sha256'])
        same('bounded '+prefix+' survival',process.state(10000),(True,None))
        return final

    try:
        report['sources'] = {path: sha(ROOT / path) for path in (
            'sdk/backend/live/sv_live.c', 'sdk/backend/live/sv_internal.h',
            'sdk/backend/live/sv_automation.c', 'sdk/core/sv_f0_contract.h',
            'sdk/include/sv_sdk.h', 'sdk/backend/live/sv_track.c',
            'sdk/backend/live/sv_access.c', 'sdk/backend/live/sv_scalar_setters.cpp', 'sdk/backend/live/sv_thunk.c',
            'sdk/backend/live/sv_layout.h', 'sdk/core/sv_rpc_scalar.c','sdk/core/sv_note_contract.h',
            'sdk/backend/live/sv_voice.c', 'sdk/core/sv_voice_contract.h',
            'sdk/backend/live/sv_rpc_legacy.c', 'tools/probe_sdk_product.py')}
        owner = retain(args.owned_report)
        check('owned detached deployment', owner['status'] == 'deployed_and_open_readback_passed'
              and owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        same('current listener', snapshot(), owner['after'])
        process = Process(owner['new_pid'])
        report.update(pid=owner['new_pid'], identity=owner['after'], creation_filetime=filetime(process))
        for path in (ROOT / 'adapter/dwmapi.dll', process.path.with_name('dwmapi.dll')):
            same('deployed DLL hash', sha(path), owner['installed_after_sha256'])
        fixture_path = Path(owner['fixture']['copy'])
        fixture = retain(fixture_path)
        for path in (fixture_path, Path(owner['fixture']['source'])):
            same('fixture bytes', sha(path), owner['fixture']['sha256'])
        same('loaded project', str(Path(rpc('sv_get_project_info')['fileName']).resolve()), str(fixture_path.resolve()))
        helpers = args.helpers.resolve()
        build = retain(helpers / 'report.json')
        same('built helper', build['status'], 'passed')
        for row in build['sources'] + build['outputs']:
            same('helper bytes', sha(row.get('snapshot', row['path'])), row['sha256'])
        gate = {'ranges': []}
        if not (args.timeaxis_final or args.track_creation or args.reference_offsets or args.voice_bindings or args.database_rpc or args.voice_rpc or args.batch_notes or args.note_rpc or args.math or args.initialization or args.rpc_dispatch or args.null_result or args.note_onset_signed or args.note_pitch_conversion or args.legacy_wrapper or args.admission_roots or args.installed_singers or args.nested_bindings or args.catalogue_reads or args.write_scenarios or args.native_cores or args.structured_bridge or args.rpc_followup or args.owner_publication or args.product_controls or args.scalar_boundaries or args.rpc_session_cleanup or args.installed_database or args.installed_database_ready or args.note_weak_lifetime or args.track_weak_lifetime or args.mixed_session or args.callback_lifetime or args.structured_writes or args.curve_wire or args.retakes or args.process_audio or args.note_time_range or args.ref_time_range or args.group_clone or args.ref_clone or args.track_clone or args.ref_target or args.point_clone or args.curve_clone or args.arrangement_selection or (args.selection_callbacks or args.clear_callbacks)):
            gate = retain(ROOT / 'captures/revalidation-20261018/automation-clone-crud-v1/static-replay-v3/report.json')
            same('static gate', gate['status'], 'passed_automation_clone_crud_static')
            for row in gate['inputs']:
                same('retained ABI gate', sha(row['path']), row['sha256'])
        if args.track_creation:
            image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
            previous = retain(ROOT / 'captures/revalidation-20261018/object-creation-v1/c-live-v4/report.json')
            for key in ('factory', 'body', 'trackCtor', 'defaultRefCtor', 'handleCtor', 'handleDtor',
                        'trackDtor', 'addTrackBody', 'addTrackCore'):
                item = previous['static_evidence'][key]
                body = retain(Path(item['path']))
                same('retained Track ABI ' + key, sha(item['path']), item['sha256'])
                address, end = int(body['va'], 16), int(body['end_va'], 16)
                same('complete Track original bytes ' + key, body['bytes_hex'], image[address - 0x140000000:end - 0x140000000].hex())
                gate['ranges'].append({'label': key, 'address': address, 'hex': body['bytes_hex']})
        if args.timeaxis_final or args.reference_offsets or args.rpc_followup:
            image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
            directories = ('revalidation-20261019/ref-offsets/static',) if args.reference_offsets else (
                'revalidation-20261019/timeaxis-final/static', 'revalidation-20261018/timeaxis-crud-v1/static-v1')
            if args.rpc_followup:directories=('revalidation-20261018/timeaxis-crud-v1/static-v1',)
            for directory in directories:
                static_path = ROOT / 'captures' / directory
                static = retain(static_path / 'index.json')
                check('TimeAxis static bytes', all(x['bytes_equal_flat_rva'] for x in static['functions']))
                for item in static['functions']:
                    body = retain(static_path / (item['label'] + '.json'))
                    address, end = int(body['va'], 16), int(body['end_va'], 16)
                    same('complete static function bytes', body['bytes_hex'], image[address - 0x140000000:end - 0x140000000].hex())
                    if not any(x['address'] == int(body['va'], 16) for x in gate['ranges']):
                        gate['ranges'].append({'label': body['label'], 'address': int(body['va'], 16), 'hex': body['bytes_hex']})
                for table in static['tables']:
                    address, body = int(table['va'], 16), table['bytes_hex']
                    same('static closure table bytes', body, image[address - 0x140000000:address - 0x140000000 + len(body) // 2].hex())
                    gate['ranges'].append({'label': 'table-' + table['va'], 'address': address, 'hex': body})
        if args.computed_pitch or args.f0_readiness:
            gate = copy.deepcopy(gate)
            # The transport accepts at most64 byte ranges. Use this path's
            # addressed functions; clone mutation gates belong to the separate
            # completed Automation acceptance and are not this sampler's ABI.
            gate['ranges'] = []
            static_path = ROOT / 'captures/revalidation-20261019/computed-pitch/static'
            static = retain(static_path / 'index.json')
            check('computed pitch static bytes', all(x['bytes_equal_flat_rva'] for x in static['functions']))
            for item in static['functions']:
                body = retain(static_path / (item['label'] + '.json'))
                if not any(x['address'] == int(body['va'], 16) for x in gate['ranges']):
                    gate['ranges'].append({'label': body['label'], 'address': int(body['va'], 16), 'hex': body['bytes_hex']})
            if args.f0_readiness:
                static_path = ROOT / 'captures/revalidation-20261019/computed-pitch/readiness-static'
                static = retain(static_path / 'index.json')
                image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
                bodies = [static_path / (item['label'] + '.json') for item in static['functions']]
                bodies.append(ROOT / 'captures/revalidation-20261019/computed-pitch/scheduler-context-static/schedulerRun.json')
                bodies.extend(ROOT / 'captures/revalidation-20261018/voice-inventory-v1/manager-static-v1' / (name + '.json')
                              for name in ('descriptorLookup', 'lookupByNameVersion', 'managerCtor'))
                for path in bodies:
                    body = retain(path)
                    address, end = int(body['va'], 16), int(body['end_va'], 16)
                    same('readiness static original bytes', body['bytes_hex'], image[address - 0x140000000:end - 0x140000000].hex())
                    if not any(x['address'] == address for x in gate['ranges']):
                        gate['ranges'].append({'label': 'readiness-' + body['label'], 'address': address, 'hex': body['bytes_hex']})
        if args.voice_bindings or args.database_rpc or args.voice_rpc or args.installed_f0_name or args.rpc_followup or args.owner_publication:
            proof = retain(ROOT/'captures/revalidation-20261019/voice-current/ida-gate.json')
            same('Voice/DB complete IDA functions', proof['status'], 'complete_original_functions_match_authoritative_IDA')
            image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            for item in proof['ranges']:
                if args.rpc_followup and item['label'] not in ('databaseSetter','descriptorEqual','descriptorAssign','descriptorCopy','databaseActionUndo','databaseActionPerform','actionPerformBridge','resolvedDescriptor','releaseDescriptor','utf8_ctor','string_release'):continue
                address = item['address']-0x140000000
                same('Voice/DB original bytes', item['hex'], image[address:address+len(item['hex'])//2].hex())
                gate['ranges'].append(item)
        if args.math:
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            for directory in ('static','static-corrected'):
                static_path=ROOT/'captures/revalidation-20261019/math'/directory
                static=retain(static_path/'index.json')
                for item in static['functions']:
                    body=retain(static_path/(item['label']+'.json'));a,b=int(body['va'],16),int(body['end_va'],16)
                    same('original math whole function',body['bytes_hex'],image[a-0x140000000:b-0x140000000].hex())
                    gate['ranges'].append(dict(label=body['label'],address=a,hex=body['bytes_hex']))
                for table in static['tables']:
                    gate['ranges'].append(dict(label='table-'+table['va'],address=int(table['va'],16),hex=table['bytes_hex']))
        base_query = {'track': 6, 'ref': 1, 'type': 'mouthOpening', 'operation': 'remove', 'index': 1}
        if args.retakes or ((args.curve_wire or args.process_audio or args.note_time_range or args.ref_time_range or args.group_clone or args.ref_clone or args.track_clone or args.ref_target or args.point_clone or args.curve_clone or args.arrangement_selection or args.installed_database_ready or (args.selection_callbacks or args.clear_callbacks)) and args.product_build_report):
            product_build = retain(args.product_build_report)
            report['diagnostic_layout'] = diagnostic_layout_proof(
                args.product_build_report, product_build, build, out, check, same)
        if args.clear_callbacks:
            from exercise_clear_callbacks import exercise, semantic, fixture_projection
            for source in ('tools/exercise_clear_callbacks.py','tools/exercise_arrangement_selection.py',
                           'tools/probe_factory_arities.py','tools/probe_track_retention.py'):
                (out/Path(source).name).write_bytes((ROOT/source).read_bytes())
                report['sources'][source]=sha(ROOT/source)
            check('Clear callback helper features',{'selection-callbacks-read','timeaxis'} <= set(build['features']))
            for row in build['sources']:
                same('Clear callback applicable helper source '+row['path'],sha(ROOT/row['path']),row['sha256'])
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            directory=ROOT/'captures/revalidation-20261020/clear-callback/static-v1'
            static=retain(directory/'index.json')
            retain(directory/'checkpoint.json');retain(directory/'root-review.json')
            for body in [retain(directory/(row['label']+'.json')) for row in static['functions']]+[
                    retain(ROOT/row['path']) for row in static['reused_evidence']]:
                address,end=int(body['va'],16),int(body['end_va'],16)
                same('Clear callback complete original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=body['label'],address=address,hex=body['bytes_hex']))
            for row in static['reused_evidence']:
                same('Clear callback frozen reused function',sha(ROOT/row['path']),row['sha256'])
            tables=list(static['tables'])
            for row in static['reused_table_evidence']:
                same('Clear callback frozen reused table source',sha(ROOT/row['path']),row['file_sha256'])
                source=retain(ROOT/row['path'])
                table=next(item for item in source['tables'] if int(item['va'],16)==int(row['va'],16))
                same('Clear callback reused table exact bytes hash',hashlib.sha256(bytes.fromhex(table['bytes_hex'])).hexdigest(),row['sha256'])
                tables.append(table)
            for table in tables:
                address=int(table['va'],16);raw=table['bytes_hex']
                same('Clear callback original table prefix',raw,image[address-0x140000000:address-0x140000000+len(bytes.fromhex(raw))].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=table['label'],address=address,hex=raw))
            for row in static['shared_closed_evidence']:
                same('Clear callback applicable closed domain evidence',sha(ROOT/row['path']),row['sha256'])
                retain(ROOT/row['path'])
            same('Clear callback exact bounded loaded gates',len(gate['ranges']),54)
            baseline=native('clear-callbacks-initial')['after']
            fixture_projection(baseline,fixture,check);needs_restore=True
            report['limits']=['One clear listener receives groups only after clean clearGroups; a selection listener witnesses completed AsyncUpdater select dispatch before the clear empty poll. Initial selection empty and MainEditor context non-null. No finish/fresh lifetime matrix, pending edit commit, arbitrary returns, project reload or undo claim.']
            report['clear_callback_restoration']={'restored':True}
            report['clear_callbacks']=exercise(bridge,obj,native,rpc,same,check,handles,baseline,
                lambda:report['pending_remote_completion'],report['clear_callback_restoration'])
            for token in reversed(handles):
                same('Clear callback final release owner',rpc('bridge.free',{'handle':token}),{'freed':True})
            handles.clear();finish()
            final=native('clear-callbacks-final')['after'];fixture_projection(final,fixture,check)
            same('Clear callback final complete model/history/context',semantic(final),semantic(baseline))
            for path in (fixture_path,Path(owner['fixture']['source'])):
                same('Clear callback unchanged source/copy bytes',sha(path),owner['fixture']['sha256'])
            same('Clear callback bounded host survival',process.state(10000),(True,None))
            needs_restore=False
            report.update(status='passed_clear_callbacks',restored=True)
            return
        if args.selection_callbacks:
            from exercise_selection_callbacks import exercise, semantic, fixture_projection
            for source in ('tools/exercise_selection_callbacks.py','tools/exercise_arrangement_selection.py',
                           'tools/probe_factory_arities.py','tools/probe_track_retention.py'):
                (out/Path(source).name).write_bytes((ROOT/source).read_bytes())
                report['sources'][source]=sha(ROOT/source)
            check('Selection callback helper features',{'selection-callbacks-read','timeaxis'} <= set(build['features']))
            for row in build['sources']:
                same('Selection callback applicable helper source '+row['path'],sha(ROOT/row['path']),row['sha256'])
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            directory=ROOT/'captures/revalidation-20261020/selection-callback/static-v1'
            static=retain(directory/'index.json')
            retain(directory/'checkpoint.json');retain(directory/'root-review.json')
            for body in [retain(directory/(row['label']+'.json')) for row in static['functions']]+[
                    retain(ROOT/row['path']) for row in static['reused_evidence']]:
                address,end=int(body['va'],16),int(body['end_va'],16)
                same('Selection callback complete original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=body['label'],address=address,hex=body['bytes_hex']))
            for row in static['reused_evidence']:
                same('Selection callback frozen reused function',sha(ROOT/row['path']),row['sha256'])
            for table in static['tables']:
                address=int(table['va'],16);raw=table['bytes_hex']
                same('Selection callback original table prefix',raw,image[address-0x140000000:address-0x140000000+len(bytes.fromhex(raw))].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=table['label'],address=address,hex=raw))
            for row in static['shared_closed_evidence']:
                same('Selection callback applicable closed domain evidence',sha(ROOT/row['path']),row['sha256'])
                retain(ROOT/row['path'])
            same('Selection callback exact bounded loaded gates',len(gate['ranges']),42)
            baseline=native('selection-callbacks-initial')['after']
            fixture_projection(baseline,fixture,check);needs_restore=True
            report['limits']=['One Arrangement listener and one fresh listener receive actual group/true selection events. Native registry reads distinguish retained finish registrations from genuine C end removal. Initial selection empty and MainEditor context non-null; no clear callback, duplicate-registration runtime, arbitrary returns, concurrent lifetime or project reload claim.']
            report['selection_callback_restoration']={'restored':True}
            report['selection_callbacks']=exercise(bridge,obj,native,rpc,same,check,handles,baseline,
                lambda:report['pending_remote_completion'],report['selection_callback_restoration'])
            for token in reversed(handles):
                same('Selection callback final release owner',rpc('bridge.free',{'handle':token}),{'freed':True})
            handles.clear();finish()
            final=native('selection-callbacks-final')['after'];fixture_projection(final,fixture,check)
            same('Selection callback final complete model/history/context',semantic(final),semantic(baseline))
            for path in (fixture_path,Path(owner['fixture']['source'])):
                same('Selection callback unchanged source/copy bytes',sha(path),owner['fixture']['sha256'])
            same('Selection callback bounded host survival',process.state(10000),(True,None))
            needs_restore=False
            report.update(status='passed_selection_callbacks',restored=True)
            return
        if args.arrangement_selection:
            from exercise_arrangement_selection import exercise, semantic, fixture_projection
            for source in ('tools/exercise_arrangement_selection.py','tools/probe_factory_arities.py',
                           'tools/probe_track_retention.py'):
                (out/Path(source).name).write_bytes((ROOT/source).read_bytes())
                report['sources'][source]=sha(ROOT/source)
            check('Arrangement selection TimeAxis helper feature', 'timeaxis' in build['features'])
            for row in build['sources']:
                same('Arrangement selection applicable current helper source '+row['path'],sha(ROOT/row['path']),row['sha256'])
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            directory=ROOT/'captures/revalidation-20261020/arrangement-selection/static-v1'
            static=retain(directory/'index.json')
            for item in static['functions']:
                body=retain(directory/(item['label']+'.json'))
                address,end=int(body['va'],16),int(body['end_va'],16)
                same('Arrangement selection complete original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=item['label'],address=address,hex=body['bytes_hex']))
            for item in static['reused_evidence']:
                path=ROOT/item['path']
                same('Arrangement selection retained reused source',sha(path),item['sha256'])
                body=retain(path);address,end=int(body['va'],16),int(body['end_va'],16)
                same('Arrangement selection complete reused original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=path.stem,address=address,hex=body['bytes_hex']))
            tables=list(static['tables'])
            for item in static['reused_table_evidence']:
                path=ROOT/item['path'];same('Arrangement selection reused table source',sha(path),item['file_sha256'])
                source=retain(path);address=int(item['va'],16)
                table=next(row for row in source['tables'] if int(row['va'],16)==address)
                same('Arrangement selection reused table span',len(bytes.fromhex(table['bytes_hex'])),item['size'])
                tables.append(dict(label='table-'+item['va'],va=item['va'],bytes_hex=table['bytes_hex']))
            for table in tables:
                address=int(table['va'],16);raw=table['bytes_hex']
                same('Arrangement selection original bounded table',raw,image[address-0x140000000:address-0x140000000+len(bytes.fromhex(raw))].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=table['label'],address=address,hex=raw))
            check('bounded Arrangement selection gates',0<len(gate['ranges'])<=64)
            initial=native('arrangement-selection-initial');baseline=initial['after']
            fixture_projection(initial['before'],fixture,check);fixture_projection(baseline,fixture,check)
            same('Arrangement initial capture read-only',semantic(initial['before']),semantic(baseline))
            needs_restore=True
            report['limits']=['Two vocal extra Refs are selected across Tracks in the Arrangement selection, independently of MainEditor note selection. Clean clear/unselect false results mean no pending Ref was committed. Original selection and nullable MainEditor context are restored without project reload; no undo transaction, callback or unfinished-edit commit claim.']
            report['arrangement_restoration']={'restored':True}
            report['arrangement_selection']=exercise(bridge,obj,native,rpc,same,check,handles,baseline,
                                                     lambda:report['pending_remote_completion'],
                                                     report['arrangement_restoration'])
            for token in reversed(handles):
                same('Arrangement release final owner',rpc('bridge.free',{'handle':token}),{'freed':True})
            handles.clear();finish()
            final=native('arrangement-selection-final')['after']
            fixture_projection(final,fixture,check)
            same('Arrangement final complete raw model/history/context',semantic(final),semantic(baseline))
            same('Arrangement final clean history',[final['history'][key] for key in ('count','cursor','stampMismatch')],[0,0,False])
            for path in (fixture_path,Path(owner['fixture']['source'])):
                same('Arrangement unchanged source/copy bytes',sha(path),owner['fixture']['sha256'])
            same('Arrangement bounded host survival',process.state(10000),(True,None))
            needs_restore=False
            report.update(status='passed_arrangement_selection',restored=True)
            return
        if args.curve_clone:
            from exercise_curve_clone import exercise, semantic, fixture_projection
            for source in ('tools/exercise_curve_clone.py','tools/probe_factory_arities.py',
                           'tools/probe_pitch_control_collections.py','tools/probe_track_retention.py'):
                (out/Path(source).name).write_bytes((ROOT/source).read_bytes())
                report['sources'][source]=sha(ROOT/source)
            check('Curve clone complete helper features', {'timeaxis','pitch-controls-read'} <= set(build['features']))
            for row in build['sources']:
                same('Curve clone applicable current helper source '+row['path'],sha(ROOT/row['path']),row['sha256'])
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            directory=ROOT/'captures/revalidation-20261020/curve-clone/static-v1'
            static=retain(directory/'index.json')
            for item in static['shared_closed_evidence']:
                path=ROOT/item['path'];same('Curve clone shared closed evidence hash',sha(path),item['sha256'])
                shared=retain(path)
                same('Curve clone shared evidence recorded status',shared.get('status'),item['status'])
                if item['status'] is not None:
                    check('Curve clone shared accepted scenario',shared['status'] in (
                        'passed_point_clone','passed_point_clone_raw_evidence_replay',
                        'passed_curve_wire','passed_curve_wire_raw_evidence_replay'))
                if item['status'] in ('passed_point_clone','passed_curve_wire'):
                    check('Curve clone shared scenario cleanup',shared['restored'] and not shared['pending_remote_completion'])
                    same('Curve clone shared product header baseline',shared['diagnostic_layout']['baseline_sha256'],report['diagnostic_layout']['baseline_sha256'])
                    for source,digest in shared['sources'].items():
                        if source.startswith(('sdk/','adapter/')) and source!='sdk/backend/live/sv_layout.h':
                            same('Curve clone applicable shared product '+source,sha(ROOT/source),digest)
            for item in static['functions']:
                body=retain(directory/(item['label']+'.json'))
                address,end=int(body['va'],16),int(body['end_va'],16)
                same('Curve clone complete original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=item['label'],address=address,hex=body['bytes_hex']))
            for item in static['reused_evidence']:
                path=ROOT/item['path']
                same('Curve clone retained reused source',sha(path),item['sha256'])
                body=retain(path);address,end=int(body['va'],16),int(body['end_va'],16)
                same('Curve clone complete reused original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=path.stem,address=address,hex=body['bytes_hex']))
            for name in ('NoteGroup_getNumPitchControls','NoteGroup_getPitchControl',
                         'PitchControlCurve_getPosition','PitchControlCurve_getPitch','PitchControlCurve_getPoints'):
                for suffix in ('','_closure'):
                    body=retain(ROOT/'captures/revalidation-20261018/pitch-controls-v1/static-v2/functions'/(name+suffix+'.json'))
                    address,end=int(body['va'],16),int(body['end_va'],16)
                    same('Curve clone official reader whole bytes',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                    if not any(row['address']==address for row in gate['ranges']):
                        gate['ranges'].append(dict(label=name+suffix,address=address,hex=body['bytes_hex']))
            tables=list(static['tables'])
            for item in static['reused_table_evidence']:
                path=ROOT/item['path'];same('Curve clone reused table source',sha(path),item['file_sha256'])
                source=retain(path);address=int(item['va'],16)
                table=next(row for row in source['tables'] if int(row['va'],16)==address)
                same('Curve clone reused table span',len(bytes.fromhex(table['bytes_hex'])),item['size'])
                tables.append(dict(label='table-'+item['va'],va=item['va'],bytes_hex=table['bytes_hex']))
            for table in tables:
                address=int(table['va'],16);raw=table['bytes_hex']
                same('Curve clone original bounded table',raw,image[address-0x140000000:address-0x140000000+len(bytes.fromhex(raw))].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=table['label'],address=address,hex=raw))
            check('bounded Curve clone gates',0<len(gate['ranges'])<=64)
            initial=native('curve-clone-initial');baseline=initial['after']
            fixture_projection(initial['before'],fixture,check);fixture_projection(baseline,fixture,check)
            same('Curve clone initial capture read-only',semantic(initial['before']),semantic(baseline))
            needs_restore=True
            report['limits']=['One saved 208-pair Curve is cloned into one empty library Group and only its copy is changed to three saved pairs. Both Groups have one sample Ref. Native snapshots retain full original Point/Curve fields and owned Curve arrays; bridge getPoints is used only for three-pair results. Shared attached-owner rejection and nested input negatives retain prior accepted evidence. No ID/tree reader, arbitrary topology or audio claim.']
            report['curve_clone']=exercise(bridge,obj,native,rpc,same,check,handles,baseline)
            restore_lifetime_fixture('curve-clone',semantic,fixture_projection)
            report.update(status='passed_curve_clone',restored=True)
            return
        if args.point_clone:
            from exercise_point_clone import exercise, semantic, fixture_projection
            for source in ('tools/exercise_point_clone.py','tools/probe_factory_arities.py',
                           'tools/probe_pitch_control_collections.py','tools/probe_track_retention.py'):
                (out/Path(source).name).write_bytes((ROOT/source).read_bytes())
                report['sources'][source]=sha(ROOT/source)
            check('Point clone complete helper features', {'timeaxis','pitch-controls-read'} <= set(build['features']))
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            directory=ROOT/'captures/revalidation-20261020/point-clone/static-v1'
            static=retain(directory/'index.json')
            for item in static['functions']:
                body=retain(directory/(item['label']+'.json'))
                address,end=int(body['va'],16),int(body['end_va'],16)
                same('Point clone complete original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=item['label'],address=address,hex=body['bytes_hex']))
            for item in static['reused_evidence']:
                path=ROOT/item['path']
                same('Point clone retained reused source',sha(path),item['sha256'])
                body=retain(path);address,end=int(body['va'],16),int(body['end_va'],16)
                same('Point clone complete reused original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=path.stem,address=address,hex=body['bytes_hex']))
            for name in ('NoteGroup_getNumPitchControls','NoteGroup_getPitchControl',
                         'PitchControlPoint_getPosition','PitchControlPoint_getPitch','PitchControlCurve_getPoints'):
                for suffix in ('','_closure'):
                    body=retain(ROOT/'captures/revalidation-20261018/pitch-controls-v1/static-v2/functions'/(name+suffix+'.json'))
                    address,end=int(body['va'],16),int(body['end_va'],16)
                    same('Point clone official reader whole bytes',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                    if not any(row['address']==address for row in gate['ranges']):
                        gate['ranges'].append(dict(label=name+suffix,address=address,hex=body['bytes_hex']))
            tables=list(static['tables'])
            for item in static['reused_table_evidence']:
                path=ROOT/item['path'];same('Point clone reused table source',sha(path),item['file_sha256'])
                source=retain(path);address=int(item['va'],16)
                table=next(row for row in source['tables'] if int(row['va'],16)==address)
                same('Point clone reused table span',len(bytes.fromhex(table['bytes_hex'])),item['size'])
                tables.append(dict(label='table-'+item['va'],va=item['va'],bytes_hex=table['bytes_hex']))
            for table in tables:
                address=int(table['va'],16);raw=table['bytes_hex']
                same('Point clone original bounded table',raw,image[address-0x140000000:address-0x140000000+len(bytes.fromhex(raw))].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=table['label'],address=address,hex=raw))
            check('bounded Point clone gates',0<len(gate['ranges'])<=64)
            initial=native('point-clone-initial');baseline=initial['after']
            fixture_projection(initial['before'],fixture,check);fixture_projection(baseline,fixture,check)
            same('Point clone initial capture read-only',semantic(initial['before']),semantic(baseline))
            needs_restore=True
            report['limits']=['One attached Point is cloned into one empty library Group and edited independently in two transactions. Both Groups have one sample Ref; all saved Point/Curve fields and existing raw Control identities remain intact. Redo may reuse an address; internal IDs are static evidence only. Session finish is not treated as environment destruction. No arbitrary control topology or audio claim.']
            report['point_clone']=exercise(bridge,obj,native,rpc,same,check,handles,baseline)
            restore_lifetime_fixture('point-clone',semantic,fixture_projection)
            report.update(status='passed_point_clone',restored=True)
            return
        if args.ref_target:
            from exercise_ref_target import exercise, semantic, fixture_projection
            for source in ('tools/exercise_ref_target.py','tools/probe_factory_arities.py',
                           'tools/probe_voice_state.py','tools/probe_track_retention.py'):
                (out/Path(source).name).write_bytes((ROOT/source).read_bytes())
                report['sources'][source]=sha(ROOT/source)
            check('Ref target complete helper features', {'timeaxis','library-read','ref-ranges-read'} <= set(build['features']))
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            directory=ROOT/'captures/revalidation-20261020/ref-target/static-v1'
            static=retain(directory/'index.json')
            for item in static['functions']:
                body=retain(directory/(item['label']+'.json'))
                address,end=int(body['va'],16),int(body['end_va'],16)
                same('Ref target complete original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=item['label'],address=address,hex=body['bytes_hex']))
            for item in static['reused_evidence']:
                path=ROOT/item['path']
                same('Ref target retained reused source',sha(path),item['sha256'])
                body=retain(path);address,end=int(body['va'],16),int(body['end_va'],16)
                same('Ref target complete reused original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=path.stem,address=address,hex=body['bytes_hex']))
            for directory_name,names in (
                    ('c-getters-static-v1',('libraryCount','libraryGroup')),
                    ('c-getters-static-v2',('libraryCountBody','libraryGroupBody'))):
                for name in names:
                    body=retain(ROOT/'captures/revalidation-20261018/object-creation-v1'/directory_name/(name+'.json'))
                    address,end=int(body['va'],16),int(body['end_va'],16)
                    same('Ref target native library getter whole bytes',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                    if not any(row['address']==address for row in gate['ranges']):
                        gate['ranges'].append(dict(label=name,address=address,hex=body['bytes_hex']))
            tables=list(static['tables'])
            for item in static['reused_table_evidence']:
                path=ROOT/item['path'];same('Ref target reused table source',sha(path),item['file_sha256'])
                source=retain(path);address=int(item['va'],16)
                table=next(row for row in source['tables'] if int(row['va'],16)==address)
                same('Ref target reused table span',len(bytes.fromhex(table['bytes_hex'])),item['size'])
                tables.append(dict(label='table-'+item['va'],va=item['va'],bytes_hex=table['bytes_hex']))
            for table in tables:
                address=int(table['va'],16);raw=table['bytes_hex']
                same('Ref target original bounded table',raw,image[address-0x140000000:address-0x140000000+len(bytes.fromhex(raw))].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=table['label'],address=address,hex=raw))
            check('bounded Ref target gates',0<len(gate['ranges'])<=64)
            initial=native('ref-target-initial');baseline=initial['after']
            fixture_projection(baseline,fixture,check)
            same('Ref target initial capture read-only',semantic(initial['before']),semantic(baseline))
            needs_restore=True
            report['limits']=['One empty Ref binds existing library Group0 and attaches to Track0 at a unique first extra position. Detached binding creates no history; only attachment is undone/redone. Retargeting an already bound Ref is refused. No arbitrary targets, empty Group, nonvocal Ref, stale pointer or audio claim.']
            report['ref_target']=exercise(bridge,obj,native,rpc,same,check,handles,baseline)
            restore_lifetime_fixture('ref-target',semantic,fixture_projection)
            report.update(status='passed_ref_target',restored=True)
            return
        if args.track_clone:
            from exercise_track_clone import exercise, semantic, fixture_projection, observe
            for source in ('tools/exercise_track_clone.py','tools/probe_factory_arities.py',
                           'tools/probe_voice_state.py','tools/probe_track_retention.py'):
                (out/Path(source).name).write_bytes((ROOT/source).read_bytes())
                report['sources'][source]=sha(ROOT/source)
            check('Track clone complete helper features', {'timeaxis','library-read','ref-ranges-read'} <= set(build['features']))
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            directory=ROOT/'captures/revalidation-20261020/track-clone/static-v1'
            static=retain(directory/'index.json')
            for item in static['functions']:
                body=retain(directory/(item['label']+'.json'))
                address,end=int(body['va'],16),int(body['end_va'],16)
                same('Track clone complete original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=item['label'],address=address,hex=body['bytes_hex']))
            for item in static['reused_evidence']:
                path=ROOT/item['path']
                same('Track clone retained reused source',sha(path),item['sha256'])
                body=retain(path);address,end=int(body['va'],16),int(body['end_va'],16)
                same('Track clone complete reused original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=path.stem,address=address,hex=body['bytes_hex']))
            for directory_name,names in (
                    ('c-getters-static-v1',('libraryCount','libraryGroup')),
                    ('c-getters-static-v2',('libraryCountBody','libraryGroupBody'))):
                for name in names:
                    body=retain(ROOT/'captures/revalidation-20261018/object-creation-v1'/directory_name/(name+'.json'))
                    address,end=int(body['va'],16),int(body['end_va'],16)
                    same('Track clone native library getter whole bytes',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                    if not any(row['address']==address for row in gate['ranges']):
                        gate['ranges'].append(dict(label=name,address=address,hex=body['bytes_hex']))
            tables=list(static['tables'])
            for item in static['reused_table_evidence']:
                path=ROOT/item['path'];same('Track clone reused table source',sha(path),item['file_sha256'])
                source=retain(path);address=int(item['va'],16)
                table=next(row for row in source['tables'] if int(row['va'],16)==address)
                same('Track clone reused table span',len(bytes.fromhex(table['bytes_hex'])),item['size'])
                tables.append(dict(label='table-'+item['va'],va=item['va'],bytes_hex=table['bytes_hex']))
            for table in tables:
                address=int(table['va'],16);raw=table['bytes_hex']
                same('Track clone original bounded table',raw,image[address-0x140000000:address-0x140000000+len(bytes.fromhex(raw))].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=table['label'],address=address,hex=raw))
            check('bounded Track clone gates',0<len(gate['ranges'])<=64)
            initial=native('track-clone-initial');baseline=initial['after']
            fixture_projection(baseline,fixture,check)
            same('Track clone initial capture read-only',semantic(initial['before']),semantic(baseline))
            needs_restore=True
            report['limits']=['One populated vocal Track is cloned and appended; its main Group is empty and ten extra Refs share the unchanged library. Only copied Mixer pan changes in transaction2. Official display order and selection are observed independently; no arbitrary Track topology, nonempty main Note deepcopy, stale raw pointer or audio claim.']
            report['track_clone']=exercise(bridge,obj,native,rpc,same,check,handles,
                                          {**baseline,'_initial_rpc_cursor':initial['rpc_cursor_after']})
            final=restore_lifetime_fixture('track-clone',semantic,fixture_projection)
            report['track_clone']['observations'].append(observe(
                bridge,obj,rpc,same,check,handles,final,'track-clone-final',
                [track['dispOrder']+1 for track in fixture['tracks']],len(report['calls'])))
            finish()
            same('Track clone final observation session inactive',rpc('session.status')['active'],False)
            report.update(status='passed_track_clone',restored=True)
            return
        if args.ref_clone:
            from exercise_ref_clone import exercise, semantic, fixture_projection
            for source in ('tools/exercise_ref_clone.py','tools/probe_factory_arities.py',
                           'tools/probe_voice_state.py','tools/probe_track_retention.py'):
                (out/Path(source).name).write_bytes((ROOT/source).read_bytes())
                report['sources'][source]=sha(ROOT/source)
            check('Ref clone complete helper features', {'timeaxis','library-read','ref-ranges-read'} <= set(build['features']))
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            static=retain(ROOT/'captures/revalidation-20261020/ref-clone/static-v1/index.json')
            # The bounded manifest contains only this Ref copy/attachment path.
            for item in static['functions']:
                if item['label'] in {'refAddActionDestroy','refOffsetActionDestroy','refDestroy'}:continue
                body=retain(ROOT/'captures/revalidation-20261020/ref-clone/static-v1'/(item['label']+'.json'))
                address,end=int(body['va'],16),int(body['end_va'],16)
                same('Ref clone complete original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=item['label'],address=address,hex=body['bytes_hex']))
            # Cleanup and unobserved metadata/Retake/official voice-result
            # bodies remain static evidence; this run does not call them directly.
            omitted={'ref_scalar_dtor','voiceDictionaryBuilder','voiceBody',
                     'retakeRecordsCopy','metadataAssign','retakeListDestroy','retakeRecordsClear'}
            for item in static['reused_evidence']:
                path=ROOT/item['path']
                if path.stem in omitted:continue
                same('Ref clone retained reused evidence',sha(path),item['sha256'])
                body=retain(path)
                address,end=int(body['va'],16),int(body['end_va'],16)
                same('Ref clone complete reused original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=path.stem,address=address,hex=body['bytes_hex']))
            for directory,names in (
                    ('c-getters-static-v1',('libraryCount','libraryGroup')),
                    ('c-getters-static-v2',('libraryCountBody','libraryGroupBody'))):
                for name in names:
                    body=retain(ROOT/'captures/revalidation-20261018/object-creation-v1'/directory/(name+'.json'))
                    address,end=int(body['va'],16),int(body['end_va'],16)
                    same('Ref clone native library getter whole bytes',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                    if not any(row['address']==address for row in gate['ranges']):
                        gate['ranges'].append(dict(label=name,address=address,hex=body['bytes_hex']))
            for table in static['tables']:
                address=int(table['va'],16); raw=table['bytes_hex']
                same('Ref clone original table prefix',raw,image[address-0x140000000:address-0x140000000+len(bytes.fromhex(raw))].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=table['label'],address=address,hex=raw))
            for item in static['reused_table_evidence']:
                path=ROOT/item['path']
                same('Ref clone retained reused table source',sha(path),item['file_sha256'])
                source=retain(path);address=int(item['va'],16)
                table=next(row for row in source['tables'] if int(row['va'],16)==address)
                raw=table['bytes_hex']
                same('Ref clone reused table span',len(bytes.fromhex(raw)),item['size'])
                same('Ref clone reused original table prefix',raw,image[address-0x140000000:address-0x140000000+item['size']].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label='table-'+item['va'],address=address,hex=raw))
            check('bounded Ref clone gates',0<len(gate['ranges'])<=64)
            baseline=native('ref-clone-initial')['after']
            fixture_projection(baseline,fixture,check)
            needs_restore=True
            report['limits']=['One non-main Ref is cloned into another Track at a unique sorted middle position. Only copy pitchOffset changes in transaction2; library and Note models remain unchanged. Effective database inheritance is derived from the destination Track; raw clip defaults are observed, not rewritten. No arbitrary ties, main/instrumental clones, stale-pointer lifetime or audio claim.']
            report['ref_clone']=exercise(bridge,obj,native,rpc,same,check,handles,baseline)
            restore_lifetime_fixture('ref-clone',semantic,fixture_projection)
            report.update(status='passed_ref_clone',restored=True)
            return
        if args.group_clone:
            from exercise_group_clone import exercise, semantic, fixture_projection
            for source in ('tools/exercise_group_clone.py','tools/probe_factory_arities.py'):
                (out/Path(source).name).write_bytes((ROOT/source).read_bytes())
                report['sources'][source]=sha(ROOT/source)
            check('group clone native library helper', {'library-read','timeaxis'} <= set(build['features']))
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            evidence={
                'revalidation-20261020/remaining-catalogue/static-v1/functions':(
                    'NoteGroup_clone_body','NoteGroup_clone_invoker','Project_addNoteGroup_body','Project_addNoteGroup_invoker'),
                'revalidation-20261019/library-parent-current/static':(
                    'nestedParent','nestedDetached'),
                'revalidation-20261018/object-creation-v1/c-getters-static-v1':('libraryCount','libraryGroup'),
                'revalidation-20261018/object-creation-v1/c-getters-static-v2':('libraryCountBody','libraryGroupBody'),
                'revalidation-20261020/group-clone/static-v1':(
                    'groupCopyConstruct','groupCopyContents','noteConstruct','noteCopyContents',
                    'addLibraryCore','libraryAddActionCtor','libraryActionInsert','libraryActionRemove','removeLibraryCore',
                    'uuidGenerate','uuidFormat'),
                'revalidation-20261020/group-clone/history-link-static-v1':(
                    'pathResolveRoot','pathResolveChild','noteActionUndo','noteActionRedo',
                    'projectChildIndex','projectChildType','projectChildAt'),
                'revalidation-20261018/notification-chain-v1/dispatch-static-v1':('nestedPath',),
                'revalidation-20261018/note-collection-setters-v1/static-v3':('actionFirstPerform',),
                'revalidation-20261018/note-numeric-setters-v1/static-v1':('set_pitch',),
                'revalidation-20261018/note-numeric-setters-v1/static-v2':('pitch_invoker',),
                'revalidation-20261018/note-read-boundary-v1/static-v2':('prepare','commit'),
                'revalidation-20261018/notification-chain-v1/static-v1':('nestedDirty',),
            }
            for relative,labels in evidence.items():
                for label in labels:
                    body=retain(ROOT/'captures'/relative/(label+'.json'))
                    address,end=int(body['va'],16),int(body['end_va'],16)
                    same('group clone complete original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                    if not any(row['address']==address for row in gate['ranges']):
                        gate['ranges'].append(dict(label=label,address=address,hex=body['bytes_hex']))
            history=retain(ROOT/'captures/revalidation-20261020/group-clone/history-link-static-v1/index.json')
            same('two bounded NoteAction/Project history tables',len(history['tables']),2)
            for table in history['tables']:
                address=int(table['va'],16); raw=table['bytes_hex']
                same('group clone whole history table prefix',raw,image[address-0x140000000:address-0x140000000+len(bytes.fromhex(raw))].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=table['label'],address=address,hex=raw))
            check('bounded group clone gates',0<len(gate['ranges'])<=64)
            baseline=native('group-clone-initial')['after']
            fixture_projection(baseline,fixture,check)
            needs_restore=True
            report['limits']=['One existing 23-Note library Group is cloned, appended without any Ref, and edited in one independent Note. Two transactions undo/redo/undo at the same tail index; no arbitrary history path, stale raw pointer, full attributes/automation copy or audio guarantee.']
            report['group_clone']=exercise(bridge,obj,native,rpc,same,check,handles,baseline)
            restore_lifetime_fixture('group-clone',semantic,fixture_projection)
            report.update(status='passed_group_clone',restored=True)
            return
        if args.ref_time_range:
            from exercise_ref_time_range import exercise, semantic, fixture_projection
            for source in ('tools/exercise_ref_time_range.py', 'tools/probe_factory_arities.py'):
                (out/Path(source).name).write_bytes((ROOT/source).read_bytes())
                report['sources'][source] = sha(ROOT/source)
            check('ref range helper features', {'ref-ranges-read','timeaxis'} <= set(build['features']))
            image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            evidence = {
                'revalidation-20261020/remaining-catalogue/static-v1/functions': tuple(
                    'NoteGroupReference_'+method+'_'+part
                    for method in ('setTimeRange','getOnset','getDuration','getEnd')
                    for part in ('body','invoker')),
                'revalidation-20261019/ref-offsets/static': ('refIndex','prepare','dirty','commit'),
                'revalidation-20261018/root-reads-v1/reference-time-static-v1': ('referenceOnset','referenceDuration'),
                'revalidation-20261018/root-reads-v1/reference-end-static-v1': ('referenceEnd',),
                'revalidation-20261018/root-reads-v1/reference-default-end-static-v1': ('referenceDefaultEnd',),
            }
            for relative, labels in evidence.items():
                for label in labels:
                    body = retain(ROOT/'captures'/relative/(label+'.json'))
                    address,end = int(body['va'],16),int(body['end_va'],16)
                    same('ref range whole original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                    if not any(row['address']==address for row in gate['ranges']):
                        gate['ranges'].append(dict(label=label,address=address,hex=body['bytes_hex']))
            check('bounded ref range gates',0<len(gate['ranges'])<=16)
            baseline = native('ref-time-range-initial')['after']
            fixture_projection(baseline,fixture,check)
            needs_restore = True
            report['limits'] = ['One existing extra Ref with nonzero time offset and explicit positive raw clip bounds. A zero duration rejects before either bound changes; one transaction updates only the selected Ref bounds, not Notes or its offset. Negative default end values are observed and restored as raw saved values, not tested as setter inputs. No overflow, pending edits, detached or arbitrary stale-wrapper guarantee.']
            report['ref_time_range'] = exercise(bridge,obj,native,rpc,same,check,handles,baseline)
            restore_lifetime_fixture('ref-time-range',semantic,fixture_projection)
            report.update(status='passed_ref_time_range',restored=True)
            return
        if args.note_time_range:
            from exercise_note_time_range import exercise, semantic
            for source in ('tools/exercise_note_time_range.py', 'tools/probe_factory_arities.py'):
                (out/Path(source).name).write_bytes((ROOT/source).read_bytes())
                report['sources'][source] = sha(ROOT/source)
            check('note time range helper features', 'timeaxis' in build['features'])
            image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            evidence = {
                'revalidation-20261020/remaining-catalogue/static-v1/functions': (
                    'Note_setTimeRange_body', 'Note_setTimeRange_invoker',
                    'Note_getEnd_body', 'Note_getEnd_invoker'),
                'revalidation-20261018/note-read-boundary-v1/static-v2': ('prepare', 'commit'),
                'revalidation-20261018/notification-chain-v1/static-v1': ('nestedDirty',),
            }
            for relative, labels in evidence.items():
                for label in labels:
                    body = retain(ROOT/'captures'/relative/(label+'.json'))
                    address, end = int(body['va'], 16), int(body['end_va'], 16)
                    same('note time range whole original function', body['bytes_hex'],
                         image[address-0x140000000:end-0x140000000].hex())
                    gate['ranges'].append(dict(label=label, address=address, hex=body['bytes_hex']))
            check('bounded note time range gates', len(gate['ranges']) == 7)
            baseline = native('note-time-range-initial')['after']
            file_projection(baseline, fixture, check)
            needs_restore = True
            report['limits'] = ['One attached existing Note receives two actual INT64 arguments through the ordinary bridge. A zero duration must reject before either field changes. A valid simultaneous onset/duration edit is read back and restored by one native transaction. No overflow, coercion, pending edit, detached or arbitrary stale-handle guarantee.']
            report['note_time_range'] = exercise(bridge, obj, native, rpc, same, check, handles, baseline)
            restore_lifetime_fixture('note-time-range', semantic)
            report.update(status='passed_note_time_range', restored=True)
            return
        if args.process_audio:
            from exercise_process_audio import exercise
            source='tools/exercise_process_audio.py'
            (out/'exercise_process_audio.py').write_bytes((ROOT/source).read_bytes())
            report['sources'][source]=sha(ROOT/source)
            source='tools/probe_factory_arities.py'
            (out/'probe_factory_arities.py').write_bytes((ROOT/source).read_bytes())
            report['sources'][source]=sha(ROOT/source)
            check('audio helper features',{'playback','timeaxis'}<=set(build['features']))
            capture_build=retain(args.capture_build_report)
            control=retain(ROOT/'captures/revalidation-20261020/product-controls/live-v2/controls-final-request.json')
            gate['ranges']=control['ranges']
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            for row in gate['ranges']:
                first=row['address']-0x140000000
                same('audio original control range '+row['label'],row['hex'],image[first:first+len(row['hex'])//2].hex())
            baseline=native('audio-initial')['after'];file_projection(baseline,fixture,check)
            needs_restore=True
            report['limits']=['Known synthetic instrumental fixture and actual exported worker C play/pause/seek with exact-PID Windows process-loopback capture. Capture format is Windows PCM48000/stereo16, not a new host device-format or offline-render ABI proof. No installed voice synthesis, microphone capture, all-process mix, hooks or host queue calls.']
            report['process_audio']=exercise(native,rpc,same,check,fixture,out,capture_build,report['pid'],report['creation_filetime'],retain)
            finish();rpc('ui.open_project',{'path':str(fixture_path)})
            final=native('audio-final')['after'];file_projection(final,fixture,check)
            for key in ('tracks','timeaxis','current'):same('restored audio '+key,final[key],baseline[key])
            same('clean audio history',[final['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
            needs_restore=False
            for path in (fixture_path,Path(owner['fixture']['source'])):same('audio original source/copy bytes',sha(path),owner['fixture']['sha256'])
            same('audio bounded survival',process.state(10000),(True,None))
            report.update(status='passed_host_process_audio',restored=True);return
        if args.retakes:
            from exercise_retake import exercise, semantic, fixture_projection
            for source, snapshot_name in (
                    ('tools/exercise_retake.py','exercise_retake.py'),
                    ('tools/probe_factory_arities.py','probe_factory_arities.py')):
                (out/snapshot_name).write_bytes((ROOT/source).read_bytes())
                report['sources'][source] = sha(ROOT/source)
            report['sources']['sdk/backend/live/bridge.c'] = sha(ROOT/'sdk/backend/live/bridge.c')
            check('Retake helper features', {'retakes-read','timeaxis'} <= set(build['features']))
            image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            catalogue = ROOT/'captures/revalidation-20261020/remaining-catalogue/static-v1/functions'
            paths = [catalogue/(name+'_'+suffix+'.json')
                     for name in ('Note_getRetakes','RetakeList_getNumTakes','RetakeList_generateTake',
                                  'RetakeList_setActiveTake','RetakeList_deleteTake','Project_newUndoRecord')
                     for suffix in ('body','invoker')]
            paths.append(ROOT/'captures/revalidation-20261020/retake-core/static-v3/serializeTakeList.json')
            if args.retake_read_control:
                paths.extend(ROOT/'captures/revalidation-20261020/retake-core/fault-static-v1'/(name+'.json')
                             for name in ('noteGetNoteBody','noteGetNoteClosure','envWrap'))
            for directory in ('static-v1','static-v2'):
                folder = ROOT/'captures/revalidation-20261020/retake-core'/directory
                index = retain(folder/'index.json')
                paths.extend(folder/(row['label']+'.json') for row in index['functions'])
                for row in index.get('tables',[]):
                    address,raw = int(row['va'],16),row['bytes_hex']
                    same('Retake whole original action table',raw,image[address-0x140000000:address-0x140000000+len(raw)//2].hex())
                    gate['ranges'].append(dict(label='Retake-action-'+row['va'],address=address,hex=raw))
            for path in paths:
                body = retain(path); address,end_address = int(body['va'],16),int(body['end_va'],16)
                same('Retake whole original function',body['bytes_hex'],image[address-0x140000000:end_address-0x140000000].hex())
                if not any(row['address']==address for row in gate['ranges']):
                    gate['ranges'].append(dict(label=path.stem,address=address,hex=body['bytes_hex']))
            check('bounded complete Retake gate',0<len(gate['ranges'])<=64)
            def control_getter(label):
                project = obj('getProject'); track = obj('getTrack',project,[1])
                reference = obj('getGroupReference',track,[2]); group = obj('getTarget',reference)
                group_id = fixture['tracks'][0]['groups'][0]['groupID']
                saved_group = next(group for group in fixture['library'] if group['uuid']==group_id)
                same(label+' control group UUID',bridge('getUUID',group),group_id)
                same(label+' bounded official note count',bridge('getNumNotes',group),len(saved_group['notes']))
                check(label+' existing first note',bool(saved_group['notes']))
                note = obj('getNote',group,[1])
                same(label+' control first Note pitch',bridge('getPitch',note),saved_group['notes'][0]['pitch'])
                for token in reversed(handles):
                    same(label+' free control owner',rpc('bridge.free',{'handle':token}),{'freed':True})
                handles.clear(); finish()
            if args.retake_read_control:control_getter('before-native')
            baseline = native('retake-initial')['after']; fixture_projection(baseline,fixture,check); needs_restore = True
            if args.retake_read_control:
                control_getter('after-native')
                restore_lifetime_fixture('retake',semantic,fixture_projection)
                report.update(status='passed_retake_read_control',restored=True,
                    limits=['The same bounded first Note getter chain before and after one raw Retake snapshot; no Retake writes or root-cause exclusion of latent heap corruption.'])
                return
            report['limits'] = ['One attached saved RetakeList; generate a last ID1 record, switch active, delete only that new ID and undo/redo all three transactions. This verifies seed records, not acoustic generation, audio, base0 deletion, arbitrary lifetime or concurrent access. Auxiliary record counter has no serialized fixture oracle.']
            report['retake'] = exercise(bridge,obj,native,rpc,same,check,handles,baseline)
            restore_lifetime_fixture('retake',semantic,fixture_projection)
            report.update(status='passed_retake',restored=True); return
        if args.curve_wire:
            from exercise_curve_wire import exercise
            from probe_pitch_control_collections import semantic
            (out/'exercise_curve_wire.py').write_bytes((ROOT/'tools/exercise_curve_wire.py').read_bytes())
            (out/'probe_pitch_control_collections.py').write_bytes((ROOT/'tools/probe_pitch_control_collections.py').read_bytes())
            for source in ('tools/exercise_curve_wire.py','tools/probe_pitch_control_collections.py','sdk/backend/live/bridge.c'):
                report['sources'][source] = sha(ROOT/source)
            check('curve wire helper features', {'pitch-controls-read','timeaxis'} <= set(build['features']))
            image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            evidence = {
                'revalidation-20261018/pitch-control-setters-v1/static-v1/functions': [
                    'PitchControlCurve_setPoints','closure0x14159a618','arrayGetElement','arrayAccess',
                    'arrayCopy','arrayCleanup','prepare','commit'],
                'revalidation-20261018/pitch-controls-v1/static-v2/functions': [
                    'NoteGroup_getNumPitchControls','NoteGroup_getNumPitchControls_closure',
                    'NoteGroup_getPitchControl','NoteGroup_getPitchControl_closure',
                    'PitchControlCurve_getPoints','PitchControlCurve_getPoints_closure'],
            }
            for relative, labels in evidence.items():
                for label in labels:
                    body = retain(ROOT/'captures'/relative/(label+'.json'))
                    address,end = int(body['va'],16),int(body['end_va'],16)
                    same('curve wire whole original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                    gate['ranges'].append(dict(label=label,address=address,hex=body['bytes_hex']))
            check('bounded curve wire gate',0<len(gate['ranges'])<=64)
            baseline = native('curve-wire-initial')['after']; file_projection(baseline,fixture,check); needs_restore = True
            report['limits'] = ['One existing Curve receives owned JSON point pairs through the ordinary bridge. Full raw tree and owned official getPoints read all original and changed points; one undo transaction restores the sample. Existing large initial wire-result overflow is reused, not bypassed or retested. No arbitrary malformed native arrays, interpolation, concurrent or async lifetime claim.']
            report['curve_wire'] = exercise(bridge,obj,native,rpc,same,check,handles,baseline)
            restore_lifetime_fixture('curve-wire',semantic)
            report.update(status='passed_curve_wire',restored=True); return
        if args.structured_writes:
            from exercise_structured_writes import exercise
            from verify_structured_writes import fixture_projection, without_scale_addresses
            (out/'exercise_structured_writes.py').write_bytes((ROOT/'tools/exercise_structured_writes.py').read_bytes())
            (out/'verify_structured_writes.py').write_bytes((ROOT/'tools/verify_structured_writes.py').read_bytes())
            for source in ('tools/exercise_structured_writes.py','tools/verify_structured_writes.py','sdk/backend/live/bridge.c'):
                report['sources'][source] = sha(ROOT/source)
            check('structured writes helper features', {'structured-bridge','timeaxis'} <= set(build['features']))
            image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            evidence = {
                'revalidation-20261019/fx-public/static': ['setter','slot2'],
                'revalidation-20261018/fx-setters-v1/static-v2': ['prepareFxSnapshot','commitFxSnapshot'],
                'revalidation-20261018/fx-sdk-v1/static-v1': ['fx_body','fx_trampoline','fx_builder'],
                'revalidation-20261018/fx-sdk-v1/static-v2': ['fx_filter'],
                'revalidation-20261018/group-scale-v1/static-v1': ['getScale','setScale'],
                'revalidation-20261018/group-scale-v1/dependencies-v1': ['getScaleClosure','setScaleClosure','scaleDictionary','scaleTypeFromString','scaleRootFromString'],
                'revalidation-20261018/group-scale-v1/dependencies-v2': ['scaleTypeToString'],
            }
            for relative, labels in evidence.items():
                for label in labels:
                    body = retain(ROOT/'captures'/relative/(label+'.json'))
                    address,end = int(body['va'],16),int(body['end_va'],16)
                    same('structured writes whole original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                    gate['ranges'].append(dict(label=label,address=address,hex=body['bytes_hex']))
            check('bounded structured writes gate',0<len(gate['ranges'])<=64)
            baseline = native('structured-writes-initial',structured={'groupScaleRead':True})['after']
            fixture_projection(baseline,fixture,check); needs_restore = True
            report['limits'] = ['One actual sparse nested FX wire write and one valid scale dictionary. FX undo/redo keeps the officially non-undoable scale change, which is restored explicitly. A nested invalid model token is rejected before native invocation. No arbitrary malformed native dictionaries or all catalogue methods.']
            report['structured_writes'] = exercise(bridge,obj,native,rpc,same,check,handles,baseline)
            for token in reversed(handles): same('free structured writes owner',rpc('bridge.free',{'handle':token}),{'freed':True})
            handles.clear(); finish(); rpc('ui.open_project',{'path':str(fixture_path)})
            final = native('structured-writes-final',structured={'groupScaleRead':True})['after']
            fixture_projection(final,fixture,check)
            initial_content,final_content = without_scale_addresses(baseline),without_scale_addresses(final)
            for key in ('tracks','timeaxis','current'):
                same('restored structured writes '+key,final_content[key],initial_content[key])
            same('clean structured writes history',[final['history'][key] for key in ('count','cursor','stampMismatch')],[0,0,False])
            needs_restore = False
            for path in (fixture_path,Path(owner['fixture']['source'])):
                same('structured writes source/copy bytes',sha(path),owner['fixture']['sha256'])
            same('structured writes survival',process.state(10000),(True,None))
            report.update(status='passed_structured_writes',restored=True); return
        if args.callback_lifetime:
            from exercise_callback_lifetime import exercise
            (out/'exercise_callback_lifetime.py').write_bytes((ROOT/'tools/exercise_callback_lifetime.py').read_bytes())
            for source in ('tools/exercise_callback_lifetime.py','sdk/backend/live/bridge.c',
                           'sdk/backend/live/sv_bridge_callbacks.h','sdk/backend/live/sv_cores.c'):
                report['sources'][source] = sha(ROOT/source)
            check('callback lifetime helper features', {'structured-bridge','timeaxis'} <= set(build['features']))
            image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            evidence = {
                'revalidation-20261020/expanded-capabilities/bridge-static-v1': [
                    'luaValueToVar','dictionaryInsert','arrayAppend','dictionaryDestroy','arrayDestroy',
                    'dictionaryChildrenClear','arrayChildrenClear','envEvaluate','expressionRunner',
                    'envCallFunction','luaValueDestroy','luaEnvironmentDispose','luaValueRegistryDispose',
                    'timerBody','timerCallback'],
                'revalidation-20261020/expanded-capabilities/structured-arguments-static-v2': ['luaUserdataToVar'],
                'revalidation-20261020/expanded-capabilities/callback-static-v2': ['baseEnvironmentCtor','environmentDestructor'],
                'revalidation-20261018/session-foundation-v1/dependencies-static-v1': ['baseDtor'],
                'revalidation-20261020/callback-lifetime/static-v1': ['luaDynamicObjectToTable'],
                'revalidation-20261020/nested-bindings/static-v1/functions': ['getParent_body','getIndexInParent_body'],
            }
            for relative, labels in evidence.items():
                for label in labels:
                    body = retain(ROOT/'captures'/relative/(label+'.json'))
                    address,end = int(body['va'],16),int(body['end_va'],16)
                    same('callback lifetime whole original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                    gate['ranges'].append(dict(label=label,address=address,hex=body['bytes_hex']))
            check('bounded callback lifetime gate',0<len(gate['ranges'])<=64)
            baseline = native('callback-lifetime-initial')['after']; file_projection(baseline,fixture,check); needs_restore = True
            report['limits'] = ['One nested dictionary/array callback with existing Note/Track values, successful poll acknowledgement and collector release; one nonempty queue and pending timer followed by same-GUI native project replacement. Timer weak owner suppresses old-environment invocation; no physical timer cancellation, arbitrary callback returns/yield, OOM or concurrent lifetime proof.']
            report['callback_lifetime'] = exercise(bridge,obj,native,rpc,same,check,handles,baseline)
            restore_lifetime_fixture('callback-lifetime')
            report.update(status='passed_callback_lifetime',restored=True); return
        if args.track_weak_lifetime or args.mixed_session or args.callback_lifetime or args.structured_writes or args.curve_wire or args.retakes or args.process_audio:
            if args.track_weak_lifetime:
                from exercise_track_weak_lifetime import exercise
                mode_name, prefix = 'track_weak_lifetime', 'track-weak'
                evidence = {
                    'revalidation-20261018/track-removal-v1/static-v1': ['removeCore','actionRemove'],
                    'revalidation-20261018/object-creation-v1/ownership-static-v1': ['track_undo_ctor'],
                    'revalidation-20261018/object-creation-v1/redo-uuid-static-v1': ['track_action_slot2','track_copy_fields'],
                    'revalidation-20261018/object-creation-v1/redo-uuid-static-v2': ['track_action_perform'],
                    'revalidation-20261018/object-creation-v1/redo-uuid-static-v3': ['track_action_reinsert'],
                    'revalidation-20261018/object-creation-v1/destructors-static-v1': ['track_dtor'],
                    'revalidation-20261020/track-weak-lifetime/static-v1': ['mainRefDtor','mainGroupDtor','mixerDtor'],
                    'revalidation-20261018/object-creation-v1/handles-static-v1': ['owning_handle_ctor'],
                    'revalidation-20261018/note-collection-setters-v1/static-v6': ['nestedDtor'],
                    'revalidation-20261019/binding-wrapper/static': ['bindingUnwrap'],
                    'revalidation-20261018/navigation-v1/static-v2': ['mixer','ref'],
                    'revalidation-20261018/model-scalars-v1/static-v1': ['mixerPan','refTime'],
                    'revalidation-20261018/model-text-v1/static-v1': ['trackName'],
                    'revalidation-20261018/object-creation-v1/constructors-static-v1': ['track_ctor'],
                }
                report['limits'] = ['One existing empty noncurrent Track and embedded Mixer/main-reference weak wrappers. Undo constructs replacement objects and a fresh main-group UUID; official getter and C readback must agree. No raw C pointer use after deletion or universal object/callback lifetime claim.']
            else:
                from exercise_mixed_session import exercise
                mode_name, prefix = 'mixed_session', 'mixed-session'
                evidence = {
                    'revalidation-20261018/name-setters-v1/static-v1': ['trackCore','trackClosure','trackBody'],
                    'revalidation-20261018/name-setters-v1/static-v2': ['trackActionCtor'],
                    'revalidation-20261018/name-setters-v1/static-v3': ['trackUndo','trackRedo'],
                    'revalidation-20261018/note-numeric-setters-v1/static-v1': ['set_pitch'],
                    'revalidation-20261018/note-numeric-setters-v1/static-v2': ['pitch_invoker'],
                    'revalidation-20261018/notification-chain-v1/static-v1': ['projectNewUndo'],
                    'revalidation-20261019/thunk-errors-static/ida-v1': ['protectedCall','rawProtected','rawProtectedCatch'],
                    'revalidation-20261018/session-foundation-v1/static-v1': ['luaCtor','finish','luaRelease','luaDtor'],
                    'revalidation-20261020/expanded-capabilities/bridge-static-v1': ['timerBody','timerCallback'],
                    'revalidation-20261020/expanded-capabilities/callback-static-v1': ['envInvoke'],
                }
                report['limits'] = ['One explicit session combining actual C Track-name, generic bridge Note-pitch and legacy Track-name writes. Two actual undo transactions, protected native error recovery, C end callback invalidation and one fresh timer. No arbitrary callback return/yield, concurrency or all-domain batching guarantee.']
            source = 'tools/exercise_'+mode_name+'.py'
            (out/Path(source).name).write_bytes((ROOT/source).read_bytes())
            for item in (source,'sdk/backend/live/bridge.c'):
                report['sources'][item] = sha(ROOT/item)
            check('lifetime helper features', {'names','timeaxis','rpc-dispatch'} <= set(build['features']))
            image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            for relative, labels in evidence.items():
                for label in labels:
                    body = retain(ROOT/'captures'/relative/(label+'.json'))
                    address,end = int(body['va'],16),int(body['end_va'],16)
                    same('lifetime whole original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                    gate['ranges'].append(dict(label=label,address=address,hex=body['bytes_hex']))
            check('bounded lifetime ABI gate',0<len(gate['ranges'])<=64)
            baseline = native(prefix+'-initial')['after']; file_projection(baseline,fixture,check); needs_restore = True
            report[mode_name] = exercise(bridge,obj,native,rpc,same,check,handles,baseline)
            restore_lifetime_fixture(prefix)
            report.update(status='passed_'+mode_name,restored=True); return
        if args.note_weak_lifetime:
            from exercise_note_weak_lifetime import exercise
            (out/'exercise_note_weak_lifetime.py').write_bytes((ROOT/'tools/exercise_note_weak_lifetime.py').read_bytes())
            report['sources']['tools/exercise_note_weak_lifetime.py'] = sha(ROOT/'tools/exercise_note_weak_lifetime.py')
            report['sources']['sdk/backend/live/bridge.c'] = sha(ROOT/'sdk/backend/live/bridge.c')
            check('note weak helper features', {'names','timeaxis'} <= set(build['features']))
            image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            evidence = {
                'revalidation-20261018/object-creation-v1/handles-static-v1': ['owning_handle_ctor'],
                'revalidation-20261018/object-creation-v1/handles-static-v3': ['weak_cells_create'],
                'revalidation-20261018/note-collection-setters-v1/static-v1': ['removeCore','removeNoteBody','removeNoteClosure','addNoteBody','addNoteClosure'],
                'revalidation-20261018/note-collection-setters-v1/static-v3': ['noteDtor'],
                'revalidation-20261018/note-collection-setters-v1/static-v4': ['noteActualDtor','actionInsert'],
                'revalidation-20261018/note-collection-setters-v1/static-v6': ['nestedDtor'],
                'revalidation-20261019/binding-wrapper/static': ['bindingUnwrap'],
                'revalidation-20261018/note-read-boundary-v1/static-v2': ['pitch'],
            }
            for relative, labels in evidence.items():
                for label in labels:
                    body = retain(ROOT/'captures'/relative/(label+'.json'))
                    address,end = int(body['va'],16),int(body['end_va'],16)
                    same('note weak whole original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                    gate['ranges'].append(dict(label=label,address=address,hex=body['bytes_hex']))
            check('bounded note weak ABI gate',0<len(gate['ranges'])<=64)
            baseline = native('note-weak-initial')['after']; file_projection(baseline,fixture,check); needs_restore = True
            report['limits'] = ['One existing Note weak wrapper across official deletion, undo replacement and redo. Receiver/argument refusal and subsequent normal calls only; raw C pointers must still be reacquired after deletion. No universal Track/embedded-child/callback/concurrent lifetime guarantee.']
            report['note_weak_lifetime'] = exercise(bridge,obj,native,rpc,same,check,handles,baseline)
            restore_lifetime_fixture('note-weak')
            report.update(status='passed_note_weak_lifetime',restored=True); return
        if args.installed_database_ready:
            from exercise_installed_database_ready import exercise
            from installed_database_ready_oracle import expected_descriptors
            for source in ('tools/exercise_installed_database_ready.py',
                           'tools/installed_database_ready_oracle.py',
                           'tools/probe_factory_arities.py', 'tools/probe_track_retention.py',
                           'sdk/core/sv_rpc_installed_database.c', 'sdk/core/sv_rpc_database_json.h',
                           'sdk/core/sv_database_contract.h'):
                (out / Path(source).name).write_bytes((ROOT / source).read_bytes())
                report['sources'][source] = sha(ROOT / source)
            check('ready descriptor helper features',
                  {'names', 'timeaxis', 'rpc-dispatch', 'installed-singers', 'computed-pitch'} <= set(build['features']))
            for row in build['sources']:
                same('ready helper current source ' + row['path'], sha(ROOT / row['path']), row['sha256'])
            gate['ranges'] = installed_database_ready_gates(retain, check, same)
            physical = retain(args.expected_voices)
            same('ready expected names independently decoded', physical['status'], 'physical_metadata_decoded')
            for voice in physical['voices']:
                same('ready independent metadata retained', sha(voice['metadata_path']), voice['sha256'])
            names = [voice['name'] for voice in physical['voices']]
            observed = native('ready-inventory', structured={'inventoryVersionsOnly': True, 'installedSingers': True})
            baseline = observed['before']
            same('ready locked oracle and actual C scan preserve whole model', observed['after'], baseline)
            file_projection(baseline, fixture, check)
            databases = expected_descriptors(observed, names, check)
            report['installed_database_ready'] = dict(expectedDescriptors=databases,
                inventoryLabel='ready-inventory', finalLabel='ready-final')
            report['limits'] = ['Three actual registered, preferred, initialized local versions; not a new license validation.',
                'Seven descriptor fields come from the locked native version oracle; entry language/range are descriptive metadata.',
                'Track6 main binding, inherited Ref1 with local overrides, one transaction and an equal no-op per bank.',
                'Bounded official/C F0 comparison at 17 voiced and 3 VOID coordinates; no PCM, rendering or audio-device claim.',
                'No account/cache operations, donor descriptors, inventory fallback or registry readiness polling.']
            report['positive_completed'] = False
            needs_restore = True
            report['installed_database_ready']['exercise'] = exercise(
                bridge, obj, native, rpc, same, check, handles, baseline, fixture,
                databases, out, lambda: report['pending_remote_completion'])
            restore_lifetime_fixture('ready')
            report.update(status='passed_installed_database_ready', restored=True, positive_completed=True)
            return
        if args.installed_database:
            from exercise_installed_database import exercise
            (out/'exercise_installed_database.py').write_bytes((ROOT/'tools/exercise_installed_database.py').read_bytes())
            for source in ('tools/exercise_installed_database.py','sdk/core/sv_rpc_installed_database.c',
                           'sdk/core/sv_rpc_database_json.h','sdk/core/sv_database_contract.h'):
                report['sources'][source] = sha(ROOT/source)
            check('installed database helper features', {'names','timeaxis','rpc-dispatch'} <= set(build['features']))
            image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            directory = ROOT/'captures/revalidation-20261020/installed-database-descriptor/static-v1'
            index = retain(directory/'index.json')
            same('installed database original image',sha(ROOT/'captures/synthv-unpacked-fixed.exe'),index['input_sha256'])
            for row in index['functions']:
                body = retain(directory/(row['label']+'.json'))
                address,end = int(body['va'],16),int(body['end_va'],16)
                same('installed database whole original function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                gate['ranges'].append(dict(label=row['label'],address=address,hex=body['bytes_hex']))
            check('bounded installed database ABI gate',0<len(gate['ranges'])<=64)
            baseline = native('installed-db-initial')['after']; file_projection(baseline,fixture,check)
            report['limits'] = ['Exact installed C selector and shared RPC on current registered state. NOT_READY is a prerequisite observation, not positive descriptor production, binding or synthesis acceptance. No account/cache operations, inventory fallback or repeated registry polling.']
            report['installed_database'] = exercise(bridge,obj,native,rpc,same,check,handles,baseline)
            for token in reversed(handles): same('free installed database owner',rpc('bridge.free',{'handle':token}),{'freed':True})
            handles.clear(); finish()
            final = native('installed-db-final')['after']; file_projection(final,fixture,check)
            for key in ('tracks','timeaxis','current','history'):
                same('installed database unchanged '+key,final[key],baseline[key])
            for path in (fixture_path,Path(owner['fixture']['source'])):
                same('installed database source/copy bytes',sha(path),owner['fixture']['sha256'])
            same('bounded installed database survival',process.state(10000),(True,None))
            report.update(status=report['installed_database']['status'],restored=True,
                          positive_completed=report['installed_database']['positive_completed']); return
        if args.rpc_session_cleanup:
            from exercise_rpc_session_cleanup import exercise
            (out/'exercise_rpc_session_cleanup.py').write_bytes((ROOT/'tools/exercise_rpc_session_cleanup.py').read_bytes())
            for source in ('tools/exercise_rpc_session_cleanup.py','sdk/core/sv_rpc_singers.c'):
                report['sources'][source] = sha(ROOT/source)
            check('session cleanup helper features', {'names','timeaxis','rpc-dispatch'} <= set(build['features']))
            image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            unique = {}
            directories = [('revalidation-20261018/note-collection-setters-v1/static-v'+str(phase),None)
                           for phase in range(1,7)]
            directories += [
                ('revalidation-20261018/note-numeric-setters-v1/static-v1',None),
                ('revalidation-20261018/note-text-setters-v1/static-v1',None),
                ('revalidation-20261018/voice-c-v1/static-v1',{'resolvedDescriptor','releaseDescriptor'}),
            ]
            def cleanup_gate(path, label):
                body = retain(path); address,end = int(body['va'],16),int(body['end_va'],16)
                same('cleanup original whole function',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
                unique[address] = dict(label=label,address=address,hex=body['bytes_hex'])
            for relative, selected in directories:
                directory = ROOT/'captures'/relative; index = retain(directory/'index.json')
                for row in index['functions']:
                    if selected is None or row['label'] in selected: cleanup_gate(directory/(row['label']+'.json'),row['label'])
                for row in index.get('tables',[]):
                    address,raw = int(row['va'],16),row['bytes_hex']
                    same('cleanup original closure table',raw,image[address-0x140000000:address-0x140000000+len(raw)//2].hex())
                    unique[address] = dict(label='table-'+row['va'],address=address,hex=raw)
            previous = retain(ROOT/'captures/revalidation-20261018/object-creation-v1/c-live-v4/report.json')
            for key in ('factory','body','trackCtor','defaultRefCtor','handleCtor','handleDtor','trackDtor','addTrackBody','addTrackCore'):
                item = previous['static_evidence'][key]
                same('cleanup retained Track ABI',sha(item['path']),item['sha256'])
                cleanup_gate(Path(item['path']),key)
            cleanup_gate(ROOT/'captures/revalidation-20261018/notification-chain-v1/static-v1/projectNewUndo.json','projectNewUndo')
            gate['ranges'] = list(unique.values()); check('bounded cleanup ABI gates',0<len(unique)<=64)
            baseline = native('cleanup-initial')['after']; file_projection(baseline,fixture,check); needs_restore = True
            report['limits'] = ['Representative batch/list session ownership and strict add-track admission on the owned sample. Existing C mutation, descriptor and history owners are reused. No installed readiness, audio output, OOM or arbitrary object lifetime guarantee; late response failure does not roll back model actions.']
            report['rpc_session_cleanup'] = exercise(bridge,obj,native,rpc,same,check,handles,baseline)
            for token in reversed(handles): same('free cleanup owner',rpc('bridge.free',{'handle':token}),{'freed':True})
            handles.clear(); finish(); rpc('ui.open_project',{'path':str(fixture_path)})
            final = native('cleanup-final')['after']; file_projection(final,fixture,check)
            for key in ('tracks','timeaxis','current'): same('restored cleanup '+key,final[key],baseline[key])
            same('clean cleanup history',[final['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
            needs_restore = False
            for path in (fixture_path,Path(owner['fixture']['source'])): same('cleanup source/copy bytes',sha(path),owner['fixture']['sha256'])
            same('bounded cleanup survival',process.state(10000),(True,None))
            report.update(status='passed_rpc_session_cleanup',restored=True); return
        if args.scalar_boundaries:
            from exercise_scalar_boundaries import exercise
            (out/'exercise_scalar_boundaries.py').write_bytes((ROOT/'tools/exercise_scalar_boundaries.py').read_bytes())
            for source in ('tools/exercise_scalar_boundaries.py', 'sdk/core/sv_rpc_scalar.c',
                           'sdk/backend/live/sv_rpc_track_name.h', 'sdk/backend/live/sv_rpc_main_ref.h'):
                report['sources'][source] = sha(ROOT/source)
            check('scalar helper features', {'names','timeaxis','rpc-dispatch'} <= set(build['features']))
            image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            directories = [
                ('revalidation-20261019/ref-offsets/static', None),
                ('revalidation-20261018/name-setters-v1/static-v1', {'trackClosure','trackBody','trackCore'}),
                ('revalidation-20261018/name-setters-v1/static-v2', {'trackActionCtor'}),
                ('revalidation-20261018/name-setters-v1/static-v3', {'trackUndo','trackRedo'}),
                ('revalidation-20261018/note-text-v1/static-v1', {'lyrics'}),
                ('revalidation-20261018/object-creation-v1/entry-static-v1', {'factory_invoker','track_add_ref_invoker','track_add_ref_body'}),
                ('revalidation-20261018/object-creation-v1/factory-static-v1', {'factory_body','ref_ctor','track_add_ref_core'}),
                ('revalidation-20261018/object-creation-v1/factory-dispatch-static-v1', None),
                ('revalidation-20261018/object-creation-v1/sorted-ref-static-v1', None),
                ('revalidation-20261018/object-creation-v1/ownership-static-v1', {'ref_undo_ctor'}),
            ]
            unique = {}
            for relative, selected in directories:
                directory = ROOT/'captures'/relative; index = retain(directory/'index.json')
                for row in index['functions']:
                    if selected is not None and row['label'] not in selected: continue
                    body = retain(directory/(row['label']+'.json')); address,end = int(body['va'],16),int(body['end_va'],16)
                    same('scalar original whole function', body['bytes_hex'], image[address-0x140000000:end-0x140000000].hex())
                    unique[address] = dict(label=row['label'],address=address,hex=body['bytes_hex'])
                if selected is None:
                    for row in index.get('tables', []):
                        address,raw = int(row['va'],16),row['bytes_hex']
                        same('scalar original table',raw,image[address-0x140000000:address-0x140000000+len(raw)//2].hex())
                        unique[address] = dict(label='table-'+row['va'],address=address,hex=raw)
            path = ROOT/'captures/revalidation-20261018/notification-chain-v1/static-v1/projectNewUndo.json'
            body = retain(path); address,end = int(body['va'],16),int(body['end_va'],16)
            same('scalar original undo boundary',body['bytes_hex'],image[address-0x140000000:end-0x140000000].hex())
            unique[address] = dict(label='projectNewUndo',address=address,hex=body['bytes_hex'])
            gate['ranges'] = list(unique.values()); check('bounded scalar gates',0<len(unique)<=64)
            baseline = native('scalar-initial')['after']; file_projection(baseline,fixture,check); needs_restore = True
            report['limits'] = ['Representative scalar/name wire boundaries and existing bridge library-reference attachment on the owned sample. No raw model writes, added ABI, arbitrary lifetime/concurrency or audio-output guarantee. The detached-only main-reference C contract remains unchanged.']
            report['scalar_boundaries'] = exercise(bridge,obj,native,rpc,same,check,handles,baseline)

            # The normal attached-Track workflow uses the existing bridge:
            # create a reference to a Project library group, then attach it.
            def reference_owner(method, handle=None, values=None):
                token = bridge(method,handle,values)['__handle__']
                if token not in handles: handles.append(token)
                return token
            project = reference_owner('getProject'); track = reference_owner('Project.getTrack',project,[1])
            group = reference_owner('Project.getNoteGroup',project,[1])
            group_uuid = fixture['library'][0]['uuid']
            same('library donor actual UUID',bridge('NoteGroup.getUUID',group),group_uuid)
            reference = reference_owner('create',values=['NoteGroupReference',{'__handle__':group}])
            same('normal reference new history boundary',rpc('sv_new_undo_record'),{'status':'ok'})
            added = bridge('Track.addGroupReference',track,[{'__handle__':reference}])
            check('normal reference actual official index',isinstance(added,(int,float)) and not isinstance(added,bool) and added>=2 and int(added)==added)
            finish(); attached = native('library-ref-attached')['after']; index = int(added)-1
            expected = copy.deepcopy(baseline['tracks']); actual = attached['tracks'][0]['refs'][index]
            same('normal reference target UUID',actual['uuid'],group_uuid)
            same('normal reference target notes',actual['notes'],next(r['notes'] for t in baseline['tracks'] for r in t['refs'] if r['uuid']==group_uuid))
            same('normal reference default offsets',[actual['offset'],actual['pitchOffset']],[0,0])
            expected[0]['refs'].insert(index,actual)
            same('normal reference preserves other model fields',attached['tracks'],expected)
            same('normal reference native count',len(attached['tracks'][0]['refs']),len(baseline['tracks'][0]['refs'])+1)
            same('normal reference history applied',attached['history']['cursor'],1)
            # Release borrowed model handles before history deletes/recreates it.
            for token in reversed(handles): same('free scalar/reference owner',rpc('bridge.free',{'handle':token}),{'freed':True})
            handles.clear(); finish()
            for label,action in (('library-ref-undo','undo'),('library-ref-redo','redo'),('library-ref-undo-final','undo')):
                state = native(label,action)['after']
                same('normal reference '+action+' complete model',state['tracks'],expected if action=='redo' else baseline['tracks'])
                same('normal reference '+action+' TimeAxis',state['timeaxis'],baseline['timeaxis'])
                same('normal reference '+action+' cursor',state['history']['cursor'],int(action=='redo'))
            finish(); rpc('ui.open_project',{'path':str(fixture_path)})
            final = native('scalar-final')['after']; file_projection(final,fixture,check)
            for key in ('tracks','timeaxis','current'): same('restored scalar '+key,final[key],baseline[key])
            same('clean scalar history',[final['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
            needs_restore = False
            for path in (fixture_path,Path(owner['fixture']['source'])): same('scalar source/copy bytes',sha(path),owner['fixture']['sha256'])
            same('bounded scalar survival',process.state(10000),(True,None))
            report.update(status='passed_scalar_name_boundaries',restored=True); return
        if args.product_controls:
            from exercise_product_controls import exercise
            from probe_playback_reads import collect_ranges
            (out/'exercise_product_controls.py').write_bytes((ROOT/'tools/exercise_product_controls.py').read_bytes())
            for source in ('tools/exercise_product_controls.py','sdk/backend/live/sv_rpc_reads.h',
                           'sdk/backend/live/sv_rpc_control.h','sdk/backend/live/sv_rpc_mixer.h'):
                report['sources'][source]=sha(ROOT/source)
            check('product readback helper features',{'playback','timeaxis'}<=set(build['features']))
            gate['ranges'],evidence=collect_ranges(undo_state=True)
            for row in evidence:retain(row['path'])
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            for relative in ('revalidation-20261019/fx-public/static',
                             'revalidation-20261018/selection-controller-v1/navigation-static-v2'):
                directory=ROOT/'captures'/relative;index=retain(directory/'index.json')
                for row in index['functions']:
                    body=retain(directory/(row['label']+'.json'));a,b=int(body['va'],16),int(body['end_va'],16)
                    same('product complete original function',body['bytes_hex'],image[a-0x140000000:b-0x140000000].hex())
                    if not any(r['address']==a for r in gate['ranges']):
                        gate['ranges'].append(dict(label=row['label'],address=a,hex=body['bytes_hex']))
                for row in index['tables']:
                    a=int(row['va'],16);raw=row['bytes_hex']
                    same('product original closure bytes',raw,image[a-0x140000000:a-0x140000000+len(raw)//2].hex())
                    if not any(r['address']==a for r in gate['ranges']):gate['ranges'].append(dict(label='table-'+row['va'],address=a,hex=raw))
            check('bounded product ABI gates',0<len(gate['ranges'])<=64)
            baseline=native('controls-initial')['after'];file_projection(baseline,fixture,check)
            needs_restore=True
            report['limits']=['Representative strict product read/navigation/history/mixer/playback routes on the owned sample. No audible-output, arbitrary concurrency/stale model, allocator failure or all host-method guarantee. Undo/redo C false does not distinguish empty history from internal refusal.']
            report['product_controls']=exercise(bridge,obj,native,rpc,same,check,handles,baseline)
            for token in reversed(handles):same('free product owner',rpc('bridge.free',{'handle':token}),{'freed':True})
            handles.clear();finish();rpc('ui.open_project',{'path':str(fixture_path)})
            final=native('controls-final')['after'];file_projection(final,fixture,check)
            for key in ('tracks','timeaxis','current'):same('restored product '+key,final[key],baseline[key])
            same('clean product history',[final['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
            needs_restore=False
            for path in (fixture_path,Path(owner['fixture']['source'])):same('product source/copy bytes',sha(path),owner['fixture']['sha256'])
            same('bounded product survival',process.state(10000),(True,None))
            report.update(status='passed_strict_product_reads_and_controls',restored=True);return
        if args.structured_bridge or args.rpc_followup or args.owner_publication:
            if args.owner_publication:
                from exercise_owner_publication import exercise
                (out/'exercise_owner_publication.py').write_bytes((ROOT/'tools/exercise_owner_publication.py').read_bytes())
                for source in ('tools/exercise_owner_publication.py','sdk/backend/live/bridge.c','sdk/backend/live/sv_bridge_callbacks.h','sdk/backend/live/sv_rpc_pitch.h'):
                    report['sources'][source]=sha(ROOT/source)
            elif args.rpc_followup:
                from exercise_rpc_followup import exercise
                for source in ('tools/exercise_rpc_followup.py','sdk/backend/live/sv_bridge_callbacks.h','sdk/core/sv_bridge_json.c','sdk/core/sv_rpc_timeaxis.c'):
                    report['sources'][source]=sha(ROOT/source)
            else:
                from exercise_structured_bridge import exercise
                report['sources']['tools/exercise_structured_bridge.py']=sha(ROOT/'tools/exercise_structured_bridge.py')
            report['limits']=['Owned nested JSON through metadata, scale and FX methods; two new verified registrations; fixed native Lua event collectors passed to actual setTimeout. No arbitrary Lua RPC, modal UI, cancellation of native jobs, external audio or arbitrary stale model lifetime support.']
            check('structured oracle helper','structured-bridge' in build['features'])
            if args.rpc_followup or args.owner_publication:check('TimeAxis snapshot helper','timeaxis' in build['features'])
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            for folder in ('bridge-static-v1','callback-error-static-v1','callback-resume-static-v2','callback-stack-static-v2'):
                directory=ROOT/'captures/revalidation-20261020/expanded-capabilities'/folder
                index=retain(directory/'index.json')
                for row in index['functions']:
                    body=retain(directory/(row['label']+'.json'));a,b=int(body['va'],16),int(body['end_va'],16)
                    same('bridge complete original bytes',body['bytes_hex'],image[a-0x140000000:b-0x140000000].hex())
                    if not any(x['address']==a for x in gate['ranges']):
                        gate['ranges'].append(dict(label=row['label'],address=a,hex=body['bytes_hex']))
                for row in index['tables']:gate['ranges'].append(dict(label='table-'+row['va'],address=int(row['va'],16),hex=row['bytes_hex']))
            if args.owner_publication:
                for phase,label in ((1,'set_pitch'),(2,'pitch_invoker')):
                    directory=ROOT/'captures/revalidation-20261018/note-numeric-setters-v1'/('static-v'+str(phase))
                    index=retain(directory/'index.json');body=retain(directory/(label+'.json'))
                    a,b=int(body['va'],16),int(body['end_va'],16)
                    same('pitch original whole function',body['bytes_hex'],image[a-0x140000000:b-0x140000000].hex())
                    gate['ranges'].append(dict(label=label,address=a,hex=body['bytes_hex']))
                    for table in index['tables']:
                        a=int(table['va'],16);raw=table['bytes_hex']
                        same('pitch table original bytes',raw,image[a-0x140000000:a-0x140000000+len(raw)//2].hex())
                        if not any(r['address']==a for r in gate['ranges']):gate['ranges'].append(dict(label='table-'+table['va'],address=a,hex=raw))
                check('bounded owner publication ABI gates',0<len(gate['ranges'])<=64)
            baseline=native('bridge-initial')['after'];file_projection(baseline,fixture,check)
            needs_restore=not args.expect_rpc_defects
            if args.owner_publication:
                report['limits']=['Failed exported-C create/factory response ownership and caller/cold sessions; tune masked actual writes and one existing-group pitch alias with real C readback/history. No multiple-reference propagation claim. Existing ABI reused. No arbitrary concurrency/OOM, all weak-model lifetime, synthesis or vibrato/pitchShift mapping claim.']
                report['owner_publication']=exercise(bridge,obj,native,rpc,same,check,handles,baseline)
            elif args.rpc_followup:
                report['limits']=['Serialized owned sample: complete callback response capacity including long IDs; two legacy singer aliases bind a current-project donor; four TimeAxis mutation routes validate before GUI and preserve SDK errors. No arbitrary installed-voice resolution, concurrent poll, modal UI, audible output or universal host-method coverage.']
                report['rpc_followup']=exercise(native,rpc,same,check,handles,baseline,old=args.expect_rpc_defects)
            else:report['structured_bridge']=exercise(bridge,obj,native,rpc,same,check,handles,diagnose=args.callback_diagnostics)
            for token in reversed(handles):same('free structured owner',rpc('bridge.free',{'handle':token})['freed'],True)
            handles.clear();finish()
            if not args.expect_rpc_defects:rpc('ui.open_project',{'path':str(fixture_path)})
            final=native('bridge-final')['after'];same('structured whole model restored',final['tracks'],baseline['tracks']);file_projection(final,fixture,check)
            if args.rpc_followup or args.owner_publication:same('followup TimeAxis restored',final['timeaxis'],baseline['timeaxis'])
            same('structured clean history',[final['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False]);needs_restore=False
            for path in (fixture_path,Path(owner['fixture']['source'])):same('structured fixture bytes',sha(path),owner['fixture']['sha256'])
            same('structured timers drained/bounded survival',process.state(10000),(True,None))
            status='observed_native_callback_prerequisites' if args.callback_diagnostics else 'passed_owned_structured_bridge_and_native_callbacks'
            if args.rpc_followup:status='observed_rpc_followup_defects' if args.expect_rpc_defects else 'passed_rpc_followup_mutations_and_delivery'
            if args.owner_publication:status='passed_owner_publication_and_real_tune_pitch'
            report.update(status=status,restored=True);return
        if args.native_cores:
            report['limits']=['Independent native audio constructor/ratio/init/release/deleting destructor with a verified diagnostic AudioSource on GUI. No hardware device, playback stream, audible output, concurrent audio or universal core support.']
            check('native cores helper','native-cores' in build['features'])
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            directory=ROOT/'captures/revalidation-20261020/expanded-capabilities/audio-static-v2'
            index=retain(directory/'index.json')
            for row in index['functions']:
                body=retain(directory/(row['label']+'.json'));a,b=int(body['va'],16),int(body['end_va'],16)
                same('native core complete original bytes',body['bytes_hex'],image[a-0x140000000:b-0x140000000].hex())
                gate['ranges'].append(dict(label=row['label'],address=a,hex=body['bytes_hex']))
            directory=ROOT/'captures/revalidation-20261020/layout-remainder/static-v1/functions'
            for label in ('automationAddCore',):
                body=retain(directory/(label+'.json'));a,b=int(body['va'],16),int(body['end_va'],16)
                same('raw Automation add complete bytes',body['bytes_hex'],image[a-0x140000000:b-0x140000000].hex())
                gate['ranges'].append(dict(label=label,address=a,hex=body['bytes_hex']))
            baseline=native('cores-initial')['after'];file_projection(baseline,fixture,check)
            value=native('cores-independent','native-cores');result=value['nativeCores']
            same('independent cores leave full model/history',value['after'],baseline)
            check('independent audio/source callbacks',result['valid'] and result['sourceFrames']==480 and result['sourceRate']==(48000/44100)*44100 and result['initializeCalls']==1 and result['releaseCalls']==1 and result['sourceDestroyCalls']==0)
            p=obj('getProject');axis=obj('getTimeAxis',p);same('direct axis conversion vs official closure',result['blickAt1_25'],bridge('getBlickFromSeconds',axis,[1.25]))
            for token in reversed(handles):same('free core oracle owner',rpc('bridge.free',{'handle':token})['freed'],True)
            handles.clear();finish();final=native('cores-final')['after'];same('native cores final model/history',final,baseline)
            for path in (fixture_path,Path(owner['fixture']['source'])):same('native core fixture bytes',sha(path),owner['fixture']['sha256'])
            same('native cores bounded survival',process.state(10000),(True,None))
            report.update(status='passed_independent_native_audio_and_detached_cores',restored=True);return
        if args.write_scenarios:
            from exercise_write_scenarios import exercise
            report['sources']['tools/exercise_write_scenarios.py']=sha(ROOT/'tools/exercise_write_scenarios.py')
            report['limits']=['Attached Project and NoteGroup scalar metadata insert/remove/clear through official actions; constant five-point simplification to two endpoints with actual undo/redo. No arbitrary data schema, audio or callback support claim.']
            check('write oracle helper','write-scenarios' in build['features'])
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            folders=[ROOT/'captures/revalidation-20261020/nested-bindings/static-v1/functions',
                     ROOT/'captures/revalidation-20261020/expanded-capabilities/write-static-v1']
            for folder in folders:
                index=retain(folder/'index.json')
                for row in index['functions']:
                    body=retain(folder/(row['label']+'.json'));a,b=int(body['va'],16),int(body['end_va'],16)
                    same('write complete original bytes',body['bytes_hex'],image[a-0x140000000:b-0x140000000].hex())
                    if not any(r['address']==a for r in gate['ranges']):gate['ranges'].append(dict(label=row['label'],address=a,hex=body['bytes_hex']))
            for label in ('Automation_simplify_invoker','Automation_simplify_body'):
                body=retain(ROOT/'captures/revalidation-20261020/remaining-catalogue/static-v1/functions'/(label+'.json'))
                a,b=int(body['va'],16),int(body['end_va'],16);same('simplify full original bytes',body['bytes_hex'],image[a-0x140000000:b-0x140000000].hex())
                gate['ranges'].append(dict(label=label,address=a,hex=body['bytes_hex']))
            baseline=native('writes-initial')['after'];file_projection(baseline,fixture,check)
            needs_restore=True
            report['write_scenarios']=exercise(bridge,obj,native,same,check,out)
            for token in reversed(handles):same('free write owner',rpc('bridge.free',{'handle':token})['freed'],True)
            handles.clear();finish();rpc('ui.open_project',{'path':str(fixture_path)})
            final=native('writes-final')['after'];same('writes full model restored',final['tracks'],baseline['tracks']);file_projection(final,fixture,check)
            same('writes clean history',[final['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False]);needs_restore=False
            for path in (fixture_path,Path(owner['fixture']['source'])):same('write fixture bytes',sha(path),owner['fixture']['sha256'])
            same('writes bounded survival',process.state(10000),(True,None))
            report.update(status='passed_attached_metadata_and_reducing_simplify_history',restored=True);return
        if args.catalogue_reads:
            report['limits']=['Scale enums, detached three-argument simplify and two-argument library insertion at first index. Dialog/callback/clipboard APIs are static only; no modal UI opened. No arbitrary stale/async or complete simplifier algorithm proof.']
            check('catalogue oracle helper','catalogue-reads' in build['features'])
            static_path=ROOT/'captures/revalidation-20261020/remaining-catalogue/static-v1/functions'
            static=retain(static_path/'index.json');image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            for item in static['functions']:
                if not item['label'].startswith(('SV_scale','Automation_simplify','Project_addNoteGroup','Project_removeNoteGroup','Project_getNoteGroup','Project_getNumNoteGroupsInLibrary')):continue
                body=retain(static_path/(item['label']+'.json'));a,b=int(body['va'],16),int(body['end_va'],16)
                same('catalogue complete original bytes',body['bytes_hex'],image[a-0x140000000:b-0x140000000].hex())
                if not any(r['address']==a for r in gate['ranges']):gate['ranges'].append(dict(label=item['label'],address=a,hex=body['bytes_hex']))
            registrations=retain(ROOT/'captures/revalidation-20261020/remaining-catalogue/static-v1/registrations.json')
            for name in ('SV.scaleTypes','SV.scaleNotes','Automation.simplify','Project.addNoteGroup','Project.removeNoteGroup'):
                r=registrations['methods'][name];gate['ranges'].append(dict(label=name,address=int(r['table'],16),hex=r['table_hex']))
            baseline=native('catalogue-baseline')['after'];file_projection(baseline,fixture,check)
            p=obj('getProject');track=obj('getTrack',p,[7]);ref=obj('getGroupReference',track,[2]);group=obj('getTarget',ref);curve=obj('getParameter',group,['mouthOpening']);clone=obj('clone',curve)
            scales={}
            for method in ('scaleTypes','scaleNotes'):
                if args.expect_catalogue_errors:bridge(method,error=-32601)
                else:
                    scales[method]=bridge(method);check('nonempty native scale strings',bool(scales[method]) and all(type(x) is str for x in scales[method]))
            if args.expect_catalogue_errors:
                same('old non-native lowercase alias',bridge('pitch2freq',values=[69]),440)
                bridge('simplify',clone,[0,70560000000000,0.01],-32002)
            else:
                bridge('pitch2freq',values=[69],error=-32601)
                simplified=bridge('simplify',clone,[0,70560000000000,0.01]);check('three-arg simplify BOOL',type(simplified) is bool)
                reduced=bridge('getAllPoints',clone)
            same('free detached curve',rpc('bridge.free',{'handle':clone})['freed'],True);handles.remove(clone)
            oracle=native('catalogue-official-oracle','catalogue-oracle')
            oracle_path=out/'official-lua.txt';oracle_text=oracle_path.read_text(encoding='utf8');report['official_lua_output']=dict(path=str(oracle_path),sha256=sha(oracle_path),text=oracle_text)
            lines=oracle_text.splitlines();same('official oracle terminal',lines[-1],'ok')
            if not args.expect_catalogue_errors:
                same('scale types vs official Lua',scales['scaleTypes'],[s[2:] for s in lines if s.startswith('T\t')])
                same('scale notes vs official Lua',scales['scaleNotes'],[s[2:] for s in lines if s.startswith('N\t')])
                same('simplify BOOL vs official Lua',simplified,next(s[2:] for s in lines if s.startswith('S\t'))=='true')
                same('simplify owned points vs official Lua',reduced,[[int(s.split('\t')[1]),float(s.split('\t')[2])] for s in lines if s.startswith('P\t')])
            same('detached clone leaves attached model',oracle['after']['tracks'],baseline['tracks']);same('detached clone leaves history',oracle['after']['history'],baseline['history'])
            def library_ids():
                count=bridge('getNumNoteGroupsInLibrary',p);uuids=[]
                for index in range(count):
                    h=obj('getNoteGroup',p,[index+1]);uuids.append(bridge('getUUID',h));same('free library read',rpc('bridge.free',{'handle':h})['freed'],True);handles.remove(h)
                return uuids
            initial=library_ids();same('library initial file UUID order',initial,[g['uuid'] for g in fixture['library']])
            fresh=obj('create',values=['NoteGroup']);uuid=bridge('NoteGroup.getUUID',fresh);check('fresh group UUID',uuid not in initial)
            if args.expect_catalogue_errors:
                bridge('addNoteGroup',p,[{'__handle__':fresh},1],-32002)
                same('free refused group',rpc('bridge.free',{'handle':fresh})['freed'],True);handles.remove(fresh)
            else:
                needs_restore=True;bridge('newUndoRecord',p)
                same('two-arg first library index',bridge('addNoteGroup',p,[{'__handle__':fresh},1]),1)
                same('free transferred group',rpc('bridge.free',{'handle':fresh})['freed'],True);handles.remove(fresh)
                same('library inserted UUID order',library_ids(),[uuid]+initial)
                state=native('catalogue-inserted')['after'];same('library insert attached model unchanged',state['tracks'],baseline['tracks']);same('library insert history cursor',state['history']['cursor'],1)
                for i,action in enumerate(('undo','redo','undo')):
                    state=native('catalogue-history-'+str(i),action)['after'];same('library history attached model',state['tracks'],baseline['tracks']);same('library history cursor',state['history']['cursor'],int(action=='redo'))
                    same('library history UUID order',library_ids(),[uuid]+initial if action=='redo' else initial)
            for token in reversed(handles):same('free catalogue owner',rpc('bridge.free',{'handle':token})['freed'],True)
            handles.clear();finish()
            if needs_restore:rpc('ui.open_project',{'path':str(fixture_path)})
            final=native('catalogue-final')['after'];same('catalogue complete attached model',final['tracks'],baseline['tracks']);file_projection(final,fixture,check)
            same('catalogue restored clean history',[final['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False]);needs_restore=False
            for path in (fixture_path,Path(owner['fixture']['source'])):same('catalogue fixture bytes',sha(path),owner['fixture']['sha256'])
            same('catalogue bounded survival',process.state(10000),(True,None))
            report.update(status='observed_old_catalogue_registration_errors' if args.expect_catalogue_errors else 'passed_catalogue_scales_and_optional_mutations',restored=True);return
        if args.nested_bindings:
            report['limits']=['Read-only concrete inherited index registration and official Lua lookup; abstract ScriptableNestedObject alias is static only. No metadata writes, new history semantics, stale receiver or audio proof.']
            static_path=ROOT/'captures/revalidation-20261020/nested-bindings/static-v1/functions'
            static=retain(static_path/'index.json');image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            for item in static['functions']:
                body=retain(static_path/(item['label']+'.json'));a,b=int(body['va'],16),int(body['end_va'],16)
                same('nested complete original bytes',body['bytes_hex'],image[a-0x140000000:b-0x140000000].hex())
                gate['ranges'].append(dict(label=item['label'],address=a,hex=body['bytes_hex']))
            for item in static['tables']:gate['ranges'].append(dict(label=item['va'],address=int(item['va'],16),hex=item['bytes_hex']))
            baseline=native('nested-baseline')['after'];file_projection(baseline,fixture,check)
            roots=rpc('bridge.root')
            for row in roots.values():handles.append(row['__handle__'])
            p=roots['project']['__handle__'];editor=roots['mainEditor']['__handle__'];arr=roots['arrangement']['__handle__']
            track=obj('getTrack',p,[1]);mixer=obj('getMixer',track)
            target_track=obj('getTrack',p,[7]);ref=obj('getGroupReference',target_track,[2]);group=obj('getTarget',ref)
            note=obj('getNote',group,[1]);retakes=obj('getRetakes',note)
            expected=[]
            for handle in (mixer,retakes):
                if args.expect_nested_errors:
                    failure=bridge('getIndexInParent',handle,error=-32005)
                    check('old wrong closure invocation failed',bool(failure['message']))
                else:
                    value=bridge('getIndexInParent',handle);check('correct inherited index numeric',type(value) is int);expected.append(value)
            absent=[p,roots['playback']['__handle__'],editor,arr,obj('getTimeAxis',p),obj('getNavigation',editor),obj('getSelection',editor),obj('getSelection',arr)]
            if not args.expect_nested_errors:
                for handle in absent:
                    failure=bridge('getIndexInParent',handle,error=-32601)
                    check('unregistered method refused before native call','unknown method' in failure['message'])
            oracle=native('nested-official-oracle','nested-oracle',nested_expected=expected if expected else None)
            oracle_path=out/'official-lua.txt';oracle_text=oracle_path.read_text(encoding='utf8')
            report['official_lua_output']={'path':str(oracle_path),'sha256':sha(oracle_path),'text':oracle_text}
            check('official Lua completed',oracle_text.endswith('\nok'))
            if expected:same('independent Lua indices',oracle_text,f'm={expected[0]}\nr={expected[1]}\nok')
            same('official Lua read-only model/history',{k:v for k,v in oracle['after'].items() if k!='sessionActive'},{k:v for k,v in baseline.items() if k!='sessionActive'})
            for token in reversed(handles):same('free nested owner',rpc('bridge.free',{'handle':token})['freed'],True)
            handles.clear();finish();final=native('nested-final')['after']
            same('nested complete model/history unchanged',final,baseline);file_projection(final,fixture,check)
            for path in (fixture_path,Path(owner['fixture']['source'])):same('nested source/copy bytes',sha(path),owner['fixture']['sha256'])
            same('nested bounded survival',process.state(10000),(True,None))
            report.update(status='observed_old_inherited_index_errors' if args.expect_nested_errors else 'passed_nested_index_catalogue_and_official_lua',restored=True);return
        if args.installed_singers:
            report['voice_properties']=args.voice_properties
            report['limits']=['Registered preferred initialized local versions, not a fresh license validation. Language/range are descriptive entry metadata, not effective phoneme language or synthesis bounds. Missing range remains empty. No account/cache operations or catalogue fallback.']
            check('helper installed C exports', 'installed-singers' in build['features'])
            previous=retain(args.inventory_live/'report.json')
            same('native inventory completed',previous['status'],'passed')
            prior_request=retain(previous['steps'][0]['request'])
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            gate['ranges']=copy.deepcopy(prior_request['ranges'])
            formatter=retain(ROOT/'captures/revalidation-20261019/inventory-source/version-format-static-20261020/versionFormat.json')
            gate['ranges'].append(dict(label='versionFormat',address=int(formatter['va'],16),hex=formatter['bytes_hex']))
            for row in gate['ranges']:
                a=row['address']-0x140000000
                same('inventory complete original bytes '+row['label'],row['hex'],image[a:a+len(row['hex'])//2].hex())
            if args.voice_properties:
                for folder in ('voice-properties-static-v1','voice-properties-static-v2'):
                    directory=ROOT/'captures/revalidation-20261020/expanded-capabilities'/folder
                    index=retain(directory/'index.json')
                    for row in index['functions']:
                        body=retain(directory/(row['label']+'.json'));a,b=int(body['va'],16),int(body['end_va'],16)
                        same('voice properties complete original bytes',body['bytes_hex'],image[a-0x140000000:b-0x140000000].hex())
                        if not any(r['address']==a for r in gate['ranges']):gate['ranges'].append(dict(label=row['label'],address=a,hex=body['bytes_hex']))
            if args.inventory_observe:
                observed=native('inventory-observation');baseline=observed['before'];same('inventory observation unchanged',observed['after'],baseline);file_projection(baseline,fixture,check)
                report.update(status='observed_locked_inventory_header',manager_count=baseline['voiceInventory']['count'],restored=True);return
            physical=retain(args.expected_voices)
            same('independent metadata decoded',physical['status'],'physical_metadata_decoded')
            expected=[]
            for row in physical['voices']:
                same('metadata file unchanged',sha(row['metadata_path']),row['sha256'])
                properties={'language':'','pitchRange':''}
                if args.voice_properties:
                    same('one independent metadata match',len(row['catalogue_matches']),1)
                    meta=row['catalogue_matches'][0];same('metadata description hash',sha(meta['path']),meta['sha256']);description=retain(meta['path'])
                    properties={'language':','.join(description['languages']),'pitchRange':description['pitchRange']}
                expected.append({**{k:row[k] for k in ('name','vendor','version')},**properties,'vdbUri':row['name']})
            check('nonempty independent expected names',bool(expected) and len({r['name'] for r in expected})==len(expected))
            report['expected_installed']=expected
            observed=native('installed-read')
            baseline=observed['before']
            same('installed read complete model/history unchanged',observed['after'],baseline)
            file_projection(baseline,fixture,check)
            result=observed['workerInstalledSingers']
            same('actual worker C installed count',result['count'],len(expected))
            same('installed C argument errors',[result[k] for k in ('nullStatus','zeroStatus','negativeStatus')],[-2,-3,-3])
            same('invalid C output preserved',result['invalidBufferHex'],'a5'*480)
            for scan in result['scans']:
                capacity=scan['capacity'];count=len(expected)
                if capacity<count:
                    same('installed capacity refusal',scan['status'],-7)
                    same('installed refused output preserved',scan['bufferHex'],'a5'*(capacity*480))
                else:
                    same('installed C scan count',scan['status'],count)
                    same('installed C vs independent metadata',sorted(scan['items'],key=lambda r:r['name']),sorted(expected,key=lambda r:r['name']))
                    encoded=b''.join(b''.join(item[k].encode('utf-8').ljust(n,b'\0') for k,n in zip(('name','vendor','version','language','pitchRange','vdbUri'),(64,64,32,32,32,256))) for item in scan['items'])
                    same('installed C complete buffer/tail',scan['bufferHex'],(encoded+b'\xa5'*((capacity-count)*480)).hex())
            wire=rpc('sv_list_installed_singers')
            same('installed RPC count',wire['count'],len(expected))
            expected_wire=[{('lang' if k=='language' else k):v for k,v in row.items()} for row in expected]
            same('installed RPC vs independent metadata',sorted(wire['singers'],key=lambda r:r['name']),sorted(expected_wire,key=lambda r:r['name']))
            project=rpc('sv_list_singers')
            project_names={descriptor['database']['name'] for track in fixture['tracks'] for descriptor in [track['mainRef']]+track['groups'] if descriptor['database']['name']}
            same('project RPC remains project bindings',{r['name'] for r in project['singers']},project_names)
            check('sample project bindings differ from installed inventory',project_names.isdisjoint({r['name'] for r in expected}))
            finish();final=native('installed-final')['after']
            same('inventory RPC and C preserve full model/history',final,baseline)
            for path in (fixture_path,Path(owner['fixture']['source'])):same('inventory source/copy bytes',sha(path),owner['fixture']['sha256'])
            same('inventory survival',process.state(10000),(True,None))
            report.update(status='passed_installed_singers_c_and_rpc',restored=True);return
        if args.admission_roots:
            report['limits']=['Read-only Arrangement root/typed selection and first main Ref instrumental flag; native wrappers freed. No new deletion, pending edit, multiple window, stale/ABA, paint or audio proof.']
            static_path=ROOT/'captures/revalidation-20261019/sdk-admission/static/methods'
            static=retain(static_path/'index.json');image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            for item in static['functions']:
                body=retain(static_path/(item['label']+'.json'));a,b=int(body['va'],16),int(body['end_va'],16)
                same('root complete original bytes',body['bytes_hex'],image[a-0x140000000:b-0x140000000].hex())
                gate['ranges'].append(dict(label=item['label'],address=a,hex=body['bytes_hex']))
            for item in static['tables']:gate['ranges'].append(dict(label=item['va'],address=int(item['va'],16),hex=item['bytes_hex']))
            baseline=native('admission-baseline')['after'];file_projection(baseline,fixture,check)
            roots=rpc('bridge.root')
            for row in roots.values():
                check('root handle present',isinstance(row,dict) and row.get('__handle__',0)>0)
                handles.append(row['__handle__'])
            same('Arrangement native type',roots['arrangement']['__type__'],'ArrangementView')
            selection=bridge('getSelection',roots['arrangement']['__handle__'])
            handles.append(selection['__handle__']);same('Arrangement selection type',selection['__type__'],'ArrangementSelectionState')
            track=obj('getTrack',roots['project']['__handle__'],[1]);ref=obj('getGroupReference',track,[1])
            same('instrumental flag vs source',bridge('isInstrumental',ref),fixture['tracks'][0]['mainRef']['isInstrumental'])
            for token in reversed(handles):same('free admission owner',rpc('bridge.free',{'handle':token})['freed'],True)
            handles.clear();finish();final=native('admission-final')['after']
            same('admission complete model/history unchanged',final,baseline);file_projection(final,fixture,check)
            for path in (fixture_path,Path(owner['fixture']['source'])):same('admission source/copy bytes',sha(path),owner['fixture']['sha256'])
            report.update(status='passed_current_admission_roots',restored=True);return
        if args.legacy_wrapper:
            report['limits']=['Legacy wrapper probe/project path and read-only chain; cleanup control-flow/release counts verified offline, no live per-destructor/refcount trace. No arbitrary raw receiver, multiple document/ABA or universal lifetime claim.']
            static_path=ROOT/'captures/revalidation-20261019/binding-wrapper/static'
            static=retain(static_path/'index.json');image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            for item in static['functions']:
                body=retain(static_path/(item['label']+'.json'));a,b=int(body['va'],16),int(body['end_va'],16)
                same('legacy complete original bytes',body['bytes_hex'],image[a-0x140000000:b-0x140000000].hex())
                gate['ranges'].append(dict(label=item['label'],address=a,hex=body['bytes_hex']))
            for item in static['tables']:gate['ranges'].append(dict(label=item['va'],address=int(item['va'],16),hex=item['bytes_hex']))
            method_table=retain(ROOT/'captures/revalidation-20261019/binding-wrapper/method-table.json')
            gate['ranges'].append(dict(label='SV.getProject method prefix',address=int(method_table['table'],16),hex=method_table['bytes_hex']))
            baseline=native('legacy-baseline')['after'];file_projection(baseline,fixture,check)
            needs_restore=True
            wire=rpc('session.wire');same('legacy wired',wire['ok'],True)
            p=rpc('invoke.chain',{'steps':'SV.getProject;probe'})['steps'][-1]
            same('legacy document direct',int(p['doc'],16),int(wire['document'],16))
            same('legacy project direct',int(p['p2718'],16),int(wire['project'],16))
            same('legacy native weak cell',int(p['raw'],16),int(wire['project'],16))
            c=rpc('invoke.chain',{'steps':'cast.self=@raw='+wire['project']})['steps'][0]
            same('legacy cast cell and native unwrap',[int(c[k],16) for k in ('value','unwrapped')],[int(wire['project'],16)]*2)
            check('legacy cast handle/cell present',all(int(c[k],16) for k in ('h','cell')))
            for label in ('before-limit','after-limit'):
                text=rpc('invoke.chain',{'steps':'SV.getProject;Project.getFileName'})['steps'][-1]
                same('legacy native string JSON '+label,text['value'],baseline['path'])
                if label=='before-limit':
                    error=rpc('invoke.chain',{'steps':';'.join(['SV.getProject']+['SV.getProject:self=@sv']*34)},error=-32001)
                    check('legacy bounded output error','too large' in error['message'])
            info=rpc('sv_get_project_info')
            duration=rpc('invoke.chain',{'steps':'SV.getProject;Project.getDuration'})['steps'][-1]
            same('legacy signed64 duration',duration['value'],info['durationBlick'])
            finish();final=native('legacy-final')['after'];same('legacy complete model/history restore',final,baseline)
            file_projection(final,fixture,check)
            for path in (fixture_path,Path(owner['fixture']['source'])):same('legacy source/copy bytes',sha(path),owner['fixture']['sha256'])
            needs_restore=False;report.update(status='passed_production_legacy_wrapper',restored=True);return
        if args.note_pitch_conversion:
            report['limits']=['Attached sample Note; C double pitch truncation at lower/upper boundaries, shared bare/group path, one actual refusal and history. No string/bool/INT64 wrapping, stale, arbitrary receiver or audio proof. Mock wire time conversion checked offline separately.']
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            static_path=ROOT/'captures/revalidation-20261019/note-pitch-conversion/static'
            static=retain(static_path/'index.json')
            for item in static['functions']:
                body=retain(static_path/(item['label']+'.json'));a,b=int(body['va'],16),int(body['end_va'],16)
                same('pitch complete original bytes',body['bytes_hex'],image[a-0x140000000:b-0x140000000].hex())
                gate['ranges'].append(dict(label=item['label'],address=a,hex=body['bytes_hex']))
            for item in static['tables']:gate['ranges'].append(dict(label=item['va'],address=int(item['va'],16),hex=item['bytes_hex']))
            baseline=native('pitch-baseline')['after'];file_projection(baseline,fixture,check)
            same('pitch clean baseline',[baseline['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
            ti,ri,target=next((ti,ri,r) for ti,t in enumerate(baseline['tracks']) for ri,r in enumerate(t['refs']) if ri>0 and r['notes'] and 0<r['notes'][0]['pitch']<127)
            uuid=target['uuid'];report['pitch_case']=dict(track=ti,ref=ri,uuid=uuid,index=0,original=target['notes'][0]['pitch'])
            def pitch_state(label,state,value=None):
                expected=copy.deepcopy(baseline)
                if value is not None:
                    for track in expected['tracks']:
                        for ref in track['refs']:
                            if ref['uuid']==uuid:ref['notes'][0]['pitch']=value
                same(label+' complete model/current/path',{k:v for k,v in state.items() if k not in ('history','sessionActive')},{k:v for k,v in expected.items() if k not in ('history','sessionActive')})
                same(label+' cursor/dirty',[state['history'][k] for k in ('cursor','stampMismatch')],[int(value is not None),value is not None])
                if value is not None:same(label+' one transaction',state['history']['count'],1)
            needs_restore=True
            for label,in_group,value,integer in (('bare',False,-0.5,0),('group',True,127.5,127)):
                q=dict(operation='set',track=ti,ref=ri,index=0,field='pitch',value=value,inGroup=in_group)
                v=native('pitch-'+label,'note',note_write=q,wanted=-3 if args.expect_pitch_rejection else 0,explicit=in_group)
                pitch_state(label,v['after'],None if args.expect_pitch_rejection else integer)
                same('pitch caller session',v['noteWrite']['activeAfterCall'],in_group)
                if not args.expect_pitch_rejection:
                    for i,(action,changed) in enumerate((('undo',False),('redo',True),('undo',False))):
                        pitch_state(label+action,native('pitch-'+label+'-'+str(i)+'-'+action,action)['after'],integer if changed else None)
                rpc('ui.open_project',{'path':str(fixture_path)})
                clean=native('pitch-'+label+'-clean')['after'];pitch_state(label+' clean',clean)
                same('pitch clean history',[clean['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
            ph=obj('getProject');th=obj('getTrack',ph,[ti+1]);rh=obj('getGroupReference',th,[ri+1]);gh=obj('getTarget',rh);nh=obj('getNote',gh,[1])
            same('official pitch UUID',bridge('getUUID',gh),uuid)
            bridge('setPitch',nh,[-0.5]);same('official truncates negative fraction',bridge('getPitch',nh),0)
            for token in reversed(handles):same('free pitch owner',rpc('bridge.free',{'handle':token})['freed'],True)
            handles.clear();finish();pitch_state('official',native('pitch-official')['after'],0)
            for i,(action,changed) in enumerate((('undo',False),('redo',True),('undo',False))):
                pitch_state('official '+action,native('pitch-official-'+str(i)+'-'+action,action)['after'],0 if changed else None)
            rejected=native('pitch-rejected','note',note_write=dict(operation='set',track=ti,ref=ri,index=0,field='pitch',value=128),wanted=-3)
            same('pitch refusal preserves model/history',rejected['before'],rejected['after'])
            rpc('ui.open_project',{'path':str(fixture_path)})
            final=native('pitch-final')['after'];pitch_state('final',final);file_projection(final,fixture,check)
            same('pitch final clean history',[final['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
            for path in (fixture_path,Path(owner['fixture']['source'])):same('pitch source/copy bytes',sha(path),owner['fixture']['sha256'])
            needs_restore=False;report.update(status='observed_old_C_pitch_rejection' if args.expect_pitch_rejection else 'passed_production_C_pitch_conversion',restored=True);return
        if args.note_onset_signed:
            report['limits']=['Attached first Note of a sample group under a positive-offset Ref; bare/group C setter and official closure with signed local onset. Duration0 refusal retained. No arbitrary overflow, stale, pending or complete UI/render proof.']
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            static_path=ROOT/'captures/revalidation-20261019/note-onset-signed/static'
            static=retain(static_path/'index.json')
            for item in static['functions']:
                body=retain(static_path/(item['label']+'.json'));a,b=int(body['va'],16),int(body['end_va'],16)
                same('complete signed-onset original bytes',body['bytes_hex'],image[a-0x140000000:b-0x140000000].hex())
                gate['ranges'].append(dict(label=item['label'],address=a,hex=body['bytes_hex']))
            for item in static['tables']:
                gate['ranges'].append(dict(label=item['va'],address=int(item['va'],16),hex=item['bytes_hex']))
            baseline=native('onset-baseline')['after'];file_projection(baseline,fixture,check)
            same('clean onset baseline',[baseline['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
            ti,ri,target=next((ti,ri,r) for ti,t in enumerate(baseline['tracks']) for ri,r in enumerate(t['refs']) if ri>0 and r['offset']>0 and r['notes'])
            uuid=target['uuid'];original=target['notes'][0]['onset'];requested=-16
            report['onset_case']=dict(track=ti,ref=ri,uuid=uuid,index=0,original=original,requested=requested,ref_offset=target['offset'])
            def onset_state(label,state,changed=False):
                expected=copy.deepcopy(baseline)
                if changed:
                    for track in expected['tracks']:
                        for ref in track['refs']:
                            if ref['uuid']==uuid:ref['notes'][0]['onset']=requested
                same(label+' complete model/current/path',{k:v for k,v in state.items() if k not in ('history','sessionActive')},{k:v for k,v in expected.items() if k not in ('history','sessionActive')})
                same(label+' history cursor/dirty',[state['history'][k] for k in ('cursor','stampMismatch')],[int(changed),changed])
            needs_restore=True
            for label,in_group in (('bare',False),('group',True)):
                query=dict(operation='set',track=ti,ref=ri,index=0,field='onset',value=requested,inGroup=in_group)
                value=native('onset-'+label,'note',note_write=query,wanted=-3 if args.expect_onset_rejection else 0,explicit=in_group)
                onset_state(label,value['after'],not args.expect_onset_rejection)
                same('C setter session ownership',value['noteWrite']['activeAfterCall'],in_group)
                if not args.expect_onset_rejection:
                    for i,(action,changed) in enumerate((('undo',False),('redo',True),('undo',False))):
                        onset_state(label+action,native('onset-'+label+'-'+str(i)+'-'+action,action)['after'],changed)
                rpc('ui.open_project',{'path':str(fixture_path)})
                clean=native('onset-'+label+'-clean')['after'];onset_state(label+' clean',clean)
                same('clean C onset history',[clean['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
            ph=obj('getProject');th=obj('getTrack',ph,[ti+1]);rh=obj('getGroupReference',th,[ri+1]);gh=obj('getTarget',rh);nh=obj('getNote',gh,[1])
            same('official group UUID',bridge('getUUID',gh),uuid)
            same('official onset before',bridge('getOnset',nh),original)
            bridge('setOnset',nh,[requested]);same('official negative onset readback',bridge('getOnset',nh),requested)
            for token in reversed(handles):same('release onset observation owner',rpc('bridge.free',{'handle':token})['freed'],True)
            handles.clear();finish();onset_state('official',native('onset-official')['after'],True)
            for i,(action,changed) in enumerate((('undo',False),('redo',True),('undo',False))):
                onset_state('official '+action,native('onset-official-'+str(i)+'-'+action,action)['after'],changed)
            rejected=native('duration-zero','note',note_write=dict(operation='set',track=ti,ref=ri,index=0,field='duration',value=0),wanted=-3)
            onset_state('duration refusal',rejected['after'])
            same('duration refusal whole history',rejected['after']['history'],rejected['before']['history'])
            rpc('ui.open_project',{'path':str(fixture_path)})
            clean=native('onset-final')['after'];file_projection(clean,fixture,check);onset_state('final',clean)
            same('final clean history',[clean['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
            for path in (fixture_path,Path(owner['fixture']['source'])):same('final source/copy bytes',sha(path),owner['fixture']['sha256'])
            needs_restore=False
            report.update(status='observed_old_C_onset_rejection' if args.expect_onset_rejection else 'passed_production_C_signed_onset',restored=True)
            return
        if args.null_result:
            report['limits'] = ['Read-only missing/present UUID lookup and native result cleanup; no new mutation/history claim.']
            static = retain(ROOT/'captures/revalidation-20261019/null-result/static/report.json')
            same('null static gate', static['status'], 'passed_static_null_result')
            image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            for row in static['ranges']:
                same('original null ABI bytes', row['hex'], image[row['address']-0x140000000:row['address']-0x140000000+len(row['hex'])//2].hex())
            gate['ranges'] = static['ranges']
            value = native('null-baseline'); baseline = value['after']
            file_projection(baseline, fixture, check)
            same('baseline read preserves model/history', value['before'], baseline)
            ph = obj('getProject')
            missing = '00000000-0000-0000-0000-000000000000'
            check('missing UUID absent in fixture', all(g['uuid'] != missing for g in fixture['library']))
            same('missing UUID is JSON null', bridge('getNoteGroup', ph, [missing]), None)
            expected = fixture['library'][0]['uuid']
            gh = obj('getNoteGroup', ph, [expected])
            same('subsequent UUID hit identity', bridge('getUUID', gh), expected)
            for token in reversed(handles): same('free null lookup owner', rpc('bridge.free', {'handle': token})['freed'], True)
            handles.clear(); finish()
            same('complete C model/history unchanged', native('null-final')['after'], baseline)
            for path in (fixture_path, Path(owner['fixture']['source'])):
                same('final fixture bytes', sha(path), owner['fixture']['sha256'])
            report.update(status='passed_deployed_null_result', restored=True)
            save(); print(json.dumps(dict(status=report['status'], restored=True))); return 0
        if args.batch_notes or args.note_rpc:
            report['limits'] = ['Batch insertion through production C setters/factory and one host transaction; historical alias inserts new notes.',
                                'No atomic rollback promise after native insertion/cleanup failure, concurrent or OOM proof. Legacy magnitude-based time conversion retained; explicit blick is exact integer.']
            image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            same('Note collection image', sha(ROOT/'captures/synthv-unpacked-fixed.exe'), 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
            for phase in range(1, 8):
                directory = ROOT/'captures/revalidation-20261018/note-collection-setters-v1'/('static-v'+str(phase))
                index = retain(directory/'index.json')
                same('Note authoritative database', Path(index['idb_path']).resolve(), ROOT/'captures/synthv-unpacked-fixed.exe.i64')
                for entry in index['functions']:
                    body = retain(directory/(entry['label']+'.json')); a,b=int(body['va'],16),int(body['end_va'],16)
                    same('Note whole function original bytes',body['bytes_hex'],image[a-0x140000000:b-0x140000000].hex())
                    if not any(x['address']==a for x in gate['ranges']):gate['ranges'].append(dict(label=body['label'],address=a,hex=body['bytes_hex']))
                for table in index.get('tables',[]):
                    a=int(table['va'],16);body=table['bytes_hex']
                    same('Note whole table original bytes',body,image[a-0x140000000:a-0x140000000+len(body)//2].hex())
                    if not any(x['address']==a for x in gate['ranges']):gate['ranges'].append(dict(label='table-'+table['va'],address=a,hex=body))
        if args.note_rpc:
            report['limits']=['Single-note edit/remove wire path; existing public C setters retain one boundary per field.',
                              'Full input validation precedes mutation; late SDK failures report completed calls and possible mutation without rollback promise.',
                              'One shared sample group, preserved ordering; no arbitrary collision/reentrant/stale lifetime proof.']
            prior=retain(ROOT/'captures/revalidation-20261019/batch-notes-json/live/report.json')
            same('retained C baseline',prior['status'],'passed_deployed_batch_notes_rpc')
            for name in ('sv_access.c','sv_scalar_setters.cpp','sv_track.c','sv_layout.h','sv_internal.h'):
                path='sdk/backend/live/'+name
                if args.thunk_errors and name=='sv_layout.h':
                    from audit_c_abi_ida import without_comments
                    import re
                    frozen=ROOT/'captures/revalidation-20261019/batch-notes-json/playback-boundary-v1/sources'/path
                    same('retained Note header',sha(frozen),prior['sources'][path])
                    text=without_comments((ROOT/path).read_text(encoding='utf8'))
                    begin=text.index('#define SV_ENV_FIELD_LUA_STATE')
                    end=text.index(';',text.index('typedef int (*SvHostLuaPCallKFn)',begin))+1
                    added=text[begin:end]
                    same('only new runtime macros',re.findall(r'^#define\s+(\w+)',added,re.M),[
                        'SV_ENV_FIELD_LUA_STATE','SV_LUA_FIELD_STATUS','SV_VA_LUA_CHECK_STACK',
                        'SV_VA_LUA_GET_TOP','SV_VA_LUA_SET_TOP','SV_VA_LUA_PUSH_C_CLOSURE',
                        'SV_VA_LUA_PUSH_LIGHT_USERDATA','SV_VA_LUA_TO_USERDATA','SV_VA_LUA_CALL_K','SV_VA_LUA_PCALL_K'])
                    tokens=lambda s:re.findall(r'\w+|[^\w\s]',s)
                    same('existing header execution tokens unchanged',tokens(text[:begin]+text[end:]),tokens(without_comments(frozen.read_text(encoding='utf8'))))
                else:
                    same('unchanged Note C consumer',sha(ROOT/path),prior['sources'][path])
            for domain in ('note-numeric-setters-v1','note-text-setters-v1'):
                for phase in (1,2):
                    directory=ROOT/'captures/revalidation-20261018'/domain/('static-v'+str(phase))
                    index=retain(directory/'index.json')
                    same('Note scalar authoritative database',Path(index['idb_path']).resolve(),ROOT/'captures/synthv-unpacked-fixed.exe.i64')
                    for entry in index['functions']:
                        body=retain(directory/(entry['label']+'.json'));a,b=int(body['va'],16),int(body['end_va'],16)
                        same('Note scalar original whole bytes',body['bytes_hex'],image[a-0x140000000:b-0x140000000].hex())
                        if not args.thunk_errors and not any(x['address']==a for x in gate['ranges']):gate['ranges'].append(dict(label=body['label'],address=a,hex=body['bytes_hex']))
                    for table in index.get('tables',[]):
                        a=int(table['va'],16);body=table['bytes_hex']
                        same('Note scalar original table bytes',body,image[a-0x140000000:a-0x140000000+len(body)//2].hex())
                        if not args.thunk_errors and not any(x['address']==a for x in gate['ranges']):gate['ranges'].append(dict(label='table-'+table['va'],address=a,hex=body))
            if args.thunk_errors:
                report['limits'].append('Protected wrong-self/index/String rejection and subsequent normal Curve getter; no arbitrary stale pointer, SEH, OOM or async/yield proof.')
                # Reuse unchanged Note leaf evidence; loaded gates cover the new
                # shared boundary rather than repeating all original leaf gates.
                directory=ROOT/'captures/revalidation-20261019/thunk-errors-static/ida-api-v2'
                capture=retain(directory/'report.json')
                same('error boundary static capture',capture['status'],'passed_static_thunk_error_and_frame_capture')
                same('error boundary authoritative IDB',Path(capture['idb']).resolve(),ROOT/'captures/synthv-unpacked-fixed.exe.i64')
                same('error boundary image hash',sha(ROOT/'captures/synthv-unpacked-fixed.exe'),capture['image_sha256'])
                gate['ranges']=[]
                for row in capture['functions']:
                    same('whole captured boundary hash',sha(row['path']),row['sha256'])
                    body=retain(row['path']);a,b=int(body['va'],16),int(body['end_va'],16)
                    same('whole boundary original bytes',body['bytes_hex'],image[a-0x140000000:b-0x140000000].hex())
                    gate['ranges'].append(dict(label=row['label'],address=a,hex=body['bytes_hex']))
                for row in capture['data']:
                    a=int(row['va'],16);body=row['bytes_hex']
                    same('boundary metadata original bytes',body,image[a-0x140000000:a-0x140000000+len(body)//2].hex())
                    gate['ranges'].append(dict(label=row['label'],address=a,hex=body))
            baseline=native('note-rpc-baseline')['after'];file_projection(baseline,fixture,check)
            same('initial note RPC history',[baseline['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
            if args.thunk_errors:
                ph=obj('getProject')
                gi,ci,control=next((gi,ci,c) for gi,g in enumerate(fixture['library']) for ci,c in enumerate(g['pitchControls']) if c['type']=='curve')
                gh=obj('getNoteGroup',ph,[gi+1]);same('file group identity',bridge('getUUID',gh),fixture['library'][gi]['uuid'])
                ch=obj('getPitchControl',gh,[ci+1])
                expected=struct.unpack('<f',struct.pack('<f',control['pitch']))[0]
                same('normal Curve pitch',bridge('getPitch',ch),expected)
                for method,receiver,values in [('PitchControlPoint.getPitch',ch,[]),
                                               ('NoteGroup.getPitchControl',gh,[0]),
                                               ('NoteGroup.getPitchControl',gh,['错误 🎵'])]:
                    failure=bridge(method,receiver,values,error=-32005)
                    check('host rejection returned INTERNAL','invoke rc=-99 ' in failure['message'])
                    same('subsequent normal Curve call',bridge('getPitch',ch),expected)
                for token in reversed(handles):same('free rejection receiver',rpc('bridge.free',dict(handle=token))['freed'],True)
                handles.clear();finish()
                same('errors preserve full C model/history',native('thunk-errors-clean')['after'],baseline)
            ti,ri=next((i,r) for i,t in enumerate(baseline['tracks']) for r,g in enumerate(t['refs']) if g['notes'])
            group=baseline['tracks'][ti]['refs'][ri];original=group['notes'][0];indices=dict(track=ti,ref=ri,note=0)
            needs_restore=True
            for method,params in [('sv_edit_note',dict(**indices,lyrics='must not apply',duration=0)),
                                  ('sv_edit_note',dict(**indices,pitch='60',lyrics='must not apply')),
                                  ('sv_edit_note',dict(**indices,onset=9223372036854775807)),
                                  ('sv_remove_note',dict(indices,noteShadow=dict(note=0),track=4294967296))]:
                rpc(method,params,-32602)
            same('note refusals session complete',rpc('session.status')['active'],False)
            same('note refusals preserve complete model/history',native('note-rpc-refused')['after'],baseline)
            patch=dict(pitch=60.25,onset=original['onset']+1,duration=original['duration']-1,
                       lyrics='歌 "\\\n🎵 {note} '+('long text '*40),phonemes='t a '*80)
            result=rpc('sv_edit_note',dict(**indices,**patch),escape_key='lyrics')
            same('edit actual remaining count',result,dict(status='ok',noteIndex=0,remaining=len(group['notes'])))
            same('implicit edit notifications complete',rpc('session.status')['active'],False)
            def projected(delta=None,remove=False):
                tracks=copy.deepcopy(baseline['tracks'])
                for t in tracks:
                    for g in t['refs']:
                        if g['uuid']!=group['uuid']:continue
                        if remove:del g['notes'][0]
                        elif delta:g['notes'][0].update(delta)
                return tracks
            expected=projected(dict(patch,pitch=int(patch['pitch'])))
            changed=native('note-rpc-changed')['after'];same('five fields C readback/all occurrences',changed['tracks'],expected)
            same('per-field C edit transactions',[changed['history'][k] for k in ('count','cursor','stampMismatch')],[5,5,True])
            for label,method,key,dirty in [('undo','sv_undo','undone',False),('redo','sv_redo','redone',True),('undo-final','sv_undo','undone',False)]:
                for _ in range(5):same(label+' each C step',rpc(method)[key],True)
                state=native('note-rpc-'+label)['after']
                same(label+' complete edit model',state['tracks'],expected if dirty else baseline['tracks'])
                same(label+' history',[state['history'][k] for k in ('count','cursor','stampMismatch')],[5,5 if dirty else 0,dirty])
            same('explicit edit begin',rpc('session.begin')['ok'],True)
            label='explicit lyric';rpc('sv_edit_note',dict(**indices,lyrics=label))
            same('explicit edit session retained',rpc('session.status')['active'],True);finish()
            explicit=native('note-rpc-explicit')['after'];same('explicit edit C model',explicit['tracks'],projected(dict(lyrics=label)))
            same('explicit remove begin',rpc('session.begin')['ok'],True)
            same('remove actual remaining count',rpc('sv_remove_note',indices),dict(status='ok',noteIndex=0,remaining=len(group['notes'])-1))
            same('explicit remove session retained',rpc('session.status')['active'],True);finish()
            removed=native('note-rpc-removed')['after'];same('removed all C occurrences',removed['tracks'],projected(remove=True))
            same('edit plus remove history',[removed['history'][k] for k in ('count','cursor','stampMismatch')],[2,2,True])
            for i,(action,wanted) in enumerate([('undo',explicit['tracks']),('redo',removed['tracks']),('undo',explicit['tracks']),('undo',baseline['tracks'])]):
                same('remove history C model',native('note-rpc-remove-history-'+str(i),action)['after']['tracks'],wanted)
            rpc('ui.open_project',dict(path=str(fixture_path)))
            same('note RPC final full restore',native('note-rpc-final')['after'],baseline);needs_restore=False
            for path in (fixture_path,Path(owner['fixture']['source'])):same('note RPC fixture unchanged',sha(path),owner['fixture']['sha256'])
            same('note RPC bounded survival',process.state(10000),(True,None))
            report.update(status='passed_deployed_thunk_errors_and_note_rpc' if args.thunk_errors else 'passed_deployed_edit_remove_note_rpc',restored=True)
            save();print(json.dumps(dict(status=report['status'],restored=True)));return 0
        if args.batch_notes:
            baseline=native('batch-baseline')['after'];file_projection(baseline,fixture,check)
            same('initial batch history',[baseline['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
            same('sample empty main group',baseline['tracks'][0]['refs'][0]['notes'],[])
            def diagnostic(note_count, pitch=None):
                if not args.diag_chain: return
                active=rpc('session.status')['active']
                value=rpc('diag.chain')
                same('diagnostic preserves caller session',rpc('session.status')['active'],active)
                same('diagnostic field contract',set(value),{'proj','trk','rawCnt614','arr608','ref0','tgt200',
                    'inlRef3F0','inlVt','inlTgt','inlNotes94','grp','arr0','pitchRaw','undoState','stPitch'})
                offset=int(next(line.split()[2] for line in (ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf8').splitlines()
                    if line.startswith('#define SV_TRACK_FIELD_MAIN_REF ')),0)
                same('diagnostic embedded main reference',int(value['inlRef3F0'],16)-int(value['trk'],16),offset)
                same('diagnostic main target/group',value['inlTgt'],value['grp'])
                same('diagnostic C extra-reference count',value['rawCnt614'],len(baseline['tracks'][0]['refs'])-1)
                check('diagnostic main/extra references distinct',int(value['ref0'],16)!=int(value['inlRef3F0'],16))
                same('diagnostic C main note count',value['inlNotes94'],note_count)
                same('diagnostic C canonical pitch',value['pitchRaw'],format(pitch if note_count else 0xdead,'x'))
                same('diagnostic first-note presence',int(value['arr0'],16)!=0,bool(note_count))
                same('diagnostic no pending clone',[value['undoState'],value['stPitch']],['0','beef'])
            diagnostic(0)
            needs_restore=True
            for method,notes in [('sv_add_notes',[{},dict(duration=0)]),('sv_batch_edit_notes',[dict(pitch=127.5)]),('sv_add_notes',[{}]*64+[dict(lyrics=False)])]:
                rpc(method,dict(notes=notes),-32602)
            same('batch refusal session',rpc('session.status')['active'],False)
            same('batch refusals entire model/history',native('batch-refused')['after'],baseline)
            notes=[dict(pitch=60.25,onset=10,duration=3,lyrics='歌 "\\\n🎵 {decoded} '+('long text '*8),phonemes='t a'),
                   dict(pitch=62,onset=20,duration=4,lyrics='second'),dict(pitch=64,onset=30,duration=5)]
            params=dict(trackIndex=0,timeUnit='blick',notes=notes)
            result=rpc('sv_add_notes',params)
            same('batch insertion response',result,dict(status='ok',diagStatus=0,trackIndex=0,added=3,notesCount=3,durationBlick=35,refreshed=True))
            same('implicit batch session complete',rpc('session.status')['active'],False)
            expected=copy.deepcopy(baseline['tracks'])
            expected[0]['refs'][0]['notes']=[dict(pitch=int(n['pitch']),onset=n['onset'],duration=n['duration'],lyrics=n.get('lyrics','la'),phonemes=n.get('phonemes',''),detune=0,language='') for n in notes]
            changed=native('batch-changed')['after']
            same('batch complete C model',changed['tracks'],expected)
            diagnostic(len(notes),int(notes[0]['pitch']))
            same('single batch undo record',[changed['history'][k] for k in ('count','cursor','stampMismatch')],[1,1,True])
            for i,(action,dirty) in enumerate((('undo',False),('redo',True),('undo',False))):
                state=native('batch-history-'+str(i),action)['after']
                same(action+' complete batch model',state['tracks'],expected if dirty else baseline['tracks'])
                same(action+' batch history',[state['history'][k] for k in ('count','cursor','stampMismatch')],[1,int(dirty),dirty])
                diagnostic(len(notes) if dirty else 0,int(notes[0]['pitch']) if dirty else None)
            same('explicit batch begin',rpc('session.begin')['ok'],True)
            alias=rpc('sv_batch_edit_notes',dict(timeUnit='blick',notes=[dict(onset=50,duration=3)]))
            same('alias insertion result',alias,dict(status='ok',diagStatus=0,trackIndex=0,added=1,notesCount=1,durationBlick=53,refreshed=False))
            same('caller batch session retained',rpc('session.status')['active'],True)
            diagnostic(1,60);finish()
            expected=copy.deepcopy(baseline['tracks']);expected[0]['refs'][0]['notes']=[dict(pitch=60,onset=50,duration=3,lyrics='la',phonemes='',detune=0,language='')]
            changed=native('batch-alias')['after'];same('alias C inserted model',changed['tracks'],expected)
            same('alias single undo record',[changed['history'][k] for k in ('count','cursor','stampMismatch')],[1,1,True])
            same('alias undo C model',native('batch-alias-undo','undo')['after']['tracks'],baseline['tracks'])
            rpc('ui.open_project',dict(path=str(fixture_path)))
            same('batch final complete restore',native('batch-final')['after'],baseline)
            diagnostic(0)
            needs_restore=False
            for path in (fixture_path,Path(owner['fixture']['source'])):same('batch fixture unchanged',sha(path),owner['fixture']['sha256'])
            same('batch bounded survival',process.state(10000),(True,None))
            report.update(status='passed_deployed_diag_chain_and_batch_notes' if args.diag_chain else 'passed_deployed_batch_notes_rpc',restored=True)
            if args.diag_chain:
                report['limits']=['Diagnostic empty/nonempty snapshots against complete actual C model; preserves inactive/explicit sessions and original JSON fields.',
                    'Canonical vs active clone distinction/refusal is isolated offline plus retained native ABI evidence; no new live pending clone or arbitrary stale/SEH proof.',
                    'Public C batch CRUD/history and final full model/history/source-copy restoration exercised; no voice inventory/F0/synthesis claim.']
            save();print(json.dumps(dict(status=report['status'],restored=True)));return 0
        if args.voice_rpc:
            report['limits'] = ['Live acoustic scalar RPC through existing public C masked setter. Project binding/preset labels are assertions; no preset selection or inventory/synthesis proof.',
                                'One full scalar patch, refusals, implicit/explicit sessions, C snapshots and undo/redo/undo; no arbitrary concurrent/stale lifetime proof.']
            baseline = native('voice-rpc-baseline')['after']
            file_projection(baseline, fixture, check)
            same('initial acoustic history', [baseline['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
            initial = rpc('sv_get_voice', dict(trackIndex=0)); finish()
            same('initial acoustic identity', initial['vdbUri'], baseline['tracks'][0]['refs'][0]['database']['name'])
            same('initial stored preset', initial['vocalMode'], baseline['tracks'][0]['refs'][0]['voiceState']['preset'])
            refused = [dict(tension=1.25, singers=2.75), dict(tension='1', singers=2), dict(tension=True),
                       dict(tension=1e100), dict(spacing=0.4999999999), dict(tension=1.25, trackIndex=4294967296),
                       dict(tension=1.25, vdbUri=None), dict(tension=1.25, vocalMode='__not_current__'),
                       dict(tension=1.25, vdbUri='__not_bound__')]
            needs_restore = True
            for params in refused: rpc('sv_set_voice', params, -32602)
            same('acoustic refusal sessions complete', rpc('session.status')['active'], False)
            same('acoustic refusals preserve complete model/history', native('voice-rpc-refused')['after'], baseline)
            values = dict(loudness=-3.25, tension=1.75, breathiness=-2.25, gender=-2.5, toneShift=2.5,
                          consonantStrength=1.5, spacing=1.25, singers=2)
            params = dict(trackIndex=0, vdbUri=initial['vdbUri'], vocalMode=initial['vocalMode'], **values)
            result = rpc('sv_set_voice', params, escape_key='vdbUri')
            same('acoustic wire readback', result, dict(status='ok', trackIndex=0, vdbUri=initial['vdbUri']))
            same('implicit acoustic notifications complete', rpc('session.status')['active'], False)
            expected = copy.deepcopy(baseline['tracks']); state = expected[0]['refs'][0]['voiceState']
            state['floatBits'] = [struct.unpack('<I', struct.pack('<f', values[k]))[0] for k in
                                  ('loudness', 'tension', 'breathiness', 'gender', 'toneShift', 'consonantStrength', 'spacing')]
            state['singers'] = values['singers']
            changed = native('voice-rpc-changed')['after']
            same('all C acoustic/model fields', changed['tracks'], expected)
            same('acoustic history', [changed['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [1, 1, True])
            same('explicit acoustic begin', rpc('session.begin')['ok'], True)
            same('explicit acoustic no-op', rpc('sv_set_voice', params, escape_key='vocalMode'), result)
            same('explicit acoustic session retained', rpc('session.status')['active'], True)
            finish()
            same('explicit no-op complete model/history', native('voice-rpc-explicit')['after'], changed)
            for i, (action, dirty) in enumerate((('undo', False), ('redo', True), ('undo', False))):
                state = native('voice-rpc-history-'+str(i), action)['after']
                same(action+' complete C acoustic model', state['tracks'], expected if dirty else baseline['tracks'])
                same(action+' acoustic history', [state['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [1, int(dirty), dirty])
            rpc('ui.open_project', dict(path=str(fixture_path)))
            final = native('voice-rpc-final')['after']
            same('final complete acoustic model/history restored', final, baseline)
            needs_restore = False
            for path in (fixture_path, Path(owner['fixture']['source'])): same('acoustic fixture unchanged', sha(path), owner['fixture']['sha256'])
            same('acoustic bounded survival', process.state(10000), (True, None))
            report.update(status='passed_deployed_acoustic_voice_rpc', restored=True)
            save(); print(json.dumps(dict(status=report['status'], restored=True))); return 0
        if args.database_rpc:
            report['limits'] = ['Live aliases copy an existing main-track descriptor; no installed/activated inventory or extra-reference donor lookup.',
                                'One changed binding, alias no-op, wire refusals, actual C snapshots and undo/redo/undo; no synthesis or arbitrary concurrent/stale lifetime proof.']
            baseline = native('database-rpc-baseline')['after']
            file_projection(baseline, fixture, check)
            same('initial binding history', [baseline['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
            donor = next(t['refs'][0]['database'] for t in baseline['tracks']
                         if t['refs'][0]['database']['name'] and t['refs'][0]['database']['name'] != baseline['tracks'][0]['refs'][0]['database']['name'])
            refused = [dict(name=donor['name'], trackIndex=value) for value in (-1, 0.5, 4294967296, '0', True)]
            refused += [dict(name=donor['name']+'\0suffix'), dict(name='x'*64), dict(name=False),
                        dict(shadow=dict(name=donor['name']), name='__missing_binding__')]
            needs_restore = True
            for params in refused: rpc('sv_bind_singer', params, -32602)
            same('wire refusals preserve complete model/history', native('database-rpc-refused')['after'], baseline)
            bound = rpc('sv_bind_singer', dict(trackIndex=0, name=donor['name']), escape_name=True)
            same('bound wire readback', bound, dict(status='ok', trackIndex=0, name=donor['name'], language=donor['language'], phoneset=donor['phoneset']))
            same('binding notification session complete', rpc('session.status')['active'], False)
            expected = copy.deepcopy(baseline['tracks'])
            expected[0]['refs'][0]['localDatabase'] = copy.deepcopy(donor)
            for i, ref in enumerate(expected[0]['refs']):
                local = ref['localDatabase']; db = copy.deepcopy(local)
                if i and not local['name']:
                    db = copy.deepcopy(expected[0]['refs'][0]['localDatabase'])
                    if local['languageOverride']: db.update(languageOverride=local['languageOverride'], phonesetOverride=local['phonesetOverride'])
                    if local['version'] != '-2': db['version'] = local['version']
                if db['version'] == '-2': db['version'] = '-1'
                ref['database'] = db
            changed = native('database-rpc-bound')['after']
            same('all C binding/model fields', changed['tracks'], expected)
            same('binding history', [changed['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [1, 1, True])
            same('alias no-op readback', rpc('sv_set_database', dict(trackIndex=0, name=donor['name']), escape_name=True), bound)
            same('alias notification session complete', rpc('session.status')['active'], False)
            same('alias no-op complete model/history', native('database-rpc-alias')['after'], changed)
            for i, (action, dirty) in enumerate((('undo', False), ('redo', True), ('undo', False))):
                state = native('database-rpc-history-'+str(i), action)['after']
                same(action+' complete C model', state['tracks'], expected if dirty else baseline['tracks'])
                same(action+' history', [state['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [1, int(dirty), dirty])
            rpc('ui.open_project', dict(path=str(fixture_path)))
            final = native('database-rpc-final')['after']
            same('final complete model/history restored', final, baseline)
            needs_restore = False
            for path in (fixture_path, Path(owner['fixture']['source'])): same('binding fixture unchanged', sha(path), owner['fixture']['sha256'])
            same('binding bounded survival', process.state(10000), (True, None))
            report.update(status='passed_deployed_database_binding_rpc', restored=True)
            save(); print(json.dumps(dict(status=report['status'], restored=True))); return 0
        if args.rpc_dispatch:
            report['limits']=['Actual public C RPC export from a native worker, guarded buffers and read-only/rejected requests; no universal legacy payload or audio proof.']
            body=retain(ROOT/'captures/revalidation-20261019/initialization/static/playBody.json')
            start,end=int(body['start'],16),int(body['end'],16)
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            same('reused complete host admission bytes',body['bytes_hex'],image[start-0x140000000:end-0x140000000].hex())
            gate['ranges'].append(dict(label='existing-host-admission',address=start,hex=body['bytes_hex']))
            value=native('rpc-dispatch','rpc-dispatch');baseline=value['before']
            file_projection(baseline,fixture,check)
            same('complete RPC model/history unchanged',value['after'],baseline)
            same('actual RPC export found',value['rpcExported'],True)
            for row in value['rpcCases']:
                same('actual C status',row['status'],row['expectedStatus'])
                same('actual C storage guard',row['guards'],True)
                if row['status']:
                    check('unrepresentable/invalid C output empty',row['response'] in (None,''))
                    continue
                frame=json.loads(row['response'])
                same('actual C response id',frame['id'],json.loads(row['expectedId']))
                if row['expectedError']:
                    same('actual C protocol error',frame['error']['code'],row['expectedError'])
                else:
                    check('actual C complete result','result' in frame and 'error' not in frame)
                if not row['expectedError'] and row['request'] and json.loads(row['request'])['method']=='sv_get_notes':
                    target=fixture['tracks'][0]['groups'][0]['groupID']
                    notes=next(group['notes'] for group in fixture['library'] if group['uuid']==target)
                    same('C RPC complete group count',frame['result']['total'],len(notes))
                    same('C RPC requested prefix count',len(frame['result']['notes']),2)
                    for actual,expected in zip(frame['result']['notes'],notes):
                        for key,field in [('p','pitch'),('on','onset'),('d','duration'),('dt','detune'),('l','lyrics'),('ph','phonemes')]:
                            same('C RPC file note '+key,actual[key],expected[field])
            report.update(status='passed_deployed_rpc_dispatch',restored=True)
            save();print(json.dumps(dict(status=report['status'],restored=True)));return 0
        if args.initialization:
            report['limits']=['Actual C initialization/GUI readiness, not universal ABI, project or acoustic readiness. Failure paths are isolated offline.']
            body=retain(ROOT/'captures/revalidation-20261019/initialization/static/playBody.json')
            start,end=int(body['start'],16),int(body['end'],16)
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            same('original complete initialization fingerprint',body['bytes_hex'],image[start-0x140000000:end-0x140000000].hex())
            gate['ranges'].append(dict(label='initialization-code',address=start,hex=body['bytes_hex']))
            value=native('initialization','initialization');baseline=value['before']
            file_projection(baseline,fixture,check)
            same('complete initialization model/history unchanged',value['after'],baseline)
            same('C initialization worker/GUI',[value['initializationWorkerStatus'],value['initializationGuiStatus']],[0,0])
            same('C readiness worker/GUI',[value['readyWorker'],value['readyGui']],[True,True])
            same('C readiness actual GUI',value['initializationGui'],value['guiBefore'])
            same('production ping readiness',rpc('ping')['ready'],True)
            report.update(status='passed_deployed_initialization',restored=True)
            save();print(json.dumps(dict(status=report['status'],restored=True)));return 0
        if args.math:
            report['limits']=['Read-only C exports against official numeric closures with typed DOUBLE/INT64 inputs; no Lua parser or FP-status/exhaustive CRT parity claim.']
            value=native('math','math');baseline=value['before']
            file_projection(baseline,fixture,check)
            same('complete math model/history unchanged',value['after'],baseline)
            report['mismatches']=[row for row in value['math'] if not row['match']]
            check('observed original discrepancy' if args.expect_math_mismatch else 'all actual math C/official results agree',
                  bool(report['mismatches']) if args.expect_math_mismatch else not report['mismatches'])
            report.update(status='confirmed_original_math_discrepancies' if args.expect_math_mismatch else 'passed_deployed_math',restored=True)
            save();print(json.dumps(dict(status=report['status'],restored=True)));return 0
        if args.voice_bindings:
            report['limits'] = ['Current exported worker C Track full voice / extra Ref sparse voice and both database setters; GUI snapshots and official acoustic reads.',
                                'Representative changes, actual C refusals, history, caller descriptor overwrite and full captured model/history restoration. No installed/activated inventory or audible synthesis proof.']
            baseline = native('voice-baseline')['after']
            file_projection(baseline, fixture, check)
            same('initial Voice history', [baseline['history'][k] for k in ('count','cursor','stampMismatch')], [0,0,False])
            keys = ('name','language','phoneset','languageOverride','phonesetOverride','backendType','version')
            donor = next(t for t in baseline['tracks'] if t['refs'][0]['database']['name'] != baseline['tracks'][0]['refs'][0]['database']['name'])
            fields = [donor['refs'][0]['database'][k] for k in keys]
            def bits(x): return struct.unpack('<I', struct.pack('<f',x))[0]
            full = dict(track=0, ref=0, target='track', full=True, mask=255,
                        floatBits=[bits(x) for x in (-3.25,1.75,-2.25,-2.5,2.5,2.0,1.25)], singers=2, vdbUri='')
            sparse = dict(track=0, ref=1, target='ref', mask=2,
                          floatBits=[bits(x) for x in (0,1.5,0,0,0,0,0.1)], singers=99, vdbUri='')
            cases = [('voice-track-full', 'voice', full), ('voice-ref-sparse','voice',sparse),
                     ('database-track','database',dict(track=0,ref=0,target='track',fields=fields)),
                     ('database-ref','database',dict(track=0,ref=1,target='ref',fields=fields))]
            def state(label, actual, tracks, changed):
                same(label+' captured model', actual['tracks'], tracks)
                same(label+' history/dirty',[actual['history']['cursor'],actual['history']['stampMismatch']], [int(changed),changed])
            def expected(kind, write):
                tracks=copy.deepcopy(baseline['tracks']); ref=tracks[write['track']]['refs'][write['ref']]
                if kind=='voice':
                    mask=255 if write.get('full') else write['mask']
                    for i, flag in enumerate((1,2,4,8,16,128,64)):
                        if mask&flag:ref['voiceState']['floatBits'][i]=write['floatBits'][i]
                    if mask&32:ref['voiceState']['singers']=write['singers']
                else:
                    ref['localDatabase']=dict(zip(keys,write['fields']))
                    for i, item in enumerate(tracks[write['track']]['refs']):
                        local=item['localDatabase']; db=copy.deepcopy(local)
                        if i and not local['name']:
                            db=copy.deepcopy(tracks[write['track']]['refs'][0]['localDatabase'])
                            if local['languageOverride']:db.update(languageOverride=local['languageOverride'],phonesetOverride=local['phonesetOverride'])
                            if local['version']!='-2':db['version']=local['version']
                        if db['version']=='-2':db['version']='-1'
                        item['database']=db
                return tracks
            def observe(write, actual):
                ph=obj('getProject'); th=obj('getTrack',ph,[write['track']+1])
                rh=obj('getGroupReference',th,[write['ref']+1]); gh=obj('getTarget',rh)
                ref=actual['tracks'][write['track']]['refs'][write['ref']]
                same('Voice official target',bridge('getUUID',gh),ref['uuid'])
                got=bridge('getVoice',rh); voice=ref['voiceState']
                for i,k in enumerate(('paramLoudness','paramTension','paramBreathiness','paramGender','paramToneShift','consonantStrength','spacing')):
                    value=struct.unpack('<f',struct.pack('<I',voice['floatBits'][i]))[0]
                    if value==value:same('official acoustic '+k,got[k],value)
                    else:check('official unset acoustic '+k,k not in got)
                same('official singer count',got['singers'],voice['singers'])
                for token in reversed(handles):same('free Voice observation owner',rpc('bridge.free',{'handle':token})['freed'],True)
                handles.clear();finish()
            bad_voice=dict(sparse,mask=64)
            bad_db=dict(cases[-1][2],invalidUtf8Field=0)
            for label,kind,write in (('voice-refused','voice',bad_voice),('database-refused','database',bad_db)):
                value=native(label,kind,wanted=-3,voice_write=write if kind=='voice' else None,database_write=write if kind=='database' else None)
                state(label,value['after'],baseline['tracks'],False)
                same('Voice/DB rejection keeps history',value['after']['history'],baseline['history'])
            needs_restore=True
            for label,kind,write in cases:
                tracks=expected(kind,write)
                check(label+' changes model',tracks!=baseline['tracks'])
                value=native(label,kind,voice_write=write if kind=='voice' else None,database_write=write if kind=='database' else None)
                state(label,value['after'],tracks,True)
                result=value['voiceWrite' if kind=='voice' else 'databaseWrite']
                same('Voice/DB C getter status',result['readStatus'],0)
                same('Voice/DB implicit finish',result['activeAfterCall'],False)
                if kind=='database':
                    same('C bound descriptor',result['afterSdk'],tracks[write['track']]['refs'][write['ref']]['database'])
                    same('caller descriptor overwritten',result['callerAfterHex'],'dd'*256)
                observe(write,value['after'])
                for i,(action,changed) in enumerate((('undo',False),('redo',True),('undo',False))):
                    value=native(label+'-history-'+str(i)+'-'+action,action)
                    state(label+action,value['after'],tracks if changed else baseline['tracks'],changed)
                    observe(write,value['after'])
            rpc('ui.open_project',{'path':str(fixture_path)})
            final=native('voice-final')['after'];state('Voice restored',final,baseline['tracks'],False)
            same('final Voice clean history',[final['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
            needs_restore=False
            for path in (fixture_path,Path(owner['fixture']['source'])):same('final Voice source/copy',sha(path),owner['fixture']['sha256'])
            same('Voice bounded survival',process.state(10000),(True,None))
            report.update(status='passed_current_C_voice_and_database_history',restored=True)
            return
        if args.reference_offsets:
            report['limits'] = ['Production scalar RPC -> public C Ref setters on GUI; native C snapshots and official getters independently observe model/history.',
                                'Nonempty extra Ref, wide time and fractional pitch; wire refusals precede C. No new worker setter, detached Ref or reordering proof.']
            baseline = native('ref-baseline')['after']
            file_projection(baseline, fixture, check)
            same('initial Ref history', [baseline['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
            ti, ri = 0, 1
            target = baseline['tracks'][ti]['refs'][ri]
            check('representative nonempty extra Ref', bool(target['notes']))
            def ref_state(label, state, field=None, value=None):
                expected = copy.deepcopy(baseline['tracks'])
                if field is not None:
                    expected[ti]['refs'][ri][field] = value
                same(label + ' complete captured model', state['tracks'], expected)
                changed = field is not None and value != target[field]
                same(label + ' history cursor/dirty', [state['history']['cursor'], state['history']['stampMismatch']], [int(changed), changed])
            def official_ref(state):
                ph = obj('getProject'); th = obj('getTrack', ph, [ti + 1])
                rh = obj('getGroupReference', th, [ri + 1]); gh = obj('getTarget', rh)
                ref = state['tracks'][ti]['refs'][ri]
                same('official selected Group UUID', bridge('getUUID', gh), target['uuid'])
                for method, key in (('getTimeOffset', 'offset'), ('getPitchOffset', 'pitchOffset')):
                    same('official ' + method, bridge(method, rh), ref[key])
                for token in reversed(handles):
                    same('free Ref observation owner', rpc('bridge.free', {'handle': token})['freed'], True)
                handles.clear(); finish()
            for method, value in (('time', 0.5), ('pitch', 2147483648)):
                rpc('sv_set_group_ref_' + method + '_offset', {'trackIndex': ti, 'refIndex': ri, 'value': value}, -32602)
            refused = native('ref-rejected')['after']
            ref_state('refused', refused)
            same('Ref refusal full history', refused['history'], baseline['history'])
            needs_restore = True
            for kind, field, value, expected in (('time', 'offset', 4294967297, 4294967297),
                                                  ('pitch', 'pitchOffset', 2.75, 2)):
                same('production C Ref result', rpc('sv_set_group_ref_' + kind + '_offset',
                     {'trackIndex': ti, 'refIndex': ri, 'value': value}), {'value': expected})
                same('Ref implicit notifications finished', rpc('session.status')['active'], False)
                changed = native('ref-' + kind + '-changed')['after']
                ref_state(kind, changed, field, expected); official_ref(changed)
                for i, (action, present) in enumerate((('undo', False), ('redo', True), ('undo', False))):
                    state = native('ref-' + kind + '-history-' + str(i) + '-' + action, action)['after']
                    ref_state(kind + action, state, field if present else None, expected); official_ref(state)
            rpc('ui.open_project', {'path': str(fixture_path)})
            final = native('ref-final')['after']
            ref_state('final Ref restored', final)
            same('final Ref clean history', [final['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
            needs_restore = False
            for path in (fixture_path, Path(owner['fixture']['source'])):
                same('final Ref source/copy bytes', sha(path), owner['fixture']['sha256'])
            same('Ref bounded survival', process.state(10000), (True, None))
            report.update(status='passed_production_C_reference_offsets_and_history', restored=True)
            return
        if args.track_creation:
            report['limits'] = ['Production sv_add_track RPC calls public C create/add on GUI; native helper independently reads the C model and history.',
                                'One ordinary Unicode Track and pre-native input refusal; not a direct worker factory call, atomic lifetime trace or all Track/Ref topologies.']
            baseline = native('track-baseline')['after']
            file_projection(baseline, fixture, check)
            same('initial Track history', [baseline['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
            name = 'SDK Track 复核🎵'
            count = len(fixture['tracks'])
            def track_state(label, state, present):
                same(label + ' Track count', len(state['tracks']), count + int(present))
                same(label + ' existing full model', state['tracks'][:count], baseline['tracks'])
                if present:
                    created = state['tracks'][-1]
                    same(label + ' C Track name/index', [created['name'], created['index']], [name, count])
                    same(label + ' embedded main Ref only', len(created['refs']), 1)
                    main = created['refs'][0]
                    same(label + ' default main Ref', [main['offset'], main['pitchOffset'], main['notes']], [0, 0, []])
                same(label + ' dirty reflects addition', state['history']['stampMismatch'], present)
                same(label + ' history cursor', state['history']['cursor'], int(present))
            def official_track(state, present):
                ph = obj('getProject')
                same('official Track count', bridge('getNumTracks', ph), count + int(present))
                if present:
                    th = obj('getTrack', ph, [count + 1])
                    same('official Track name', bridge('getName', th), name)
                    same('official main Ref count', bridge('getNumGroups', th), 1)
                    rh = obj('getGroupReference', th, [1]); gh = obj('getTarget', rh)
                    same('official empty main', bridge('getNumNotes', gh), 0)
                    same('official/C main UUID', bridge('getUUID', gh), state['tracks'][-1]['refs'][0]['uuid'])
                for token in reversed(handles):
                    same('free Track observation owner', rpc('bridge.free', {'handle': token})['freed'], True)
                handles.clear(); finish()
            rpc('sv_add_track', {'name': 12}, -32602)
            refused = native('track-rejected')['after']
            track_state('refusal', refused, False)
            same('refusal full history unchanged', refused['history'], baseline['history'])
            needs_restore = True
            same('C creation/attachment wire result', rpc('sv_add_track', {'name': name}),
                 {'status': 'ok', 'trackIndex': count, 'trackName': name})
            same('production C implicit session finished', rpc('session.status')['active'], False)
            changed = native('track-added')['after']
            track_state('added', changed, True); official_track(changed, True)
            for i, (action, present) in enumerate((('undo', False), ('redo', True), ('undo', False))):
                state = native('track-history-' + str(i) + '-' + action, action)['after']
                track_state(action, state, present); official_track(state, present)
            rpc('ui.open_project', {'path': str(fixture_path)})
            final = native('track-final')['after']
            track_state('final restored', final, False)
            same('final Track clean history', [final['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
            needs_restore = False
            for path in (fixture_path, Path(owner['fixture']['source'])):
                same('final Track source/copy bytes', sha(path), owner['fixture']['sha256'])
            same('Track bounded survival', process.state(10000), (True, None))
            report.update(status='passed_production_C_track_creation_and_history', restored=True)
            return
        if args.timeaxis_final:
            report['limits'] = ['Final-mark C containment and representative normal removal/history.',
                                'No unsafe empty-axis Lua removal; prior unchanged normal/read matrix is separate evidence.']
            baseline = native('axis-baseline')['after']
            file_projection(baseline, fixture, check)
            expected = {'tempo': fixture['time']['tempo'], 'meter': [dict(x, positionBlick=0) for x in fixture['time']['meter']]}
            same('single origin sample fixture', [len(expected[k]) for k in ('tempo', 'meter')], [1, 1])
            same('origin tempo key', expected['tempo'][0]['position'], 0)
            same('origin meter key', expected['meter'][0]['index'], 0)
            axis_state('file baseline', baseline, expected)
            ph = obj('getProject'); ah = obj('getTimeAxis', ph)
            from verify_timeaxis_mutations import official_data
            for method, marks in official_data(fixture['time']).items():
                same('official baseline ' + method, bridge(method, ah), marks)
            for token in reversed(handles):
                same('free TimeAxis reference handle', rpc('bridge.free', {'handle': token})['freed'], True)
            handles.clear(); finish()
            same('initial clean history', [baseline['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
            for kind in ('Tempo', 'Meter'):
                for explicit in (False, True):
                    value = native('last-' + kind + '-' + str(explicit), 'timeaxis',
                                   timeaxis={'operation': 'remove' + kind, 'key': 0}, explicit=explicit)
                    call = value['timeaxisCall']
                    same('last mark typed refusal', call['status'], -5)
                    same('refusal preserves explicit session', [call['activeBefore'], call['activeAfter']], [explicit, explicit])
                    same('refusal creates no commit', call['commitsAfter'], call['commitsBefore'])
                    axis_state('last mark unchanged', value['after'], expected)
                    same('refusal history unchanged', value['after']['history'], value['before']['history'])
                value = native('absent-' + kind, 'timeaxis', timeaxis={'operation': 'remove' + kind, 'key': 1})
                same('absent key success', value['timeaxisCall']['status'], 0)
                axis_state('absent key unchanged', value['after'], expected)
                same('absent key history unchanged', value['after']['history'], value['before']['history'])
            needs_restore = True
            for kind, key, extra in (('Tempo', 2822400000, {'bpm': 137.25}),
                                     ('Meter', 3, {'numerator': 7, 'denominator': 8})):
                added = native('add-' + kind, 'timeaxis', timeaxis={'operation': 'add' + kind, 'key': key, **extra})
                same('add typed success', added['timeaxisCall']['status'], 0)
                changed = added['after']['timeaxis']
                same('added one mark', len(changed[kind.lower()]), 2)
                removed = native('remove-' + kind, 'timeaxis', timeaxis={'operation': 'remove' + kind, 'key': key})
                same('normal removal success', removed['timeaxisCall']['status'], 0)
                same('normal removal owns and finishes session', removed['timeaxisCall']['activeAfter'], False)
                same('normal removal undo cursor', removed['after']['history']['cursor'], added['after']['history']['cursor'] + 1)
                axis_state('normal removal readback', removed['after'], expected)
                for i, (action, marks) in enumerate((('undo', changed), ('redo', expected), ('undo', changed))):
                    axis_state(kind + ' ' + action, native('history-' + kind + str(i), action)['after'], marks)
                # Undo the added mark, preserving the next domain's original state.
                axis_state('undo addition', native('undo-add-' + kind, 'undo')['after'], expected)
            finish()
            rpc('ui.open_project', {'path': str(fixture_path)})
            final = native('axis-final')['after']
            axis_state('final restored', final, expected)
            # Native addresses change on reopen; compare actual history fields.
            same('final clean history', [final['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
            needs_restore = False
            for path in (fixture_path, Path(owner['fixture']['source'])):
                same('final source/copy bytes', sha(path), owner['fixture']['sha256'])
            same('bounded survival', process.state(10000), (True, None))
            report.update(status='passed_timeaxis_final_mark_and_history', restored=True)
            return
        track = fixture['tracks'][6]
        group_id = track['groups'][0]['groupID']
        group = next(x for x in fixture['library'] if x['uuid'] == group_id)
        flat = group['parameters']['mouthOpening']['points']
        # Float32 source normalization is shared with the existing file oracle.
        from automation_interpolation_oracle import f32
        original = [[flat[i], f32(flat[i + 1])] for i in range(0, len(flat), 2)]
        check('representative nonempty source', len(original) >= 3)
        baseline = native('baseline')['after']
        file_projection(baseline, fixture, check)
        points('baseline', baseline, original)
        same('initial history', [baseline['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
        if args.f0_readiness:
            report['limits'] = ['Read-only GUI cache/phrase status using official BODY and lookup layout.',
                                'Raw phrase status is not a license, installation or activation verdict.']
            value = native('readiness', 'f0-readiness')
            report['readiness'] = value['f0Readiness']
            report['voice_manager'] = value['after']['voiceInventory']
            same('voice manager header read is locked', [report['voice_manager'][k] for k in ('headerOnly', 'lockApiMatches', 'lockAcquired', 'lockReleased')], [True] * 4)
            same('voice manager header stable', value['before']['voiceInventory'], report['voice_manager'])
            expected_refs = [[i, j] for i, t in enumerate(fixture['tracks']) for j in range(1 + len(t['groups']))]
            same('all file reference slots observed', [[r['track'], r['ref']] for r in report['readiness']['references']], expected_refs)
            report['ready_candidates'] = [r for r in report['readiness']['references'] if r['cachePresent'] and r['phraseStates'] and all(s == 1 for s in r['phraseStates'])]
            points('readiness preserves model', value['after'], original)
            same('readiness preserves history', value['after']['history'], baseline['history'])
            finish()
            for path in (fixture_path, Path(owner['fixture']['source'])):
                same('readiness source/copy bytes', sha(path), owner['fixture']['sha256'])
            same('readiness survival', process.state(10000), (True, None))
            report.update(status='passed_f0_readiness_observation', restored=True)
            print(json.dumps({'status': report['status'], 'readiness': report['readiness'], 'ready_candidates': report['ready_candidates']}))
            return
        if args.computed_pitch:
            report['limits'] = ['Actual C sampler and official reference on one sample group; static unit/coordinate proof is separate.',
                                'An unavailable host computation does not verify voiced samples.']
            ph = obj('getProject'); th = obj('getTrack', ph, [7]); rh = obj('getGroupReference', th, [2])
            installed_tracks = None
            if args.installed_f0_name:
                inventory_report = retain(args.inventory_live/'report.json')
                check('native inventory completed', inventory_report['status']=='passed' and not inventory_report['pending_remote_completion'])
                same('inventory exact owned host', inventory_report['identity'], owner['after'])
                observed = retain(Path(inventory_report['steps'][0]['output']))
                check('inventory preserved model', observed['snapshotValid'] and observed['before']==observed['after'])
                inventory = observed['before']['voiceInventory']
                check('inventory held initialized manager lock', all(inventory[k] for k in ('lockApiMatches','lockAcquired','lockReleased')))
                selected = [e for e in inventory['entries'] if e['name']['value']==args.installed_f0_name
                            and any(v['ready'] for v in e['versions'])]
                same('one real installed voice', len(selected), 1)
                descriptor = dict(baseline['tracks'][6]['refs'][1]['database'], name=args.installed_f0_name)
                keys = ('name','language','phoneset','languageOverride','phonesetOverride','backendType','version')
                write = dict(track=6,ref=1,target='ref',fields=[descriptor[k] for k in keys])
                needs_restore = True
                bound = native('f0-bind-installed','database',database_write=write)
                same('C descriptor readback', bound['databaseWrite']['afterSdk'], descriptor)
                same('C caller descriptor overwritten', bound['databaseWrite']['callerAfterHex'], 'dd'*256)
                same('C binding completes implicit session', bound['databaseWrite']['activeAfterCall'], False)
                installed_tracks = copy.deepcopy(baseline['tracks'])
                installed_tracks[6]['refs'][1]['database'] = descriptor
                installed_tracks[6]['refs'][1]['localDatabase'] = descriptor
                same('only selected Ref database changed', bound['after']['tracks'], installed_tracks)
                same('C binding creates one undo transaction', [bound['after']['history'][k] for k in ('count','cursor','stampMismatch')], [1,1,True])
            note = group['notes'][1]
            start = note['onset'] + note['duration'] // 4 + track['groups'][0]['blickOffset']
            step = 44100000
            query = {'track': 6, 'ref': 1, 'begin': start, 'end': start + 16 * step, 'step': step, 'capacity': 17}
            official = bridge('getComputedPitchForGroup', values=[{'__handle__': rh}, start, step, 17])
            if args.installed_f0_name:
                deadline = time.monotonic()+120
                while not official and time.monotonic()<deadline:
                    time.sleep(1)
                    official = bridge('getComputedPitchForGroup', values=[{'__handle__': rh}, start, step, 17])
                check('installed voice produced a completed real pitch cache', bool(official))
            check('official sample array', isinstance(official, list) and len(official) in (0, 17))
            report['official_samples'] = official
            actual = native('f0-normal', 'f0', f0=query)['f0']
            if not official and actual['status'] == 0:
                # A fresh test host can finish background calculation between
                # the two reads. Re-read only this reference, without synthesis
                # requests, model edits or a repeated business matrix.
                official = bridge('getComputedPitchForGroup', values=[{'__handle__': rh}, start, step, 17])
                report['official_samples_after_ready'] = official
            if official:
                same('actual C success', actual['status'], 0)
                expected = [{'blick': start + i * step, 'pitch': f32(v) if v is not None else 0.0,
                             'hasVoice': v is not None} for i, v in enumerate(official)]
                same('native semitone/VOID/count/coordinate mapping', actual['samples'], expected)
                check('real voiced sample exists', any(x['hasVoice'] for x in expected))
                if args.installed_f0_name:
                    outside = track['groups'][0]['blickOffset'] + max(n['onset']+n['duration'] for n in group['notes']) + 4*step
                    silent_query = dict(query, begin=outside, end=outside+2*step, capacity=3)
                    silence = bridge('getComputedPitchForGroup', values=[{'__handle__':rh},outside,step,3])
                    same('official completed cache has genuine VOID samples', silence, [None]*3)
                    silent = native('f0-unvoiced','f0',f0=silent_query)['f0']
                    same('C unvoiced success', silent['status'], 0)
                    same('C genuine VOID/count/coordinates', silent['samples'],
                         [dict(blick=outside+i*step,pitch=0.0,hasVoice=False) for i in range(3)])
            else:
                same('unavailable computation is NOT_READY', actual['status'], -5)
                same('NOT_READY leaves outputs unchanged', actual['outputsUnchanged'], True)
                report['remaining'] = 'No completed acoustic result in this group; voiced-value acceptance remains open.'
            cases = () if args.installed_f0_name else (('capacity-zero', {'capacity': 0}, 0),
                                          ('reversed', {'end': start - 1}, -3),
                                          ('step-zero', {'step': 0}, -3),
                                          ('nullref', {'target': 'nullref'}, -2),
                                          ('wrongref', {'target': 'wrongref'}, -3))
            for label, update, status in cases:
                result = native('f0-' + label, 'f0', f0={**query, **update})['f0']
                same(label + ' typed status', result['status'], status)
                if status:
                    same(label + ' outputs preserved', result['outputsUnchanged'], True)
                else:
                    same('zero capacity count', result['count'], 0)
            for token in reversed(handles):
                same('free computed pitch receiver', rpc('bridge.free', {'handle': token})['freed'], True)
            handles.clear(); finish()
            if args.installed_f0_name:
                for i,(action,changed) in enumerate((('undo',False),('redo',True),('undo',False))):
                    state = native('f0-binding-history-'+str(i),action)['after']
                    same('F0 binding '+action+' model', state['tracks'], installed_tracks if changed else baseline['tracks'])
                    same('F0 binding '+action+' history', [state['history'][k] for k in ('count','cursor','stampMismatch')], [1,int(changed),changed])
                rpc('ui.open_project', {'path':str(fixture_path)})
            final = native('f0-final')['after']
            points('computed pitch full model preserved', final, original)
            same('computed pitch history preserved', final['history'], baseline['history'])
            needs_restore = False
            finish()
            same('computed pitch survival', process.state(10000), (True, None))
            report.update(status='passed_computed_pitch_with_installed_voice' if args.installed_f0_name else
                          'passed_computed_pitch' if official else 'passed_computed_pitch_not_ready_boundary', restored=True)
            print(json.dumps({'status': report['status'], 'remaining': report.get('remaining')}))
            return
        if args.automation_clear:
            report['limits'] = ['Official attached Automation.removeAll through deployed bridge; actual C reads and native history controls.',
                                'Ordinary nonempty/empty BASE curve only; transient overlays and arbitrary pending/stale objects are not covered.']
            ph = obj('getProject'); th = obj('getTrack', ph, [7])
            rh = obj('getGroupReference', th, [2]); gh = obj('getTarget', rh)
            ah = obj('getParameter', gh, ['mouthOpening'])
            needs_restore = True
            same('clear official VOID', bridge('removeAll', ah), None)
            same('clear official points', bridge('getAllPoints', ah), [])
            cleared = native('clear')['after']
            points('clear C readback', cleared, [])
            same('clear creates history', [cleared['history'][k] for k in ('count','cursor','stampMismatch')], [1,1,True])
            same('empty clear official VOID', bridge('removeAll', ah), None)
            empty = native('clear-empty')['after']
            points('empty clear C readback', empty, [])
            same('empty clear no new history', empty['history'], cleared['history'])
            for index,(action,expected) in enumerate((('undo',original),('redo',[]),('undo',original))):
                state = native('clear-history-'+str(index),action)['after']
                points('clear '+action, state, expected)
                same('clear history position', [state['history'][k] for k in ('count','cursor','stampMismatch')], [1,int(action=='redo'),action=='redo'])
            for token in reversed(handles):
                same('free clear receiver', rpc('bridge.free', {'handle':token})['freed'], True)
            handles.clear(); finish()
            rpc('ui.open_project', {'path':str(fixture_path)})
            final = native('clear-final')['after']
            points('clear final model', final, original)
            same('clear final history', final['history'], baseline['history'])
            needs_restore = False; finish()
            for path in (fixture_path,Path(owner['fixture']['source'])):
                same('clear source/copy bytes',sha(path),owner['fixture']['sha256'])
            same('clear survival',process.state(10000),(True,None))
            report.update(status='passed_deployed_automation_clear_history',restored=True)
            return
        changed = original[:1] + original[2:]
        needs_restore = True
        removed = native('c-remove', 'automation')
        points('C index removal', removed['after'], changed)
        same('C implicit finish', removed['automationWrite']['activeAfterCall'], False)
        same('C new undo record', removed['after']['history']['cursor'], 1)
        for i, (action, expected) in enumerate((('undo', original), ('redo', changed), ('undo', original))):
            value = native('c-history-' + str(i), action)['after']
            points('C ' + action, value, expected)
            same('C history cursor', value['history']['cursor'], int(action == 'redo'))
            same('C dirty restored', value['history']['stampMismatch'], action == 'redo')
        ph = obj('getProject')
        th = obj('getTrack', ph, [7])
        rh = obj('getGroupReference', th, [2])
        gh = obj('getTarget', rh)
        ah = obj('getParameter', gh, ['mouthOpening'])
        for arguments in ([], [0, 1, 2]):
            err = bridge('remove', ah, arguments, -32002)
            check('bridge pre-native range refusal', 'wants 1..2 args' in err['message'])
        lower, upper = original[0][0], original[1][0]
        same('bridge range BOOL', bridge('remove', ah, [lower, upper]), True)
        same('bridge half-open points', bridge('getAllPoints', ah), original[1:])
        value = native('bridge-removed')['after']
        points('bridge range readback', value, original[1:])
        points('bridge undo', native('bridge-undo', 'undo')['after'], original)
        # Borrowed synthetic self avoids the legacy chain's owned-object leak.
        # The curve address comes from a typed GUI snapshot; it remains attached
        # to the same held sample and is never reused across a project reopen.
        bridge('getAllPoints', ah)
        raw = baseline['automation']['raw']
        for steps in ('Automation.remove', 'Automation.remove:i=0,i=1,i=2'):
            err = rpc('invoke.chain', {'steps': steps}, -32001)
            check('legacy pre-native range refusal', 'wants 1..2 args' in err['message'])
        result = rpc('invoke.chain', {'steps': f'Automation.remove:self=@raw={raw:x},d={lower},d={upper}'})
        same('legacy range BOOL', result['steps'][0]['value'], True)
        points('legacy range readback', native('legacy-removed')['after'], original[1:])
        points('legacy undo', native('legacy-undo', 'undo')['after'], original)
        for token in reversed(handles):
            same('free bridge owner', rpc('bridge.free', {'handle': token})['freed'], True)
        handles.clear()
        finish()
        rpc('ui.open_project', {'path': str(fixture_path)})
        final = native('final')['after']
        points('final restored', final, original)
        same('final clean history', final['history'], baseline['history'])
        needs_restore = False
        finish()
        for path in (fixture_path, Path(owner['fixture']['source'])):
            same('final source/copy bytes', sha(path), owner['fixture']['sha256'])
        same('bounded survival', process.state(10000), (True, None))
        report.update(status='passed_deployed_automation_remove', restored=True)
    except Exception as exc:
        report['status'] = 'failed'
        report['failure'] = repr(exc)
        raise
    finally:
        if process is not None:
            observed = process.state()
            report['host_before_cleanup'] = dict(zip(('alive','exit_code'),observed))
            if not observed[0]:
                report['remote_terminal'] = 'Exact held host process has exited; no remote thread remains.'
                report['pending_remote_completion'] = False
            # No blind mutation retry or reload after an ambiguous completion.
            if not report['pending_remote_completion'] and observed == (True, None):
                if args.process_audio and needs_restore:rpc('sv_playback_pause')
                for token in reversed(handles):
                    rpc('bridge.free', {'handle': token})
                finish()
                if needs_restore and baseline is not None:
                    if not (args.arrangement_selection or (args.selection_callbacks or args.clear_callbacks)):rpc('ui.open_project', {'path': str(fixture_path)})
                    recovery = native('recovery-final',structured={'groupScaleRead':True} if args.structured_writes else None)['after']
                    if args.arrangement_selection or (args.selection_callbacks or args.clear_callbacks):
                        fixture_projection(recovery,fixture,check)
                        same('Arrangement recovery complete raw model/history/context',semantic(recovery),semantic(baseline))
                    if args.point_clone or args.curve_clone:fixture_projection(recovery,fixture,check)
                    if args.group_clone or args.ref_clone or args.track_clone or args.ref_target:
                        fixture_projection(recovery,fixture,check)
                        same('recovery complete library',semantic(recovery)['library'],semantic(baseline)['library'])
                    if args.track_creation or args.reference_offsets or args.voice_bindings or args.database_rpc or args.voice_rpc or args.batch_notes or args.note_rpc or args.note_onset_signed or args.note_pitch_conversion or args.legacy_wrapper or args.installed_f0_name or args.catalogue_reads or args.write_scenarios or args.structured_bridge or args.rpc_followup or args.owner_publication or args.product_controls or args.scalar_boundaries or args.rpc_session_cleanup or args.installed_database_ready or args.note_weak_lifetime or args.track_weak_lifetime or args.mixed_session or args.callback_lifetime or args.structured_writes or args.curve_wire or args.retakes or args.process_audio or args.note_time_range or args.ref_time_range or args.group_clone or args.ref_clone or args.track_clone or args.ref_target or args.point_clone or args.curve_clone or args.arrangement_selection or (args.selection_callbacks or args.clear_callbacks):
                        if args.retakes or args.curve_wire or args.group_clone or args.ref_clone or args.track_clone or args.ref_target or args.point_clone or args.curve_clone or args.arrangement_selection or (args.selection_callbacks or args.clear_callbacks):
                            same('recovery restored Track model',semantic(recovery)['tracks'],semantic(baseline)['tracks'])
                        elif args.structured_writes:
                            same('recovery restored Track model',without_scale_addresses(recovery)['tracks'],without_scale_addresses(baseline)['tracks'])
                        else:
                            same('recovery restored Track model', recovery['tracks'], baseline['tracks'])
                        if args.rpc_followup or args.owner_publication or args.product_controls or args.scalar_boundaries or args.rpc_session_cleanup or args.installed_database_ready or args.note_weak_lifetime or args.track_weak_lifetime or args.mixed_session or args.callback_lifetime or args.structured_writes or args.curve_wire or args.retakes or args.process_audio or args.note_time_range or args.ref_time_range or args.group_clone or args.ref_clone or args.track_clone or args.ref_target or args.point_clone or args.curve_clone or args.arrangement_selection or (args.selection_callbacks or args.clear_callbacks):same('recovery TimeAxis restored',recovery['timeaxis'],baseline['timeaxis'])
                        same('recovery clean Track history', [recovery['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
                    elif args.timeaxis_final:
                        axis_state('recovery restored', recovery, baseline['timeaxis'])
                        same('recovery clean history', [recovery['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
                    else:
                        points('recovery restored', recovery, original)
                        same('recovery history', recovery['history'], baseline['history'])
                    report['restored'] = (report.get('arrangement_restoration',{}).get('restored',False)
                                          if args.arrangement_selection else
                                          report.get('selection_callback_restoration',{}).get('restored',False)
                                          if args.selection_callbacks else
                                          report.get('clear_callback_restoration',{}).get('restored',False)
                                          if args.clear_callbacks else True)
            process.close()
        save()
    print(json.dumps({'status': report['status'], 'restored': report['restored']}))


if __name__ == '__main__':
    main()
