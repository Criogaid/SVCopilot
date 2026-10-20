"""Representative owned dictionaries/arrays, catalogue additions and callbacks.

The exact-owner controller owns native capture, cleanup and project restore.
Callbacks use only fixed collectors; this test does not enable arbitrary Lua RPC.
"""
import time


def exercise(bridge,obj,native,rpc,same,check,handles,diagnose=False):
    if diagnose:
        value=rpc('bridge.callback.create');handles.append(value['__handle__'])
        bridge('setTimeout',values=[20,{'__handle__':value['__handle__']}]);time.sleep(0.15)
        result=rpc('bridge.callback.poll',{'handle':value['__handle__']})
        return {'timer_poll':result}
    p=obj('getProject');track=obj('getTrack',p,[7]);ref=obj('getGroupReference',track,[2]);group=obj('getTarget',ref)
    key='sv2.revalidation.structured'
    check('structured key originally absent',bridge('hasScriptData',group,[key]) is False)
    value={'title':'结构验证','ok':True,'none':None,'items':[1,None,{'voice':'日本語','enabled':False}],
           'emptyDict':{},'emptyArray':[]}
    bridge('newUndoRecord',p);bridge('setScriptData',group,[key,value])
    same('owned nested tree survives source release',bridge('getScriptData',group,[key]),value)
    native('structured-official-written','structured-oracle',structured={'metadataPresent':True})
    for i,action in enumerate(('undo','redo','undo')):
        native('structured-history-'+str(i),action)
        same('structured history presence',bridge('hasScriptData',group,[key]),action=='redo')
        if action=='redo':same('structured redo preserves nested values',bridge('getScriptData',group,[key]),value)
        native('structured-official-'+str(i),'structured-oracle',structured={'metadataPresent':action=='redo'})
    # Known dictionary consumers use the same owned value boundary. Their
    # dedicated SDK setter histories already have domain acceptance; here a
    # no-op roundtrip tests the newly available JSON path and names.
    scale=bridge('getScale',group);bridge('setScale',group,[scale]);same('registered scale dictionary path',bridge('getScale',group),scale)
    mixer=obj('getMixer',track);fx=bridge('getFxParams',mixer)
    bridge('setFxParams',mixer,[fx]);same('nested FX dictionary roundtrip',bridge('getFxParams',mixer),fx)
    point=obj('create',values=['PitchControlPoint']);same('new native Point.isTemporary binding',bridge('PitchControlPoint.isTemporary',point),False)
    same('free detached point',rpc('bridge.free',{'handle':point})['freed'],True);handles.remove(point)
    # Malformed trees are rejected before host mutation, including a stale
    # nested model token after an earlier allocating sibling.
    bridge('setScriptData',group,[key,{'a':['first',{'__handle__':2147483647}]}],-32602)
    check('rejected tree never stored',bridge('hasScriptData',group,[key]) is False)

    def create():
        result=rpc('bridge.callback.create');same('native callback type',result['__type__'],'ScriptCallback')
        token=result['__handle__'];handles.append(token);return token
    def free(token):
        same('release callback owner',rpc('bridge.free',{'handle':token})['freed'],True);handles.remove(token)
    def poll(token,limit=8):return rpc('bridge.callback.poll',{'handle':token,'limit':limit})
    callback=create()
    same('new collector queue is empty',poll(callback),{'events':[],'dropped':0})
    bridge('setTimeout',values=[20,{'__handle__':callback}])
    deadline=time.monotonic()+5;events=[]
    while not events and time.monotonic()<deadline:
        result=poll(callback);same('normal callbacks not dropped',result['dropped'],0);events+=result['events']
        if not events:time.sleep(0.05)
    same('real asynchronous timer invokes collector once',events,[{'argc':0}])
    boundary=native('callback-c-history-boundary','structured-oracle',structured={'callbackUndoBoundary':True},preserve_session=True)
    same('C undo boundary increments bookkeeping',boundary['commitsAfter'],boundary['commitsBefore']+1)
    same('C undo boundary preserves callback',poll(callback),{'events':[],'dropped':0})
    rpc('bridge.callback.poll',{'handle':callback,'limit':4294967297},-32602)
    native('callback-mixed-arguments','structured-oracle',structured={'callbackEmit':1},preserve_session=True)
    same('mixed callback values and explicit nil arity',poll(callback),{'events':[{'argc':4,'arg1':42,'arg2':True,'arg3':'回调'}],'dropped':0})
    native('callback-overflow','structured-oracle',structured={'callbackEmit':40},preserve_session=True)
    first=poll(callback);same('bounded callback overflow',first['dropped'],8)
    emitted=first['events']
    for i in range(3):
        part=poll(callback);same('overflow acknowledgement reset',part['dropped'],0);emitted+=part['events']
    same('bounded queue preserves retained order',emitted,[{'argc':1,'arg1':i} for i in range(1,33)])
    same('poll acknowledgement consumes once',poll(callback),{'events':[],'dropped':0});free(callback)
    # Native timers own their copies; free unsubscribes the collector. End
    # invalidates the Lua-owned wrapper while a pending timer's weak owner
    # prevents invoking the disposed environment.
    callback=create();bridge('setTimeout',values=[150,{'__handle__':callback}]);rpc('session.finish')
    rpc('bridge.callback.poll',{'handle':callback},-32004);free(callback)
    callback=create()
    ended=native('callback-end-with-pending-timer','structured-oracle',structured={'callbackEnd':True},preserve_session=True)
    check('actual C end disposes environment on GUI',ended['callbackEnvironmentEnded'] and ended['callbackEndThread']==ended['guiAfter'])
    rpc('bridge.callback.poll',{'handle':callback},-32004)
    bridge('setTimeout',values=[1,{'__handle__':callback}],error=-32602);free(callback)
    return {'structured_value':value,'timer_events':events,'mixed_event_arity':4,'queue_retained':32,'queue_dropped':8}
