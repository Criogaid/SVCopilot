"""Actual TimeAxis C mutations on an ownership-proven byte-exact sample copy.

Only SDK exports mutate the model. Hooks observe original host instructions;
no direct host NativeFunction, raw model write, UI input, save or process kill.
Reload the same owned copy through the verified internal loader on all exits.
"""
import argparse
import copy
from datetime import datetime, timezone
from fractions import Fraction
import http.client
import json
from pathlib import Path
import re
import sys

import frida
import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot
from probe_var_lifetimes import window_threads
from probe_scalar_boundaries import BLICK, tempo_marks

sys.path.insert(0, str(reads.ROOT / 'sdk/tests'))
from test_bridge_live import Process

JS = r"""
const evidence=EVIDENCE,layout=LAYOUT,gui=GUI;
const host=Process.enumerateModules().find(m=>m.name.toLowerCase()==='synthv-studio.exe');
const adapter=Process.enumerateModules().find(m=>m.path.toLowerCase()===ADAPTER.toLowerCase());
if(!host||host.base.toString()!=='0x140000000'||!adapter)throw Error('Wrong modules');
for(const e of Object.values(evidence)){
 const hex=Array.from(new Uint8Array(ptr(e.va).readByteArray(e.hex.length/2))).map(v=>v.toString(16).padStart(2,'0')).join('');
 if(hex!==e.hex)throw Error('Loaded bytes differ '+e.va);
}
const opts={exceptions:'propagate',scheduling:'cooperative'},sig={
 project:['sv_get_current_project','pointer',[]],axis:['sv_project_get_time_axis','pointer',['pointer']],
 track:['sv_project_get_track','pointer',['pointer','int']],dispatch:['sv_run_on_main_thread','bool',['pointer','pointer']],
 begin:['sv_session_begin','int',[]],finish:['sv_session_finish','int',[]],end:['sv_session_end','int',[]],
 active:['sv_session_is_active','bool',[]],env:['sv_session_env','pointer',[]],
 undo:['sv_project_undo','bool',['pointer']],redo:['sv_project_redo','bool',['pointer']],
 addTempo:['sv_timeaxis_add_tempo_mark','int',['pointer','int64','double']],removeTempo:['sv_timeaxis_remove_tempo_mark','int',['pointer','int64']],
 addMeter:['sv_timeaxis_add_meter_mark','int',['pointer','int','int','int']],removeMeter:['sv_timeaxis_remove_meter_mark','int',['pointer','int']]};
for(const kind of ['Tempo','Meter']){
 sig[kind+'Count']=['sv_timeaxis_get_'+kind.toLowerCase()+'_count','int',['pointer']];
 sig[kind]=['sv_timeaxis_get_'+kind.toLowerCase(),'int',['pointer','int','pointer']];
}
const api=Object.fromEntries(Object.entries(sig).map(([k,[n,r,a]])=>[k,new NativeFunction(adapter.getExportByName(n),r,a,opts)]));
let phase=null,events=[],dropped=0,cached=null,req=null,result=null;
function emit(e){if(events.length<2048)events.push({tid:Process.getCurrentThreadId(),...e});else dropped++;}
for(const key of ['addTempo','removeTempo','addMeter','removeMeter'])Interceptor.attach(ptr(evidence[key].va),{
 onEnter(a){this.capture=Boolean(phase);if(!this.capture)return;this.out=a[1];const ctx=a[2],argv=ctx.add(8).readPointer(),argc=ctx.add(16).readS32();
  const values=[];for(let i=0;i<argc;i++){const p=argv.add(i*16);values.push({tag:p.readPointer().toString(),bits:p.add(8).readPointer().toString(),value:key==='addTempo'&&i===1?p.add(8).readDouble():key.endsWith('Tempo')?p.add(8).readS64().toString():p.add(8).readS32()});}
  emit({kind:key+'.enter',argc,values});},
 onLeave(){if(this.capture)emit({kind:key+'.leave',tag:this.out.readPointer().toString(),value:key.startsWith('remove')?this.out.add(8).readU8():null});}
});
for(const key of ['tempoInsert','tempoUpdate','tempoRemove','meterInsert','meterUpdate','meterRemove'])Interceptor.attach(ptr(evidence[key].va),{
 onEnter(a){this.capture=Boolean(phase);if(!this.capture)return;this.receiver=a[0].toString();this.undo=a[2].toInt32()&255;const meter=key.startsWith('meter'),remove=key.endsWith('Remove');
  const value=remove?(meter?a[1].toInt32():a[1].toString()):meter?{measure:a[1].readS32(),numerator:a[1].add(4).readS32(),denominator:a[1].add(8).readS32(),blick:a[1].add(16).readS64().toString()}:{blick:a[1].readS64().toString(),bpm:a[1].add(8).readDouble(),seconds:a[1].add(16).readDouble()};
  emit({kind:key+'.enter',receiver:a[0].toString(),undo:a[2].toInt32()&255,value});},
 onLeave(v){if(this.capture)emit({kind:key+'.leave',receiver:this.receiver,undo:this.undo,value:key.endsWith('Insert')?v.toInt32():v.toInt32()&255});}
});
for(const key of ['newUndo','finish','luaCtor'])Interceptor.attach(ptr(evidence[key].va),{
 onEnter(a){this.capture=Boolean(phase);this.receiver=a[0];if(this.capture)emit({kind:key+'.enter',receiver:a[0].toString()});},
 onLeave(){if(this.capture)emit({kind:key+'.leave',document:key==='luaCtor'?this.receiver.add(layout.document).readPointer().toString():null});}
});
for(const key of ['post','notify'])Interceptor.attach(ptr(evidence[key].va),{
 onEnter(a){this.capture=Boolean(phase);if(this.capture)emit({kind:key+'.enter',receiver:a[0].toString(),operation:a[1].toString(),table:a[1].readPointer().toString()});},
 onLeave(){if(this.capture)emit({kind:key+'.leave'});}
});
Interceptor.attach(ptr(evidence.cast.va),{onEnter(a){if(phase&&this.returnAddress.compare(adapter.base)>=0&&this.returnAddress.compare(adapter.base.add(adapter.size))<0)emit({kind:'cast',receiver:a[0].toString(),source:a[2].toString(),target:a[3].toString()});}});
for(const name of ['begin','finish'])Interceptor.attach(adapter.getExportByName('sv_session_'+name),{onEnter(){if(phase)emit({kind:'C.'+name});}});
function objects(){if(!cached){const p=api.project(),a=api.axis(p),t=api.track(p,0);if(p.isNull()||a.isNull()||t.isNull())throw Error('Missing objects');cached={p,a,t};}return cached;}
function read(){
 if(!gui.includes(Process.getCurrentThreadId()))throw Error('Read outside GUI');const {p,a}=objects(),data={};
 for(const kind of ['Tempo','Meter']){const count=api[kind+'Count'](a);if(count<0||count>64)throw Error('Unexpected count');const values=[];
  for(let i=0;i<count;i++){const out=Memory.alloc(24);if(api[kind](a,i,out)!==0)throw Error('C read failed');values.push(kind==='Tempo'?{position:out.readS64().toString(),bpm:out.add(8).readDouble()}:{index:out.add(8).readS32(),numerator:out.add(12).readS32(),denominator:out.add(16).readS32(),positionBlick:out.readS64().toString()});}data[kind.toLowerCase()]=values;}
 const manager=p.add(layout.manager).readPointer();return {tid:Process.getCurrentThreadId(),project:p.toString(),axis:a.toString(),data,
 session:{active:Boolean(api.active()),env:api.env().toString()},history:{index:manager.add(layout.historyIndex).readS32(),boundary:manager.add(layout.historyBoundary).readU8()}};
}
const callback=new NativeCallback(function(){req=false;try{result=read();}catch(e){result={failure:String(e)};}},'void',[]);
function readMain(){req=true;result=null;if(!api.dispatch(callback,ptr(0))||req||!result||result.failure)throw Error('Dispatch failed '+JSON.stringify(result));return result;}
rpc.exports={identity(){return {host:host.path,adapter:adapter.path,gui};},step(r){
 const before=readMain(),worker=Process.getCurrentThreadId();events=[];dropped=0;phase=r.label;let status=null;
 try{
  if(r.action==='set'){
   let a=r.receiver==='null'?ptr(0):r.receiver==='wrong'?objects().t:objects().a;
   if(r.kind==='addTempo')status=api.addTempo(a,new Int64(r.position),r.nonfinite==='nan'?NaN:r.nonfinite==='inf'?Infinity:r.bpm);
   else if(r.kind==='removeTempo')status=api.removeTempo(a,new Int64(r.position));
   else if(r.kind==='addMeter')status=api.addMeter(a,r.index,r.numerator,r.denominator);
   else if(r.kind==='removeMeter')status=api.removeMeter(a,r.index);else throw Error('Unknown setter');
  }else if(r.action==='undo'||r.action==='redo')status=Boolean(api[r.action](objects().p));
  else if(['begin','finish','end'].includes(r.action))status=r.action==='finish'&&!api.active()?0:api[r.action]();
  else if(r.action!=='read')throw Error('Unknown action');
 }finally{phase=null;}
 return {request:r,worker,status,before,after:readMain(),events,dropped};
}};
"""


def meter_expected(time):
    # Independent integration from default measure0 4/4, including origin removal.
    result, blick = [], 0
    previous = {'index': 0, 'numerator': 4, 'denominator': 4}
    for mark in time['meter']:
        unit = Fraction(4 * BLICK, previous['denominator'])
        if unit.denominator != 1:
            raise ValueError('Nonintegral beat outside this probe')
        blick += (mark['index'] - previous['index']) * previous['numerator'] * int(unit)
        result.append({**mark, 'positionBlick': str(blick)})
        previous = mark
    return result


def c_expected(time):
    return {'tempo': [{**m, 'position': str(m['position'])} for m in time['tempo']], 'meter': meter_expected(time)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid', type=int, required=True)
    parser.add_argument('--owned-report', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--extension', action='store_true', help='Skip repeated standalone insert/history cases; add origin reinsertion and two-operation explicit session')
    args = parser.parse_args()
    root, out = reads.ROOT, args.out.resolve()
    if out.exists() or not out.is_relative_to(root / 'captures'):
        raise SystemExit('Use NEW captures output')
    out.mkdir(parents=True)
    (out / 'tool.py').write_bytes(Path(__file__).read_bytes())
    report = {'utc': datetime.now(timezone.utc).isoformat(), 'status': 'incomplete', 'extension': args.extension, 'checks': [], 'calls': [], 'steps': [],
              'limits': ['One attached sample TimeAxis; no detached/stale/concurrent objects or all integer extremes.',
                         'No last-mark removal, arbitrary tempo nonfinite inputs into official BODY, visual repaint or audio completion proof.',
                         'cores-static-v1 initial insert/update file labels are reversed; addresses/instructions are authoritative.']}

    def save():
        (out / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    def check(label, value):
        report['checks'].append({'path': label, 'passed': bool(value)})
        if not value:
            report['status'] = 'failed'
        save()
        if not value:
            raise RuntimeError(label)

    def rpc(method, params=None):
        row = {'request': {'jsonrpc': '2.0', 'id': len(report['calls']) + 1, 'method': method, 'params': params or {}}}
        report['calls'].append(row)
        conn = http.client.HTTPConnection('127.0.0.1', 28765, timeout=60 if method == 'ui.open_project' else 8)
        try:
            conn.request('POST', '/', json.dumps(row['request']).encode(), {'Content-Type': 'application/json'})
            response = conn.getresponse()
            raw = response.read(65537)
            row.update(http_status=response.status, response=raw.decode())
            frame = json.loads(raw)
            if response.status != 200 or len(raw) > 65536 or frame.get('id') != row['request']['id'] or 'error' in frame:
                raise RuntimeError(frame)
            return frame['result']
        except Exception as exc:
            row['failure'] = repr(exc)
            raise
        finally:
            conn.close()
            save()

    handles = []

    def call(method, handle=None):
        if method not in {'getProject', 'getTimeAxis', 'getAllTempoMarks', 'getAllMeasureMarks'}:
            raise ValueError(method)
        params = {'method': method, 'args': []}
        if handle is not None:
            params['handle'] = handle
        return rpc('bridge.call', params)

    process = session = script = restore = None
    need_restore = False
    messages = []
    try:
        report['before'] = snapshot()
        owned_path = args.owned_report.resolve()
        owned = json.loads(owned_path.read_text(encoding='utf-8'))
        check('ownership', owned_path.is_relative_to(root / 'captures') and report['before'] == owned['after'] and args.pid == owned['new_pid']
              and owned['status'] == 'deployed_and_open_readback_passed' and owned['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        process, restore = Process(args.pid), Path(owned['fixture']['copy']).resolve()
        report.update(ownership=str(owned_path), ownership_sha256=reads.sha(owned_path), source_sha256=reads.sha(reads.FIXTURE), adapter_sha256=reads.sha(root / 'adapter/dwmapi.dll'))
        check('DLL identity', report['adapter_sha256'] == reads.sha(process.path.with_name('dwmapi.dll')) == owned['installed_after_sha256'])
        check('fixture exact', restore.is_relative_to(root / 'captures') and reads.sha(restore) == report['source_sha256'] == owned['fixture']['sha256'])
        check('loaded fixture', Path(rpc('sv_get_project_info')['fileName']).resolve() == restore)
        baseline = json.loads(restore.read_bytes().rstrip(b'\0'))['time']
        report['baseline'] = baseline
        check('nonempty initial timing', bool(baseline['tempo']) and bool(baseline['meter']))
        here = root / 'captures/revalidation-20261018/timeaxis-crud-v1'
        paths = {k: here / 'static-v1' / (name + '.json') for k, name in [('addTempo', 'add_tempo'), ('removeTempo', 'remove_tempo'), ('addMeter', 'add_meter'), ('removeMeter', 'remove_meter')]}
        # Initial extraction labels were hypotheses; the core returning index/-1 inserts.
        for domain in ('tempo', 'meter'):
            for key, name in [('Insert', 'update'), ('Update', 'insert'), ('Remove', 'remove')]:
                paths[domain + key] = here / 'cores-static-v1' / (domain + '_' + name + '.json')
        batch = here.parent
        for k, name in {'newUndo': 'notification-chain-v1/static-v1/projectNewUndo.json', 'post': 'notification-chain-v1/static-v1/nestedNotify.json',
                        'notify': 'notification-chain-v1/dispatch-static-v1/dispatchOperation.json', 'finish': 'session-foundation-v1/static-v1/finish.json',
                        'luaCtor': 'session-foundation-v1/static-v1/luaCtor.json', 'cast': 'curve-sdk-v2/type-guard/dynamic_cast.json'}.items():
            paths[k] = batch / name
        image = (root / 'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('fixed input', reads.sha(root / 'captures/synthv-unpacked-fixed.exe') == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        evidence, report['static_evidence'] = {}, {}
        for k, path in paths.items():
            e = json.loads(path.read_text(encoding='utf-8'))
            lo, hi = int(e['va'], 16) - 0x140000000, int(e['end_va'], 16) - 0x140000000
            check('static bytes ' + k, e['bytes_hex'] == image[lo:hi].hex())
            evidence[k] = {'va': e['va'], 'end': e['end_va'], 'hex': e['bytes_hex']}
            report['static_evidence'][k] = {'path': str(path), 'sha256': reads.sha(path)}
        header = (root / 'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
        layout = {k: int(re.search(r'^#define[ \t]+' + n + r'[ \t]+(0x[0-9a-fA-F]+)', header, re.M)[1], 16)
                  for k, n in {'manager': 'SV_PROJECT_FIELD_UNDO_MANAGER', 'document': 'SV_ENV_FIELD_DOCUMENT'}.items()}
        # Diagnostic snapshots already proved by history-boundary evidence; no model writes.
        layout.update(historyIndex=0x84, historyBoundary=0x88)
        report.update(layout=layout, gui=window_threads(args.pid))
        js = JS
        for k, v in [('EVIDENCE', evidence), ('LAYOUT', layout), ('GUI', report['gui']), ('ADAPTER', str(process.path.with_name('dwmapi.dll')))]:
            js = js.replace(k, json.dumps(v))
        (out / 'probe.js').write_text(js, encoding='utf-8')
        session = frida.attach(args.pid)
        script = session.create_script(js)
        script.on('message', lambda m, d: messages.append(m))
        script.load()
        report['module_identity'] = script.exports_sync.identity()

        def step(action, label, **extra):
            calls_before = len(report['calls'])
            row = script.exports_sync.step({'action': action, 'label': label, **extra})
            row['calls_before'] = calls_before
            report['steps'].append(row)
            save()
            check(label + ' worker/GUI/events', row['worker'] not in report['gui'] and not row['dropped'] and
                  all(e['tid'] in report['gui'] for e in row['events'] if not e['kind'].startswith('C.')))
            return row

        def matches(label, state, wanted):
            check(label, state['data'] == c_expected(wanted))

        axis_handle = None

        def official(label, wanted):
            nonlocal axis_handle
            if axis_handle is None:
                project_handle = call('getProject')['__handle__']
                handles.append(project_handle)
                axis_handle = call('getTimeAxis', project_handle)['__handle__']
                handles.append(axis_handle)
            for method, expected in [('getAllTempoMarks', tempo_marks(wanted)), ('getAllMeasureMarks', meter_expected(wanted))]:
                values = call(method, axis_handle)
                if method == 'getAllMeasureMarks':
                    expected = [{'position': m['index'], 'numerator': m['numerator'], 'denominator': m['denominator'], 'positionBlick': int(m['positionBlick'])} for m in expected]
                check(label + method + ' count', len(values) == len(expected))
                for i, (v, e) in enumerate(zip(values, expected)):
                    check(label + method + str(i), all(abs(v[k] - x) < 1e-8 if k == 'positionSeconds' else v[k] == x for k, x in e.items()))
            check(label + ' read finish', step('finish', label + ' read finish')['status'] == 0)

        need_restore = True
        row = step('end', 'cold reset')
        check('cold env', row['status'] == 0 and row['after']['session']['env'] == '0x0')
        matches('independent baseline', row['after'], baseline)
        expected = copy.deepcopy(baseline)
        cases = []
        for position, bpm in [(BLICK, 90.0), (3 * BLICK + 12345, 137.5), (2 * BLICK, 180.0)]:
            check('unused tempo key', not any(m['position'] == position for m in baseline['tempo']))
            cases.append({'kind': 'addTempo', 'position': str(position), 'bpm': bpm})
        for index, num, den in [(2, 3, 4), (7, 7, 8), (4, 5, 8)]:
            check('unused meter key', not any(m['index'] == index for m in baseline['meter']))
            cases.append({'kind': 'addMeter', 'index': index, 'numerator': num, 'denominator': den})
        # No blick-range check exists in these official BODY/core paths.
        # Negative insertion exercises returned index0 and the following update.
        cases.append({'kind': 'addTempo', 'position': str(-BLICK), 'bpm': 110.0})
        # Positive non-power-of-two denominator is allowed by the SDK contract;
        # 4*BLICK/3 is integral, avoiding a rounding-oracle assumption.
        cases.append({'kind': 'addMeter', 'index': 9, 'numerator': 17, 'denominator': 3})
        # First establish each insert, history and restoration from the file baseline.
        for i, spec in enumerate([] if args.extension else cases):
            label = f'insert{i}:{spec["kind"]}'
            wanted = copy.deepcopy(baseline)
            if spec['kind'] == 'addTempo':
                wanted['tempo'].append({'position': int(spec['position']), 'bpm': spec['bpm']})
                wanted['tempo'].sort(key=lambda m: m['position'])
            else:
                wanted['meter'].append({k: spec[k] for k in ('index', 'numerator', 'denominator')})
                wanted['meter'].sort(key=lambda m: m['index'])
            explicit = i == 1
            if explicit:
                check(label + ' explicit begin', step('begin', label + ' begin')['status'] == 0)
            row = step('set', label, **spec)
            check(label + ' status', row['status'] == 0)
            matches(label + ' C', row['after'], wanted)
            check(label + ' session ownership', row['after']['session']['active'] == explicit and sum(e['kind'] == 'finish.enter' for e in row['events']) == int(not explicit))
            check(label + ' body once', sum(e['kind'] == spec['kind'] + '.enter' for e in row['events']) == 1)
            check(label + ' native notify', any(e['kind'] == 'post.enter' for e in row['events']))
            if spec['kind'] == 'addTempo' and int(spec['position']) < 0:
                check(label + ' index0 branch', [e['value'] for e in row['events'] if e['kind'] == 'tempoInsert.leave' and e['receiver'] == row['after']['axis']] == [0]
                      and sum(e['kind'] == 'tempoUpdate.enter' and e['receiver'] == row['after']['axis'] for e in row['events']) == 1)
            if explicit:
                check(label + ' explicit finish', step('finish', label + ' finish')['status'] == 0)
            official(label, wanted)
            for action in ('undo', 'redo', 'undo'):
                h = step(action, label + action)
                check(label + action + ' result', h['status'] is True)
                target = wanted if action == 'redo' else baseline
                matches(label + action + ' C', h['after'], target)
                official(label + action, target)

        # Build a multi-mark state solely through C exports, allowing later insertions
        # before/between marks and safe origin removal with a remaining mark.
        for i, spec in enumerate(cases):
            row = step('set', f'populate{i}', **spec)
            check(f'populate{i} success', row['status'] == 0)
            if spec['kind'] == 'addTempo':
                expected['tempo'].append({'position': int(spec['position']), 'bpm': spec['bpm']})
                expected['tempo'].sort(key=lambda m: m['position'])
            else:
                expected['meter'].append({k: spec[k] for k in ('index', 'numerator', 'denominator')})
                expected['meter'].sort(key=lambda m: m['index'])
            matches(f'populate{i} C', row['after'], expected)
        official('populated', expected)
        populated = copy.deepcopy(expected)
        duplicates = [dict(cases[0], bpm=199.0), dict(cases[3], numerator=9, denominator=16),
                      {'kind': 'addTempo', 'position': str(baseline['tempo'][0]['position']), 'bpm': 201.0},
                      {'kind': 'addMeter', 'index': baseline['meter'][0]['index'], 'numerator': 11, 'denominator': 8}]
        for i, spec in enumerate(duplicates):
            row = step('set', f'duplicate{i}', **spec)
            check(f'duplicate{i} success/no history', row['status'] == 0 and row['before']['history']['index'] == row['after']['history']['index'])
            matches(f'duplicate{i} unchanged', row['after'], expected)
            domain = 'tempo' if spec['kind'].endswith('Tempo') else 'meter'
            check(f'duplicate{i} branch', [e['value'] for e in row['events'] if e['kind'] == domain + 'Insert.leave' and e['receiver'] == row['after']['axis']] == [-1]
                  and not any(e['kind'] == domain + 'Update.enter' for e in row['events']))
            official(f'duplicate{i}', expected)

        removals = [{'kind': 'removeTempo', 'position': str(BLICK)}, {'kind': 'removeTempo', 'position': str(baseline['tempo'][0]['position'])},
                    {'kind': 'removeMeter', 'index': 4}, {'kind': 'removeMeter', 'index': baseline['meter'][0]['index']}]
        for i, spec in enumerate(removals):
            label = f'delete{i}'
            wanted = copy.deepcopy(expected)
            key = 'tempo' if spec['kind'].endswith('Tempo') else 'meter'
            field = 'position' if key == 'tempo' else 'index'
            wanted[key] = [m for m in wanted[key] if m[field] != int(spec[field])]
            explicit = i == 2
            if explicit:
                check(label + ' begin', step('begin', label + ' begin')['status'] == 0)
            row = step('set', label, **spec)
            check(label + ' status/session', row['status'] == 0 and row['after']['session']['active'] == explicit)
            matches(label + ' C', row['after'], wanted)
            body = [e for e in row['events'] if e['kind'] == spec['kind'] + '.leave']
            check(label + ' official bool', len(body) == 1 and body[0]['value'] == 1)
            if explicit:
                check(label + ' finish', step('finish', label + ' finish')['status'] == 0)
            official(label, wanted)
            for action in ('undo', 'redo', 'undo'):
                h = step(action, label + action)
                check(label + action + ' result', h['status'] is True)
                target = wanted if action == 'redo' else expected
                matches(label + action + ' C', h['after'], target)
                official(label + action, target)
        check('populated unchanged through history', expected == populated)
        for spec in [{'kind': 'removeTempo', 'position': '-1'}, {'kind': 'removeTempo', 'position': str(99 * BLICK)}, {'kind': 'removeMeter', 'index': 99}]:
            label = 'absent:' + spec['kind'] + ':' + str(spec.get('position', spec.get('index')))
            row = step('set', label, **spec)
            check(label + ' successful/no history', row['status'] == 0 and row['before']['history']['index'] == row['after']['history']['index'])
            matches(label + ' unchanged', row['after'], expected)
            check(label + ' BOOL false', [e['value'] for e in row['events'] if e['kind'] == spec['kind'] + '.leave'] == [0])

        if args.extension:
            for domain in ('tempo', 'meter'):
                key, cap = ('position', 'Tempo') if domain == 'tempo' else ('index', 'Meter')
                mark = copy.deepcopy(baseline[domain][0])
                spec = {'kind': 'remove' + cap, key: str(mark[key]) if domain == 'tempo' else mark[key]}
                label = 'origin-cycle:' + domain
                removed = copy.deepcopy(expected)
                removed[domain] = [m for m in expected[domain] if m[key] != mark[key]]
                row = step('set', label + ' remove', **spec)
                check(label + ' remove result', row['status'] == 0)
                matches(label + ' removed C', row['after'], removed)
                official(label + ' removed', removed)
                if domain == 'tempo':
                    mark['bpm'] += 3
                else:
                    mark.update(numerator=3, denominator=4)
                added = copy.deepcopy(removed)
                added[domain].append(mark)
                added[domain].sort(key=lambda m: m[key])
                spec = {'kind': 'add' + cap, **mark}
                if domain == 'tempo':
                    spec['position'] = str(spec['position'])
                row = step('set', label + ' reinsert changed', **spec)
                check(label + ' reinsert result', row['status'] == 0)
                matches(label + ' reinsert C', row['after'], added)
                official(label + ' reinsert', added)
                if domain == 'meter':
                    primary = [e for e in row['events'] if e.get('receiver') == row['after']['axis']]
                    check(label + ' index0 then update', [e['value'] for e in primary if e['kind'] == 'meterInsert.leave'] == [0]
                          and sum(e['kind'] == 'meterUpdate.enter' for e in primary) == 1)
                for number, (action, target) in enumerate([('undo', removed), ('redo', added), ('undo', removed), ('undo', expected)]):
                    h = step(action, label + f' history{number}')
                    check(label + f' history{number} applied', h['status'] is True)
                    matches(label + f' history{number} C', h['after'], target)
                    official(label + f' history{number}', target)

            first = copy.deepcopy(expected)
            first['tempo'].append({'position': 6 * BLICK, 'bpm': 121.0})
            first['tempo'].sort(key=lambda m: m['position'])
            second = copy.deepcopy(first)
            second['meter'].append({'index': 6, 'numerator': 6, 'denominator': 8})
            second['meter'].sort(key=lambda m: m['index'])
            check('two-op begin', step('begin', 'two-op begin')['status'] == 0)
            for number, (spec, target) in enumerate([
                    ({'kind': 'addTempo', 'position': str(6 * BLICK), 'bpm': 121.0}, first),
                    ({'kind': 'addMeter', 'index': 6, 'numerator': 6, 'denominator': 8}, second)]):
                row = step('set', f'two-op set{number}', **spec)
                check(f'two-op set{number} active/no implicit finish', row['status'] == 0 and row['after']['session']['active']
                      and not any(e['kind'] == 'finish.enter' for e in row['events']))
                matches(f'two-op set{number} C', row['after'], target)
            check('two-op finish', step('finish', 'two-op finish')['status'] == 0)
            official('two-op both', second)
            for number, (action, target) in enumerate([('undo', first), ('undo', expected), ('redo', first), ('redo', second), ('undo', first), ('undo', expected)]):
                row = step(action, f'two-op history{number}')
                check(f'two-op history{number} applied', row['status'] is True)
                matches(f'two-op history{number} separate per-setter boundary', row['after'], target)
                official(f'two-op history{number}', target)

        step('end', 'cold reject reset')
        rejects = []
        for spec in (cases[0], {'kind': 'removeTempo', 'position': '0'}, cases[3], {'kind': 'removeMeter', 'index': 0}):
            rejects.extend([(dict(spec, receiver='null'), -2), (dict(spec, receiver='wrong'), -3)])
        rejects += [(dict(cases[0], bpm=x), -3) for x in (0, -1)]
        rejects += [(dict(cases[0], nonfinite=x), -3) for x in ('nan', 'inf')]
        rejects += [(dict(cases[3], **v), -3) for v in ({'index': -1}, {'numerator': 0}, {'denominator': 0}, {'numerator': -1}, {'denominator': -1})]
        rejects.append(({'kind': 'removeMeter', 'index': -1}, -3))
        for i, (spec, code) in enumerate(rejects):
            row = step('set', f'reject{i}', **spec)
            check(f'reject{i} code/no model/session/history effects', row['status'] == code and row['before'] == row['after'])
            check(f'reject{i} no business calls', all(e['kind'] == 'cast' for e in row['events']))
        check('no Frida messages', messages == [])
        report['status'] = 'checks_passed_cleanup_pending'
    except Exception as exc:
        report.update(status='failed', failure=repr(exc))
        raise
    finally:
        for handle in reversed(handles):
            try:
                rpc('bridge.free', {'handle': handle})
            except Exception as exc:
                report.setdefault('cleanup_failures', []).append(repr(exc))
        if script:
            script.unload()
        if session:
            session.detach()
        if need_restore:
            try:
                check('restore identity', snapshot() == report['before'] and process.state()[0])
                check('restore ownership path', Path(rpc('sv_get_project_info')['fileName']).resolve() == restore)
                rpc('ui.open_project', {'path': restore.as_posix()})
                check('restored path', Path(rpc('sv_get_project_info')['fileName']).resolve() == restore)
                report['restored_timing'] = rpc('sv_timeaxis_info')
            except Exception as exc:
                report.update(status='restore_failed', restore_failure=repr(exc))
        if process:
            alive, code = process.state(10000)
            check('survival 10s', alive and code is None)
            process.close()
        report.update(after=snapshot(), messages=messages)
        check('identity unchanged', report.get('before') == report['after'])
        check('source unchanged', report.get('source_sha256') == reads.sha(reads.FIXTURE))
        if restore:
            check('copy unchanged', reads.sha(restore) == report['source_sha256'])
        check('cleanup successful', not report.get('cleanup_failures') and messages == [])
        if report['status'] == 'checks_passed_cleanup_pending':
            report['status'] = 'passed'
        save()
    print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'steps': len(report['steps']), 'calls': len(report['calls'])}), flush=True)


if __name__ == '__main__':
    main()
