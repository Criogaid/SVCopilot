"""Reproduce and verify callback delivery and legacy mutation RPC defects."""
import copy
import json


def exercise(native,rpc,same,check,handles,baseline,old=False):
    results={'old_behavior':old,'callback_capacity':[]}
    for label,capacity,long_id in [('small',128,False),('long-id',64,True)]:
        callback=rpc('bridge.callback.create')['__handle__'];handles.append(callback)
        native('poll-'+label+'-emit','structured-oracle',structured={'callbackEmit':40},preserve_session=True)
        observed=native('poll-'+label+'-capacity','structured-oracle',structured={
            'callbackPollHandle':callback,'callbackPollCapacity':capacity,'callbackPollLongId':long_id},preserve_session=True)
        row=observed['callbackPollC'];same('C buffer guards',row['guards'],True)
        same('C capacity error status',row['status'],-1 if long_id else 0)
        if long_id:same('unrepresentable error clears output',row['response'],'')
        else:same('bounded C error',json.loads(row['response'])['error']['code'],-32006)
        actual=rpc('bridge.callback.poll',{'handle':callback,'limit':8})
        first=9 if old else 1
        same('events after failed complete response',actual,{'events':[{'argc':1,'arg1':i} for i in range(first,first+8)],'dropped':0 if old else 8})
        events=list(actual['events'])
        for _ in range(2 if old else 3):
            page=rpc('bridge.callback.poll',{'handle':callback,'limit':8})
            same('overflow count acknowledged once',page['dropped'],0);events+=page['events']
        same('ordered remaining delivery',events,[{'argc':1,'arg1':i} for i in range(first,33)])
        same('queue empty after one delivery',rpc('bridge.callback.poll',{'handle':callback}),{'events':[],'dropped':0})
        same('free collector',rpc('bridge.free',{'handle':callback})['freed'],True);handles.remove(callback)
        results['callback_capacity'].append({'case':label,'first_delivered':first,'events':len(events)})
    rpc('session.finish')
    same('callbacks preserve complete model/history',native('callbacks-clean')['after'],baseline)

    missing='__sv2_no_project_donor__'
    for method in ('sv_set_singer','sv_set_track_singer'):
        value=rpc(method,{'singer':missing,'trackIndex':0},None if old else -32602)
        if old:same('old singer false success',value,{'status':'ok','trackIndex':0,'singer':missing})
    same('singer failures preserve full model/history',native('aliases-refused')['after'],baseline)
    if old:return results

    donor=next(t['refs'][0]['database'] for t in baseline['tracks']
               if t['refs'][0]['database']['name'] and t['refs'][0]['database']['name']!=baseline['tracks'][0]['refs'][0]['database']['name'])
    for method,params in [('sv_set_singer',{'singer':donor['name'],'trackIndex':0.5}),
                          ('sv_set_track_singer',{'singer':donor['name'],'trackIndex':2**32}),
                          ('sv_set_singer',{'shadow':{'singer':donor['name']}}),
                          ('sv_set_track_singer',{'singer':donor['name'],'trackIndex':len(baseline['tracks'])})]:
        rpc(method,params,-32002 if params.get('trackIndex')==len(baseline['tracks']) else -32602)
    same('invalid aliases never change model/history',native('aliases-invalid')['after'],baseline)
    bound=rpc('sv_set_singer',{'singer':donor['name'],'trackIndex':0},escape_key='singer')
    same('alias returns actual name',bound,{'status':'ok','trackIndex':0,'singer':donor['name']})
    expected=copy.deepcopy(baseline['tracks']);expected[0]['refs'][0]['localDatabase']=copy.deepcopy(donor)
    for i,ref in enumerate(expected[0]['refs']):
        local=ref['localDatabase'];db=copy.deepcopy(local)
        if i and not local['name']:
            db=copy.deepcopy(donor)
            if local['languageOverride']:db.update(languageOverride=local['languageOverride'],phonesetOverride=local['phonesetOverride'])
            if local['version']!='-2':db['version']=local['version']
        if db['version']=='-2':db['version']='-1'
        ref['database']=db
    changed=native('alias-bound')['after'];same('actual seven-field C binding',changed['tracks'],expected)
    same('binding records one undo',[changed['history'][k] for k in ('count','cursor','stampMismatch')],[1,1,True])
    same('second alias actual no-op',rpc('sv_set_track_singer',{'singer':donor['name'],'trackIndex':0}),bound)
    same('second alias no extra mutation',native('alias-noop')['after'],changed)
    for action in ('undo','redo','undo'):
        state=native('alias-history-'+action+('-final' if action=='undo' and results.get('alias_undone') else ''),action)['after']
        same('alias history all tracks',state['tracks'],expected if action=='redo' else baseline['tracks'])
        same('alias history cursor',state['history']['cursor'],int(action=='redo'))
        if action=='undo':results['alias_undone']=True

    # Validate malformed removal while two markers exist: the old default-to-0
    # path could otherwise reach a protected sole-marker boundary and hide it.
    before=native('axis-before')['after'];axis=before['timeaxis']
    tempo_blick=705600000;tempo_bpm=173.5;meter_measure=3
    check('fixture lacks test tempo',all(t['position']!=tempo_blick for t in axis['tempo']))
    check('fixture lacks test meter',all(m['index']!=meter_measure for m in axis['meter']))
    same('real tempo insert',rpc('sv_add_tempo_mark',{'blick':tempo_blick,'bpm':tempo_bpm}),{'status':'ok'})
    tempo=native('axis-tempo-added')['after']
    same('tempo insertion C readback',tempo['timeaxis']['tempo'],sorted(axis['tempo']+[{'position':tempo_blick,'bpm':tempo_bpm}],key=lambda x:x['position']))
    same('tempo insertion undo cursor',tempo['history']['cursor'],1)
    for params in ({},{'blick':'x'},{'blick':0.5},{'shadow':{'blick':0}},{'blick':2**63}):rpc('sv_remove_tempo_mark',params,-32602)
    same('malformed removal with two tempos preserves full model/history',native('axis-tempo-refused')['after'],tempo)
    same('real tempo removal',rpc('sv_remove_tempo_mark',{'blick':tempo_blick}),{'status':'ok'})
    removed=native('axis-tempo-removed')['after'];same('tempo removal C readback',removed['timeaxis'],axis)
    same('tempo removal undo cursor',removed['history']['cursor'],2)
    for i,(action,want) in enumerate([('undo',tempo['timeaxis']),('redo',axis),('undo',tempo['timeaxis']),('undo',axis)]):
        state=native('axis-tempo-history-'+str(i),action)['after']
        same('tempo wire history C readback',state['timeaxis'],want)
        same('tempo undo cursor',state['history']['cursor'],[1,2,1,0][i])

    same('real meter insert',rpc('sv_add_meter_mark',{'measure':meter_measure,'num':7,'den':8}),{'status':'ok'})
    meter=native('axis-meter-added')['after'];inserted=next(m for m in meter['timeaxis']['meter'] if m['index']==meter_measure)
    same('meter C numerator/denominator',(inserted['numerator'],inserted['denominator']),(7,8))
    previous=max((m for m in axis['meter'] if m['index']<meter_measure),key=lambda m:m['index'])
    position=previous['positionBlick']+(meter_measure-previous['index'])*previous['numerator']*4*705600000//previous['denominator']
    expected_meter={'index':meter_measure,'positionBlick':position,'numerator':7,'denominator':8}
    same('complete meter C readback',meter['timeaxis']['meter'],sorted(axis['meter']+[expected_meter],key=lambda m:m['index']))
    same('meter insertion undo cursor',meter['history']['cursor'],1)
    for method,params in [('sv_remove_meter_mark',{}),('sv_remove_meter_mark',{'measure':False}),
                          ('sv_add_meter_mark',{'measure':3,'num':0,'den':8}),
                          ('sv_add_tempo_mark',{'blick':0,'bpm':0}),
                          ('sv_add_tempo_mark',{'bpm':160})]:rpc(method,params,-32602)
    same('malformed axis writes preserve model/history',native('axis-meter-refused')['after'],meter)
    same('real meter removal',rpc('sv_remove_meter_mark',{'measure':meter_measure}),{'status':'ok'})
    removed=native('axis-meter-removed')['after'];same('meter removal C readback',removed['timeaxis'],axis)
    same('meter removal undo cursor',removed['history']['cursor'],2)
    for i,(action,want) in enumerate([('undo',meter['timeaxis']),('redo',axis),('undo',meter['timeaxis']),('undo',axis)]):
        state=native('axis-meter-history-'+str(i),action)['after']
        same('meter wire history C readback',state['timeaxis'],want)
        same('meter undo cursor',state['history']['cursor'],[1,2,1,0][i])
    final=native('followup-restored-values')['after']
    same('all values restored before history cleanup',final['tracks'],baseline['tracks']);same('axis values restored',final['timeaxis'],baseline['timeaxis'])
    results['singer']=donor['name'];results['timeaxis']=True
    return results
