"""Actual public C Track cases for probe_object_factory's verified harness.

Mutates only the ownership-proven byte-exact sample copy. No host NativeFunction
calls, raw model writes or input simulation. Parent harness restores on failure.
"""
import json
import re

import revalidate_sample_reads as reads


def run(script, audit, source, stable, restore):
    report, must = audit.report, audit.must
    added = None
    current = 'baseline'

    def projection(label, value, mode):
        if mode == 'baseline':
            stable(label, value)
            return
        clone = json.loads(json.dumps(value))
        made = clone['tracks'].pop()
        stable(label + ' original', clone)
        must(label + ' new Track', [made['name'], made['index'], made['groups'], made['mainNotes'], made['parent'], made['mainParent']],
             [added['name'], len(source['tracks']), 1 + int(added.get('library', False)), 0, value['project'], made['raw']])
        must(label + ' main UUID retained', made['mainUUID'], added['uuid'])
        must(label + ' own main target', made['refs'][0]['target'], made['mainGroup'])
        if added.get('library'):
            must(label + ' library ref', {k: made['refs'][1][k] for k in ('uuid', 'time', 'pitch')},
                 {'uuid': source['library'][0]['uuid'], 'time': '0', 'pitch': 0})

    def check_row(row, mode, expected):
        nonlocal current
        label = row['request']['label']
        report['steps'].append(row)
        row.update(before_state=current, expected_state=mode)
        audit.save()
        must(label + ' GUI trace', row['worker'] not in report['gui'] and row['dropped'] == 0 and all(e['tid'] in report['gui'] or (e['kind'].startswith('C.') and e['tid'] == row['worker']) for e in row['events']), True)
        projection(label + ' before', row['before'], current)
        must(label + ' C/wire result', row['status'], expected)
        projection(label + ' after', row['after'], mode)
        current = mode
        return row

    def raw_step(request):
        report['pending_step'] = request
        audit.save()
        row = script.exports_sync.step(request)
        report.pop('pending_step', None)
        return row

    def step(action, label, expected=0, mode=None, **kwargs):
        return check_row(raw_step({'action': action, 'label': label, **kwargs}), mode or current, expected)

    def create(label, name):
        row = raw_step({'action': 'create', 'label': label, 'name': name})
        made = [e for e in row['events'] if e['kind'] == 'track.constructed']
        raw = made[0]['raw'] if len(made) == 1 else 'missing'
        check_row(row, current, raw)
        must(label + ' one native factory', len(made), 1)
        held = row['after']['held']
        must(label + ' detached public C values', [held['raw'], held['name'], held['index'], held['groups'], held['parent'], held['mainParent'], held['mainNotes']],
             [raw, name or '', -1, 1, '0x0', raw, 0])
        must(label + ' fresh main UUID', bool(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', held['mainUUID'])) and held['mainUUID'] not in {t['mainGroup']['uuid'] for t in source['tracks']}, True)
        must(label + ' no premature deletion', [e for e in row['events'] if e['kind'] == 'model.delete.enter' and e['raw'] == raw], [])
        return raw, held

    def deleted(label, row, raw, expected=1):
        events = row['events']
        deletions = [(i, e) for i, e in enumerate(events) if e['kind'] == 'model.delete.enter' and e['raw'] == raw]
        for i, event in deletions:
            if event.get('generation') != event.get('trackedGeneration'):
                must(label + ' reused address has intervening constructor',
                     any(e['kind'] == 'track.lifecycle.constructed' and e['raw'] == raw and
                         e['generation'] == event['generation'] and not e['factory'] for e in events[:i]), True)
        must(label + ' scalar deletion', sum(e.get('generation') == e.get('trackedGeneration') for _, e in deletions), expected)

    def history(label):
        step('undo', label + ' undo', 1, mode='baseline')
        row = raw_step({'action': 'redo', 'label': label + ' redo'})
        # Independent official reference attachment-live-v2 and C175D0 ->
        # C12050/C08820 confirm redo reconstructs main group with fresh UUID.
        fresh = row['after']['tracks'][-1]['mainUUID']
        must(label + ' host redo regenerates main UUID', fresh != added['uuid'] and bool(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', fresh)), True)
        added['initial_uuid'] = added['uuid']
        added['uuid'] = fresh
        check_row(row, 'added', 1)
        step('undo', label + ' undo restored', 1, mode='baseline')

    script.exports_sync.reset()
    raw, held = create('C implicit NULL-name', None)
    must('implicit create finishes', report['steps'][-1]['after']['session']['active'], False)
    step('read', 'C caller text discarded read')
    step('begin', 'C retained owner begin')
    row = step('finish', 'C retained owner finish')
    deleted('finish keeps detached model', row, raw, 0)
    row = step('end', 'C detached owner end')
    deleted('end drops detached model', row, raw)
    report['cases'].append({'label': 'implicit-create-dispose', 'raw': raw})

    script.exports_sync.reset()
    step('begin', 'C explicit begin')
    name = 'C 原生创建 🎵 "' + '长' * 600 + '\n\\tail'
    raw, held = create('C explicit long UTF8', name)
    must('explicit create stays active', report['steps'][-1]['after']['session']['active'], True)
    added = {'name': name, 'uuid': held['mainUUID']}
    row = step('add', 'C explicit Project.addTrack', mode='added')
    must('explicit attachment stays active', row['after']['session']['active'], True)
    core = [e for e in row['events'] if e['kind'] == 'addTrackCore.leave' and e['receiver'] == row['before']['project']]
    must('C consumed holder/index', [[e['holder'], e['value']] for e in core], [['0x0', len(source['tracks'])]])
    row = step('end', 'C attached env end')
    deleted('attached C survives env', row, raw, 0)
    history('C explicit Track')
    report['cases'].append({'label': 'explicit-create-attach-history', 'raw': raw, **added})

    for action, kwargs, expected in [('add', {'argument': 'attached'}, -3), ('add', {'argument': 'null'}, -2),
                                     ('add', {'argument': 'project'}, -3), ('add', {'argument': 'attached', 'projectNull': True}, -2),
                                     ('main', {'argument': 'attached'}, -3), ('main', {'argument': 'null'}, -2), ('main', {'argument': 'project'}, -3)]:
        row = step(action, 'C rejects ' + action + ' ' + json.dumps(kwargs), expected, **kwargs)
        must('rejected call no constructor/attachment', [e for e in row['events'] if e['kind'] in ('factory.enter', 'addRefBody.enter', 'addTrackBody.enter', 'addRefCore.enter', 'addTrackCore.enter')], [])

    script.exports_sync.reset()
    raw, held = create('C detached main target', 'Detached main reference')
    row = step('main', 'C detached add-main-ref', 1)
    must('detached main ref count', row['after']['held']['groups'], 2)
    must('detached main target UUID', row['after']['held']['refs'][1]['uuid'], held['mainUUID'])
    row = step('add', 'C rejects main target outside library', -4)
    must('missing library rejected before mutating BODY', [e for e in row['events'] if e['kind'] in ('addTrackBody.enter', 'addTrackCore.enter')], [])
    row = step('end', 'C main reference tree disposal')
    deleted('detached populated tree dropped', row, raw)
    report['cases'].append({'label': 'detached-main-rejected-project', 'raw': raw})

    script.exports_sync.reset()
    name = 'C attach official populated Track 🎵'
    lua = ('__abiCTrack=SV:create("Track"); __abiCTrack:setName(' + json.dumps(name, ensure_ascii=False) + '); '
           'local g=SV:getProject():getNoteGroup(1); local r=SV:create("NoteGroupReference",g); __abiCTrack:addGroupReference(r)')
    row = step('officialCreate', 'official populated detached owner', source=lua)
    held = row['after']['held']
    added = {'name': name, 'uuid': held['mainUUID'], 'library': True}
    step('add', 'C attaches populated official Track', mode='added')
    row = step('end', 'populated env ownership transfer')
    deleted('populated attached survives', row, held['raw'], 0)
    history('C populated Track')
    report['cases'].append({'label': 'populated-official-C-attach', 'raw': held['raw'], **added})

    script.exports_sync.reset()
    raw, held = create('C owner before error discard', 'Discard on error')
    row = step('evalError', 'C owner error disposal', -99, source='error("expected C owner disposal")')
    deleted('error discard drops C owner', row, raw)
    must('error disposed environment', row['after']['session'], {'env': '0x0', 'active': False})
    report['cases'].append({'label': 'error-discards-C-owner', 'raw': raw})

    script.exports_sync.reset()
    raw, held = create('C owner before project reload', 'Discard on reload')
    prior = script.exports_sync.remote_before('C owner reload disposal')
    result = audit.request('ui.open_project', {'path': restore.as_posix()})
    row = {'request': {'action': 'reload', 'label': 'C owner reload disposal'}, 'status': result, **prior, **script.exports_sync.remote_after(True)}
    check_row(row, 'baseline', result)
    deleted('reload drops C owner', row, raw)
    report['cases'].append({'label': 'reload-discards-C-owner', 'raw': raw})

    step('end', 'wire implicit-session setup')
    script.exports_sync.reset()
    reads.RPC_READS |= {'sv_add_track'}
    name = 'RPC 解码 🎵 "\n\\' + '长' * 100
    prior = script.exports_sync.remote_before('RPC actual C create attach')
    reply = audit.request('sv_add_track', {'name': name})
    tail = script.exports_sync.remote_after(False)
    held = tail['after']['tracks'][-1]
    added = {'name': name, 'uuid': held['mainUUID']}
    expected = {'status': 'ok', 'trackIndex': len(source['tracks']), 'trackName': name}
    row = check_row({'request': {'action': 'rpc', 'label': 'RPC actual C create attach', 'params': {'name': name}}, 'status': reply, **prior, **tail}, 'added', expected)
    must('wire finishes implicit session', row['after']['session']['active'], False)
    step('end', 'RPC attached env end')
    history('RPC Track')
    report['cases'].append({'label': 'RPC-actual-C-create-attach', **added})
