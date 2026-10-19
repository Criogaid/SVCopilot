"""Exact-owner native C deletion boundary checks; no Frida or simulated input.

The helper DLL calls exported SDK APIs and records complete attached Note fields
on GUI. A native driver checks exact PID/path/creation FILETIME on each request,
then loads/runs/unloads the disposable helper with bounded thread observations.
Expected content is projected independently from retained fixture files.
"""
import argparse
import copy
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import subprocess
import sys

import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot

ROOT = reads.ROOT
BATCH = ROOT / 'captures/revalidation-20261018/track-removal-v1'
SOURCE = ROOT / 'Synthesizer V Studio 2 Pro - Sample Project.svp'
sys.path.insert(0, str(ROOT / 'sdk/tests'))
from test_bridge_live import Process


def filetime(process):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    kernel.GetProcessTimes.restype = wintypes.BOOL
    values = [wintypes.FILETIME() for _ in range(4)]
    if not kernel.GetProcessTimes(process.handle, *map(ctypes.byref, values)):
        raise ctypes.WinError(ctypes.get_last_error())
    return (values[0].dwHighDateTime << 32) | values[0].dwLowDateTime


def projection(fixture):
    library = {group['uuid']: group for group in fixture['library']}
    tracks = []
    for i, track in enumerate(fixture['tracks']):
        refs = []
        for j, ref in enumerate([track['mainRef']] + track['groups']):
            group = track['mainGroup'] if j == 0 else library[ref['groupID']]
            refs.append({'offset': ref.get('blickOffset', 0), 'pitchOffset': ref.get('pitchOffset', 0),
                         'uuid': group['uuid'], 'name': group.get('name', ''),
                         'notes': [{'pitch': note['pitch'], 'onset': note['onset'], 'duration': note['duration'],
                                    'lyrics': note.get('lyrics', ''), 'phonemes': note.get('phonemes', ''),
                                    'detune': note.get('detune', 0),
                                    'language': note.get('attributes', {}).get('languageOverride', '')}
                                   for note in group['notes']]})
        tracks.append({'name': track.get('name', ''), 'index': i, 'refs': refs})
    return tracks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid', type=int, required=True)
    parser.add_argument('--owned-report', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--helpers', type=Path, default=BATCH/'native-build-v2')
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(BATCH) or out.exists():
        raise ValueError('Use a NEW output below track-removal-v1')
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    native_source = ROOT / 'adapter/tests/probe_track_removal_native.c'
    (out / native_source.name).write_bytes(native_source.read_bytes())
    report = {'utc': datetime.now(timezone.utc).isoformat(), 'status': 'incomplete', 'steps': [],
              'calls': [], 'checks': [], 'fixtures': [], 'counts': {'tracks': 0, 'notes': 0},
              'limits': ['No host hooks or native-entry argument trace; loaded function bytes are checked.',
                         'Attached Track/Ref/7 Note fields, not all FX/database/automation or dirty UI.',
                         'Current Track/no-vocal survivor returns NOT_READY; crashing official boundary not replayed.',
                         'Sample/derivative cases do not establish stale/foreign/pending or arbitrary projects.']}
    process = None
    restore = None
    need_restore = False
    pending_thread = False
    expected = None
    actual_path = None

    def save():
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    def check(label, actual, wanted):
        passed = actual == wanted
        report['checks'].append({'label': label, 'passed': passed, 'actual': actual, 'expected': wanted})
        if not passed:
            raise AssertionError(label)

    def rpc(method, params=None):
        if process and not process.state()[0]:
            raise RuntimeError('Exact owned process exited; do not send RPC')
        frame = {'jsonrpc': '2.0', 'id': len(report['calls'])+1, 'method': method, 'params': params or {}}
        row = {'request': frame}
        report['calls'].append(row)
        connection = http.client.HTTPConnection('127.0.0.1', 28765, timeout=60 if method == 'ui.open_project' else 5)
        try:
            connection.request('POST', '/', json.dumps(frame).encode('utf-8'), {'Content-Type': 'application/json'})
            response = connection.getresponse()
            raw = response.read(65537)
            row.update(http_status=response.status, response=raw.decode('utf-8'))
            result = json.loads(raw)
            if len(raw)>65536 or response.status!=200 or result.get('id')!=frame['id'] or 'error' in result:
                raise RuntimeError(result)
            return result['result']
        except Exception as exc:
            row['failure'] = repr(exc)
            raise
        finally:
            connection.close()
            with (out/'rpc.jsonl').open('a',encoding='utf-8') as log:
                log.write(json.dumps(row, ensure_ascii=False)+'\n')

    def compare(label, state, wanted, regenerated):
        check(label+' path', str(Path(state['path']).resolve()), str(Path(actual_path).resolve()))
        check(label+' track count', len(state['tracks']), len(wanted))
        for i, (track, saved) in enumerate(zip(state['tracks'], wanted)):
            report['counts']['tracks'] += 1
            check(label+f' track{i} name/index', [track['name'], track['index']], [saved['name'], i])
            check(label+f' track{i} refs', len(track['refs']), len(saved['refs']))
            for j, (ref, expected_ref) in enumerate(zip(track['refs'], saved['refs'])):
                ref = copy.deepcopy(ref)
                if j == 0 and i in regenerated:
                    check(label+f' track{i} fresh main UUID', bool(ref['uuid']) and ref['uuid'] != expected_ref['uuid'], True)
                    ref['uuid'] = expected_ref['uuid']
                check(label+f' track{i}/ref{j}', ref, expected_ref)
                report['counts']['notes'] += len(ref['notes'])

    def step(action, label, index=0, argument='project', explicit=False, code=0, drop=None,
             next_expected=None, before_regenerated=(), after_regenerated=(), before_active=False):
        nonlocal expected, pending_thread
        check(label+' exact process live', process.state(), (True, None))
        check(label+' installed build', reads.sha(process.path.with_name('dwmapi.dll')), owned['installed_after_sha256'])
        number = len(report['steps'])
        target = out / f'{number:03d}-{action}.json'
        request = {'action': action, 'argument': argument, 'index': index, 'explicit': explicit,
                   'output': str(target), 'expectedPath': actual_path, 'ranges': ranges}
        request_path = out / f'{number:03d}-request.json'
        request_path.write_text(json.dumps(request, ensure_ascii=False)+'\n', encoding='utf-8')
        row = {'label': label, 'request_path': str(request_path), 'request_sha256': reads.sha(request_path),
               'request': request, 'expected_status': code, 'drop': drop}
        report['steps'].append(row)
        pending_thread = True
        save()
        result = subprocess.run([str(driver), str(args.pid), str(process.path), str(created), str(dll), str(request_path)],
                                capture_output=True, text=True, encoding='utf-8', timeout=110)
        row.update(driver_exit=result.returncode, driver_stdout=result.stdout, driver_stderr=result.stderr)
        (out/f'{number:03d}-driver.log').write_text(result.stdout+result.stderr,encoding='utf-8')
        # A timeout/driver failure can leave a remote thread/module live. Do not
        # free its storage, retry the call or reload the document on that evidence.
        if result.returncode != 0:
            raise RuntimeError('Native driver not successful; inspect exact thread/host evidence')
        pending_thread = False
        value = json.loads(target.read_text(encoding='utf-8'))
        row.update(output=str(target), output_sha256=reads.sha(target))
        check(label+' output identity', value['pid'], args.pid)
        check(label+' native bytes', [x['match'] for x in value['loadedByteChecks']], [True]*len(ranges))
        check(label+' snapshot completion', value['snapshotValid'], True)
        check(label+' GUI callback identity', value['guiBefore'] == value['guiAfter'] and value['guiBefore'] != value['worker'], True)
        check(label+' setup/status/cleanup', [value['setupStatus'],value['status'],value['cleanupStatus']], [0,code,0])
        compare(label+' before', value['before'], expected, before_regenerated)
        wanted = copy.deepcopy(next_expected if next_expected is not None else expected)
        if drop is not None:
            wanted.pop(drop)
        for i,t in enumerate(wanted):
            t['index']=i
        compare(label+' after', value['after'], wanted, after_regenerated)
        check(label+' session scope', [value['before']['sessionActive'],value['after']['sessionActive']], [before_active,explicit])
        expected = wanted
        save()
        return value

    def open_fixture(path, fixture):
        nonlocal expected, actual_path, need_restore
        check('identity before native open', snapshot(), owned['after'])
        current = rpc('sv_get_project_info')
        check('owned path before open', Path(current['fileName']).resolve() in allowed_paths, True)
        need_restore = True
        rpc('ui.open_project', {'path': path.as_posix()})
        info = rpc('sv_get_project_info')
        actual_path = info['fileName']
        check('opened fixture path', str(Path(actual_path).resolve()), str(path))
        check('opened fixture count', info['trackCount'], len(fixture['tracks']))
        expected = projection(fixture)
        # The root getter creates an active environment when cold. Finish that
        # observed SDK session explicitly on this owned test host, retaining a
        # separate native result; a getter call is not assumed session-neutral.
        step('finish','finish cold getter session',before_active=True)

    def official_flags(flags):
        project = rpc('bridge.call', {'method': 'getProject'})['__handle__']
        try:
            for i,flag in enumerate(flags):
                track = rpc('bridge.call', {'method':'getTrack','handle':project,'args':[i+1]})['__handle__']
                reference = rpc('bridge.call', {'method':'getGroupReference','handle':track,'args':[1]})['__handle__']
                actual = rpc('bridge.call', {'method':'isInstrumental','handle':reference})
                check(f'official track{i} instrumental', actual, flag)
                rpc('bridge.free', {'handle':reference});rpc('bridge.free', {'handle':track})
        finally:
            rpc('bridge.free', {'handle':project})

    try:
        owned_path = args.owned_report.resolve()
        owned = json.loads(owned_path.read_text(encoding='utf-8'))
        check('ownership report', owned_path.is_relative_to(ROOT/'captures') and owned['new_pid']==args.pid and
              owned['status']=='deployed_and_open_readback_passed' and owned['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP', True)
        check('listener identity', snapshot(), owned['after'])
        process=Process(args.pid);created=filetime(process)
        report.update(pid=args.pid, identity=owned['after'], creation_filetime=created,
                      ownership={'path':str(owned_path),'sha256':reads.sha(owned_path)})
        check('process path', str(process.path.resolve()), str(Path(owned['after']['path']).resolve()))
        restore=Path(owned['fixture']['copy']).resolve()
        check('source/copy/build retained', [reads.sha(SOURCE),reads.sha(restore),reads.sha(ROOT/'adapter/dwmapi.dll'),reads.sha(process.path.with_name('dwmapi.dll'))],
              [owned['fixture']['sha256']]*2+[owned['installed_after_sha256']]*2)
        helper_dir=args.helpers.resolve()
        helper_build=json.loads((helper_dir/'report.json').read_text(encoding='utf-8'))
        check('native build',helper_dir.is_relative_to(BATCH) and helper_build['status']=='passed',True)
        check('native source build provenance',helper_build['sources'][0]['sha256'],reads.sha(native_source))
        for item in helper_build['outputs']:
            check('native binary build provenance '+Path(item['path']).name,reads.sha(Path(item['path'])),item['sha256'])
        driver=helper_dir/'probe_track_removal_native.exe';dll=helper_dir/'probe_track_removal_native.dll'
        report['helpers']=[{'path':str(p),'sha256':reads.sha(p)} for p in (driver,dll,native_source)]
        paths={'removeBody':'static-v1/removeBody.json','removeCore':'static-v1/removeCore.json',
               'activate':'last-track-fault-static-v1/activateTrack.json',
               'listener':'last-track-fault-static-v1/documentTrackListener.json',
               'instrumentalInvoker':'fallback-static-v1/instrumentalInvoker.json',
               'instrumentalBody':'fallback-static-v2/instrumentalBody.json'}
        ranges=[];report['static_evidence']=[]
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        for label,relative in paths.items():
            path=BATCH/relative;e=json.loads(path.read_text(encoding='utf-8'));address=int(e['va'],16)
            check(label+' static bytes', bytes.fromhex(e['bytes_hex'])==image[address-0x140000000:int(e['end_va'],16)-0x140000000], True)
            ranges.append({'label':label,'address':address,'hex':e['bytes_hex']})
            report['static_evidence'].append({'path':str(path),'sha256':reads.sha(path)})
        source=json.loads(SOURCE.read_bytes().rstrip(b'\0'))
        fixtures={'single':copy.deepcopy(source),'mixed':copy.deepcopy(source)}
        fixtures['single']['tracks']=[copy.deepcopy(source['tracks'][0])]
        fixtures['mixed']['tracks']=[copy.deepcopy(source['tracks'][0]),copy.deepcopy(source['tracks'][-1])]
        check('source classifications',[source['tracks'][0]['mainRef']['isInstrumental'],source['tracks'][-1]['mainRef']['isInstrumental']],[False,True])
        allowed_paths={restore}
        fixture_paths={}
        for name,fixture in fixtures.items():
            path=out/(name+'.svp');path.write_text(json.dumps(fixture,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
            fixture_paths[name]=path;allowed_paths.add(path)
            report['fixtures'].append({'name':name,'path':str(path),'sha256':reads.sha(path),
                                       'track_source_indices':[0] if name=='single' else [0,len(source['tracks'])-1]})
        open_fixture(restore,source);step('read','full baseline')
        for index,explicit in [(0,False),(6,True),(10,False)]:
            full=copy.deepcopy(expected)
            step('remove',f'full remove{index}',index,explicit=explicit,drop=index)
            step('undo',f'full undo{index}',next_expected=full,after_regenerated=[index])
            step('redo',f'full redo{index}',drop=index,before_regenerated=[index])
            step('undo',f'full undo final{index}',next_expected=full,after_regenerated=[index])
            # Reopen the exact fixture to keep each independent case's UUID and
            # native history starting point explicit; never patch fixture UUIDs.
            open_fixture(restore,source)
        for index,argument,code in [(0,'null',-3),(-1,'project',-3),(11,'project',-7),(2147483647,'project',-7),(0,'track',-3)]:
            step('remove',f'reject {argument} {index}',index,argument=argument,code=code)
        for name in ('single','mixed'):
            open_fixture(fixture_paths[name],fixtures[name])
            official_flags([False] if name=='single' else [False,True])
            value=step('read',name+' baseline')
            check(name+' current vocal',value['before']['current'],0)
            step('remove',name+' reject current implicit',code=-5)
            step('remove',name+' reject current explicit',explicit=True,code=-5)
            if name=='mixed':
                full=copy.deepcopy(expected)
                step('remove','mixed remove noncurrent instrumental',1,drop=1)
                step('undo','mixed undo instrumental',next_expected=full,after_regenerated=[1])
                step('redo','mixed redo instrumental',drop=1,before_regenerated=[1])
                step('undo','mixed undo final instrumental',next_expected=full,after_regenerated=[1])
        report['status']='checks_passed_cleanup_pending'
    except Exception as exc:
        report.update(status='failed',failure=repr(exc))
        raise
    finally:
        if process:
            try:
                report['host_before_cleanup']=dict(zip(('alive','exit_code'),process.state()))
                if need_restore and report['host_before_cleanup']['alive'] and not pending_thread:
                    check('restore identity',snapshot(),owned['after'])
                    current=rpc('sv_get_project_info')
                    check('restore owned path',Path(current['fileName']).resolve() in allowed_paths,True)
                    rpc('ui.open_project',{'path':restore.as_posix()})
                    check('restored path',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(restore))
                elif need_restore:
                    report['restore_unavailable']='pending remote thread' if pending_thread else 'exact process exited'
                    report['status']='restore_unavailable'
            except Exception as exc:
                report.update(status='restore_failed',restore_failure=repr(exc))
            finally:
                try:
                    report['host_after_cleanup']=dict(zip(('alive','exit_code'),process.state(10000)))
                    check('final exact-process survival',report['host_after_cleanup'],{'alive':True,'exit_code':None})
                except Exception as exc:
                    report['final_process_observation_failure']=repr(exc);report['status']='cleanup_failed'
                finally:
                    process.close()
        if restore:
            check('retained source/copy',[reads.sha(SOURCE),reads.sha(restore)],[owned['fixture']['sha256']]*2)
        for item in report['fixtures']:
            check('retained derivative '+item['name'],reads.sha(Path(item['path'])),item['sha256'])
        if report['status']=='checks_passed_cleanup_pending':report['status']='passed'
        save()
        print(json.dumps({'status':report['status'],'steps':len(report['steps']),'checks':len(report['checks']),'counts':report['counts']}))
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':
    raise SystemExit(main())
