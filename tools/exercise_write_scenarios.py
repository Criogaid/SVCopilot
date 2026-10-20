"""Attached metadata actions and a genuinely reducing simplification case.

Called by the exact-owner product controller; all writes use official bridge
methods. The controller owns cleanup, byte-exact fixture restoration and native
GUI/history snapshots. No direct host ABI is reconstructed here.
"""
import json
from pathlib import Path


def exercise(bridge,obj,native,same,check,out):
    p=obj('getProject');track=obj('getTrack',p,[7]);ref=obj('getGroupReference',track,[2])
    group=obj('getTarget',ref);curve=obj('getParameter',group,['mouthOpening'])
    original=bridge('getAllPoints',curve)
    initial={}
    for label,handle in (('project',p),('group',group)):
        initial[label]={k:bridge('getScriptData',handle,[k]) for k in bridge('getScriptDataKeys',handle)}
        same('fixture '+label+' metadata is independently empty',initial[label],{})
    key='sv2.revalidation.write';value='音乐验证';other='sv2.revalidation.second'
    expected={'project':{},'group':{}}

    def observe(label,points):
        state=native(label,'write-oracle')['after']
        wire=(out/(label+'-official.txt')).read_text(encoding='utf8').splitlines()
        same(label+' official terminal',wire[-1],'ok')
        actual={'project':{},'group':{}}
        for line in wire[:-1]:
            a=line.split('\t')
            if a[0]=='M':actual['project' if a[1]=='1' else 'group'][a[2]]=a[3]
        same(label+' official metadata',actual,expected)
        same(label+' actual C points',state['automation']['points'],points)
        same(label+' bridge points',bridge('getAllPoints',curve),points)
        same(label+' official points',[[int(a[1]),float(a[2])] for s in wire if (a:=s.split('\t'))[0]=='P'],points)
        for kind,handle in (('project',p),('group',group)):
            same(label+' bridge metadata '+kind,{k:bridge('getScriptData',handle,[k]) for k in bridge('getScriptDataKeys',handle)},expected[kind])
        return state

    observe('writes-baseline',original)
    for label,handle in (('project',p),('group',group)):
        bridge('newUndoRecord',p);bridge('setScriptData',handle,[key,value]);expected[label][key]=value
        observe(label+'-inserted',original)
        for i,action in enumerate(('undo','redo','undo')):
            native(label+'-history-'+str(i),action)
            expected[label]={key:value} if action=='redo' else {}
            observe(label+'-after-'+str(i),original)
    # Both remove and clear exercise the same attached metadata action family,
    # retaining two independent keys across their native history operations.
    bridge('newUndoRecord',p)
    for k,v in ((key,value),(other,'second')):bridge('setScriptData',group,[k,v])
    expected['group']={key:value,other:'second'};observe('metadata-two-keys',original)
    for method in ('removeScriptData','clearScriptData'):
        bridge('newUndoRecord',p);bridge(method,group,[key] if method=='removeScriptData' else [])
        changed={other:'second'} if method=='removeScriptData' else {}
        expected['group']=changed.copy();observe(method+'-written',original)
        for i,action in enumerate(('undo','redo','undo')):
            native(method+'-history-'+str(i),action)
            expected['group']=changed.copy() if action=='redo' else {key:value,other:'second'}
            observe(method+'-after-'+str(i),original)
    native('metadata-restore','undo');expected['group']={};observe('metadata-restored',original)

    # A constant line has three redundant interior points. Integer coordinates
    # and an exactly representable float keep this oracle independent of the
    # simplifier's implementation and rounding.
    linear=[[i*705600000,0.5] for i in range(5)]
    bridge('newUndoRecord',p);bridge('removeAll',curve)
    for point in linear:bridge('add',curve,point)
    observe('simplify-prepared',linear)
    bridge('newUndoRecord',p)
    same('simplification actually changes points',bridge('simplify',curve,[0,linear[-1][0]+1,0.01]),True)
    reduced=bridge('getAllPoints',curve)
    same('simplification retains only endpoints',reduced,[linear[0],linear[-1]])
    observe('simplify-reduced',reduced)
    for i,action in enumerate(('undo','redo','undo')):
        native('simplify-history-'+str(i),action)
        observe('simplify-after-'+str(i),reduced if action=='redo' else linear)
    native('simplify-restore','undo');observe('all-writes-restored',original)
    return {'initial_metadata':initial,'linear':linear,'reduced':reduced,'key':key,'value':value}
