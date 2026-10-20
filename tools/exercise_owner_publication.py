"""Representative response ownership, session and real legacy-write checks."""
import copy
import json
import struct


def exercise(bridge,obj,native,rpc,same,check,handles,baseline):
    def release(token):
        same('free published owner',rpc('bridge.free',{'handle':token}),{'freed':True})
        handles.remove(token)

    def create(kind):
        if kind=='factory':return obj('create',values=['Note'])
        token=rpc('bridge.callback.create')['__handle__'];handles.append(token);return token

    def capacity(label,kind,cap,long_id=False,setup=0):
        row=native(label,'structured-oracle',structured={'publicationKind':kind,
            'publicationCapacity':cap,'publicationLongId':long_id,'publicationSetup':setup},preserve_session=True)['publicationC']
        same('exported C guards',row['guards'],True)
        if cap==78:
            same('bounded create error C status',row['status'],0)
            same('bounded create error',json.loads(row['response'])['error']['code'],-32006)
        else:
            same('unrepresentable response C status',row['status'],-1)
            same('unrepresentable response clears output',row['response'],'')
        return row

    sentinel=obj('getProject')
    for kind,long_id in [('factory',False),('factory',True),('callback',False),('callback',True)]:
        label=kind+('-long' if long_id else '-short')
        rpc('session.begin')
        control=create(kind);release(control)
        row=capacity('publication-'+label,kind,128 if long_id else (78 if kind=='callback' else 64),long_id)
        same('caller active before failed publication',row['activeBefore'],True)
        same('caller active after failed publication',row['activeAfter'],True)
        same('caller environment preserved',row['sameEnvironment'],True)
        published=create(kind)
        same('failed publication reuses free slot and consumes only generation',published,control+2*512)
        same('sentinel still resolves',bridge('getNumTracks',sentinel),len(baseline['tracks']))
        if kind=='callback':
            native('publication-'+label+'-collector','structured-oracle',structured={'callbackEmit':1},preserve_session=True)
            same('exactly one live collector event',rpc('bridge.callback.poll',{'handle':published}),
                {'events':[{'argc':4,'arg1':42,'arg2':True,'arg3':'回调'}],'dropped':0})
        else:same('normal factory after failure',bridge('Note.getPitch',published),60)
        release(published)
    release(sentinel)
    rpc('session.finish')
    row=capacity('publication-inactive','callback',78,setup=1)
    same('inactive environment kept',[row[k] for k in ('environmentBefore','environmentAfter','sameEnvironment','activeBefore','activeAfter')],[True,True,True,False,False])
    row=capacity('publication-cold','callback',78,setup=2)
    same('failed cold create releases environment',[row[k] for k in ('environmentBefore','environmentAfter','activeBefore','activeAfter')],[False,False,False,False])
    clean=native('publication-clean')['after']
    for key in ('tracks','timeaxis','history'):same('publication preserves '+key,clean[key],baseline[key])

    # Both aliases share the same masked native owner. Unsupported fields are
    # refused before any earlier valid field can be applied.
    refusals=[('sv_tune',{'tension':1,'vibrato':0.5},-32006),
              ('sv_tune_track',{'breathiness':1,'pitchShift':2},-32006),
              ('sv_tune',{'tension':True},-32602),
              ('sv_tune_track',{'tension':1,'trackIndex':0.5},-32602)]
    for method,params,code in refusals:rpc(method,params,code)
    same('tune refusal closes implicit bracket',rpc('session.status')['active'],False)
    same('tune refusals keep all model/history',native('tune-refused')['after'],clean)
    expected=copy.deepcopy(baseline['tracks'])
    def bits(value):return struct.unpack('<I',struct.pack('<f',value))[0]
    expected[0]['refs'][0]['voiceState']['floatBits'][1:3]=[bits(1.25),bits(-0.75)]
    same('real tune result',rpc('sv_tune',{'trackIndex':0,'tension':1.25,'breathiness':-0.75}),
         {'status':'ok','trackIndex':0,'tuning':{'tension':1.25,'breathiness':-0.75}})
    same('tune implicit notifications complete',rpc('session.status')['active'],False)
    changed=native('tune-changed')['after'];same('tune only changes masked C fields',changed['tracks'],expected)
    for i,action in enumerate(('undo','redo','undo')):
        state=native('tune-history-'+str(i),action)['after']
        same('tune history all model',state['tracks'],expected if action=='redo' else baseline['tracks'])
        same('tune undo cursor',state['history']['cursor'],int(action=='redo'))
    rpc('session.begin')
    answer={'status':'ok','trackIndex':0,'tuning':{'tension':-1.5}}
    same('second tune alias sparse result',rpc('sv_tune_track',{'tension':-1.5}),answer)
    same('explicit tune session retained',rpc('session.status')['active'],True)
    same('tune no-op actual result',rpc('sv_tune_track',{'tension':-1.5}),answer)
    rpc('session.finish')
    sparse=copy.deepcopy(baseline['tracks']);sparse[0]['refs'][0]['voiceState']['floatBits'][1]=bits(-1.5)
    state=native('tune-sparse')['after'];same('sparse tune preserves unprovided fields',state['tracks'],sparse)
    same('no-op adds no record',[state['history'][k] for k in ('count','cursor')],[1,1])
    same('sparse undo',native('tune-sparse-undo','undo')['after']['tracks'],baseline['tracks'])

    # Use the first existing populated group; the sample's main groups may be
    # empty. This fixture choice has one reference, so it proves no fan-out.
    ti,ri=next((ti,ri) for ti,t in enumerate(baseline['tracks']) for ri,r in enumerate(t['refs']) if r['notes'])
    target=baseline['tracks'][ti]['refs'][ri];index={'track':ti,'ref':ri,'note':0}
    before=native('pitch-before')['after']
    for params in ({**index,'pitch':True},{**index,'pitch':'61'},
                   {**index,'shadow':{'pitch':61}},{**index,'pitch':61,'ref':0.5}):rpc('sv_set_pitch',params,-32602)
    same('pitch refusals preserve full state',native('pitch-refused')['after'],before)
    same('pitch response reads actual stored integer',rpc('sv_set_pitch',{**index,'pitch':61.9}),{'status':'ok','pitch':61.0})
    pitch_model=copy.deepcopy(baseline['tracks'])
    for track in pitch_model:
        for ref in track['refs']:
            if ref['uuid']==target['uuid']:ref['notes'][0]['pitch']=61.0
    state=native('pitch-changed')['after'];same('pitch complete existing-group C readback',state['tracks'],pitch_model)
    for i,action in enumerate(('undo','redo','undo')):
        state=native('pitch-history-'+str(i),action)['after']
        same('pitch history existing-group C model',state['tracks'],pitch_model if action=='redo' else baseline['tracks'])
        same('pitch undo cursor',state['history']['cursor'],int(action=='redo'))
    return {'publication':True,'tune':True,'pitch_target':index}
