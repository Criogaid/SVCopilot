"""Fixed native attribute setter matrix, with a separately closed read gate.

Only exact-owned sample-copy host, official closure, C history and native open.
Raw attribute reads stay on GUI; no hooks, simulated input or model writes.
"""
import argparse
import copy
import hashlib
import http.client
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
import probe_track_removal_native as transport
from revalidate_live_readonly import snapshot

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'
NUMERIC=('rTone','rIntonation','dF0VbrMod','expValueX','expValueY','cTimeDispersion','cPhraseTailDispersion','cPitchDispersion')
PHONEME=('leftOffset','position','activity','strength')


def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def bits(value):return struct.unpack('<I',struct.pack('<f',value))[0]
def value(word):return struct.unpack('<f',struct.pack('<I',word))[0]
def semantic(raw):return {k:v for k,v in raw.items() if k not in ('note','typed')}
def model_semantic(model):
    result=copy.deepcopy(model)
    for track in result:
        for ref in track['refs']:
            if 'musicalScaleRaw' in ref:
                ref['musicalScaleRaw']={k:v for k,v in ref['musicalScaleRaw'].items() if k not in ('model','typed')}
    return result
def canonical(raw):
    result={k:value(v) for k,v in zip(NUMERIC,raw['overrideBits']) if not math.isnan(value(v))}
    for k in ('muted','evenSyllableDuration'):result[k]=bool(raw[k])
    for k in ('languageOverride','phonesetOverride'):result[k]=raw[k]
    result['phonemes']=[{k:value(word) for k,word in zip(PHONEME,row) if not math.isnan(value(word))} for row in raw['phonemes']]
    return result
def expected_file(note):
    attrs=note.get('attributes',{})
    return {'overrideBits':[bits(attrs[k]) if k in attrs else 0x7fc00000 for k in NUMERIC],
            'muted':int(attrs.get('muted',False)),'evenSyllableDuration':int(attrs.get('evenSyllableDuration',False)),
            'languageOverride':attrs.get('languageOverride',''),'phonesetOverride':attrs.get('phonesetOverride',''),
            'phonemes':[[bits(p[k]) if k in p else 0 if k=='strength' else 0x7fc00000 for k in PHONEME]+[p.get('alt',0)] for p in attrs.get('phonemes',[])]}
def full_attributes(original):
    result=copy.deepcopy(original)
    result.update(overrideBits=[bits(v) for v in (.125,-.25,.375,-.5,.625,-.75,.875,1.25)],muted=1,evenSyllableDuration=0,
                  languageOverride='mandarin',phonesetOverride='xsampa',phonemes=[[bits(v) for v in row]+[0] for row in ((-.125,.25,.5,-.75),(.375,.625,.875,1.))])
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('owned-report','helpers','out'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--read-only',action='store_true');p.add_argument('--read-report',type=Path);p.add_argument('--read-gate',type=Path)
    p.add_argument('--matrix',choices=('basic','clear','bounds','reject','coercions','detached','pending'),default='basic')
    p.add_argument('--detached-read-report',type=Path);p.add_argument('--detached-read-gate',type=Path)
    p.add_argument('--pending-read-report',type=Path);p.add_argument('--pending-read-gate',type=Path)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists()
    if not a.read_only and not(a.read_report and a.read_gate):p.error('Setter requires separate raw/official/file read admission')
    out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    report={'status':'incomplete','checks':[],'steps':[],'calls':[],'inputs':[],'pending_remote_completion':False,'restored':False,
            'mode':'read-only' if a.read_only else 'setter','matrix':a.matrix,
            'limits':['Selected attached first Note and fixed full/sparse/empty input only; no public typed C attributes getter/setter.',
                      'C history/getter/model/dirty stamp and session completion, not per-observer callback trace, repaint/audio or arbitrary invalid tags/temporary states.']}
    process=None;admitted=mutated=False;baseline=None
    def save():(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(label,ok):
        report['checks'].append({'label':label,'passed':bool(ok)});save();assert ok,label
    def same(label,actual,wanted):
        if actual!=wanted:report['difference']={'label':label,'actual':actual,'wanted':wanted}
        check(label,actual==wanted)
    def evidence(path):
        path=Path(path).resolve();report['inputs'].append({'path':str(path),'sha256':sha(path)});return load(path)
    def rpc(method,params=None,expected_error=None):
        same('owned process alive',process.state(),(True,None))
        q={'jsonrpc':'2.0','id':len(report['calls'])+1,'method':method,'params':params or {}};row={'request':q};report['calls'].append(row)
        conn=http.client.HTTPConnection('127.0.0.1',28765,timeout=60 if method=='ui.open_project' else 5)
        if method=='ui.open_project':report['pending_remote_completion']=True;save()
        try:
            conn.request('POST','/',json.dumps(q).encode(),{'Content-Type':'application/json'});response=conn.getresponse();raw=response.read(65537)
            row.update(http_status=response.status,response=raw.decode('utf-8'));frame=json.loads(raw)
            check('RPC '+method,response.status==200 and len(raw)<=65536 and frame.get('id')==q['id'] and
                  (frame.get('error')==expected_error if expected_error else 'error' not in frame))
            if method=='ui.open_project':report['pending_remote_completion']=False
            return frame['error'] if expected_error else frame['result']
        finally:conn.close();save()
    def finish():
        if rpc('session.status')['active']:check('finish official read session',rpc('session.finish')['ok'])
        same('inactive',rpc('session.status')['active'],False)
    def official(wanted):
        handles=[]
        def call(method,handle=None,args=None,error=None):
            q={'method':method,'args':args or []}
            if handle is not None:q['handle']=handle
            return rpc('bridge.call',q,expected_error=error)
        def obj(method,handle=None,args=None):
            h=call(method,handle,args)['__handle__'];handles.append(h);return h
        try:
            pr=obj('getProject');tr=obj('getTrack',pr,[target['track']+1]);ref=obj('getGroupReference',tr,[target['ref']+1]);gr=obj('getTarget',ref)
            same('official target identity',call('getUUID',gr),report['target_uuid']);note=obj('getNote',gr,[1])
            if any(math.isnan(value(p[3])) for p in wanted['phonemes']):
                error={'code':-32603,'message':'result encoding failed'}
                same('official NaN strength wire limitation',call('getAttributes',note,error=error),error)
            else:same('official attribute getter',call('getAttributes',note),canonical(wanted))
        finally:
            for h in reversed(handles):check('release official handle',rpc('bridge.free',{'handle':h})['freed'])
            finish()
    def native(label,action='read',mode=None,explicit=False):
        nonlocal mutated
        same(label+' listener',snapshot(),owner['after']);finish()
        i=len(report['steps']);request=out/f'{i:03d}-request.json';output=out/f'{i:03d}-native.json'
        q={'action':action,'argument':'project','index':0,'expectedPath':owner['fixture']['copy'],'output':str(output),
           'extended':True,'voiceState':True,'localDatabase':True,'groupScaleRead':True,'ranges':ranges,'attributeTarget':target,'explicit':explicit}
        if mode:
            if action=='attribute-reject':q.update(rejectionMode=mode,luaOutput=(out/f'{i:03d}-lua.tsv').as_posix())
            elif action=='attribute-detached':q['detachedMode']=mode
            elif action=='attribute-pending':q.update(pendingMode=mode,luaOutput=(out/f'{i:03d}-lua.tsv').as_posix())
            else:q['attributeInput']=mode
        request.write_text(json.dumps(q)+'\n',encoding='utf-8');row={'label':label,'request':str(request),'request_sha256':sha(request)};report['steps'].append(row)
        report['pending_remote_completion']=True;mutated=mutated or action in ('attribute-write','attribute-pending') or (action=='attribute-detached' and mode=='attach');save()
        run=subprocess.run([str(helpers/'probe_track_removal_native.exe'),str(report['pid']),str(process.path),str(report['creation_filetime']),
                            str(helpers/'probe_track_removal_native.dll'),str(request)],capture_output=True,text=True,encoding='utf-8',timeout=110)
        row.update(driver_exit=run.returncode,driver_stdout=run.stdout,driver_stderr=run.stderr)
        if 'run terminal ' in run.stdout and run.stdout.endswith('unload terminal 1\n'):report['pending_remote_completion']=False
        check(label+' terminal/unload',run.returncode==0 and not report['pending_remote_completion'] and 'run terminal 0\n' in run.stdout)
        v=load(output);row.update(output=str(output),output_sha256=sha(output));save()
        same(label+' statuses',[v['snapshotValid'],v['setupStatus'],v['status'],v['cleanupStatus']],[True,0,0,0])
        check(label+' GUI',v['pid']==report['pid'] and v['guiBefore']==v['guiAfter']!=v['worker'])
        same(label+' range count',len(v['loadedByteChecks']),len(ranges))
        for expected,actual in zip(ranges,v['loadedByteChecks']):check(label+' original '+expected['label'],actual['match'] and actual['actualHex']==expected['hex'])
        if action=='attribute-reject' or (action=='attribute-pending' and mode=='reject'):
            lua=Path(q['luaOutput']);row.update(lua_output=str(lua),lua_sha256=sha(lua));save()
        finish();print(label+' terminal/readback checked',flush=True);return v
    def preserved(label,v,wanted,model):
        same(label+' raw attrs',semantic(v['noteAttributes']),wanted);same(label+' full captured model',model_semantic(v['tracks']),model_semantic(model))
    def write_checked(label,mode,before,wanted,before_model,after_model,explicit=False):
        v=native(label,'attribute-write',mode,explicit);preserved(label+' before',v['before'],before,before_model);preserved(label+' after',v['after'],wanted,after_model)
        info=v['attributeWrite'];check(label+' official VOID',info['called'] and info['resultTag']==0x1415C0CC0 and info['status']==info['finishStatus']==0 and info['inputUnchanged'] and info['inputPoisoned'])
        check(label+' own input released',info['keysCreated']==info['keysReleased'] and info['stringsCreated']==info['stringsReleased'])
        same(label+' session retention',info['activeAfter'],explicit);same(label+' bookkeeping',info['commitsAfter']-info['commitsBefore'],1 if explicit else 2)
        same(label+' history',v['after']['history']['cursor'],v['before']['history']['cursor']+int(wanted!=before));official(wanted)
        return v
    try:
        owner=evidence(a.owned_report);same('owner listener',snapshot(),owner['after'])
        check('detached owned host',owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        process=transport.Process(owner['new_pid']);report.update(pid=owner['new_pid'],identity=owner['after'],creation_filetime=transport.filetime(process))
        fixture=evidence(owner['fixture']['copy']);library={g['uuid']:g for g in fixture['library']}
        for path in (owner['fixture']['copy'],owner['fixture']['source']):same('fixture '+path,sha(path),owner['fixture']['sha256'])
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):same('DLL '+str(path),sha(path),owner['installed_after_sha256'])
        target=None
        for ti,tr in enumerate(fixture['tracks']):
            for ri,ref in enumerate([tr['mainRef']]+tr['groups']):
                group=tr['mainGroup'] if ri==0 else library[ref['groupID']]
                if group['notes'] and target is None:target={'track':ti,'ref':ri};selected=group
        check('sample has selected Note',target is not None);report.update(target=target,target_uuid=selected['uuid'],file_expected=expected_file(selected['notes'][0]))
        admission=evidence(BATCH/'input-admission-live-v1/report.json');gate=evidence(BATCH/'input-admission-replay-v3/report.json')
        check('closed fixed input admission',admission['status']=='passed_fixed_attribute_input_admission' and admission['restored'] and not admission['pending_remote_completion'] and gate['status']=='passed_raw_fixed_attribute_input_admission')
        same('same exact creation',report['creation_filetime'],admission['creation_filetime'])
        for row in gate['inputs']:same('retained admission '+row['path'],sha(row['path']),row['sha256'])
        helpers=a.helpers.resolve();build=evidence(helpers/'report.json');check('dedicated write helper',build['status']=='passed' and build['features']==['attribute-input-admission','attribute-write'])
        for row in build['sources']+build['outputs']:same('frozen helper '+row['path'],sha(row.get('snapshot',row['path'])),row['sha256'])
        static=evidence(BATCH/'static-replay-v2/report.json');check('setter static gate',static['status']=='passed_static_note_attribute_binding_schema_and_transaction_sites' and all(r['passed'] for r in static['checks']))
        ranges=copy.deepcopy(load(BATCH/'input-static-replay-v1/report.json')['ranges'])
        for row in load(BATCH/'static-v2/index.json')['functions']:
            f=evidence(row['path']);address=int(f['va'],16)
            if address not in {r['address'] for r in ranges}:ranges.append({'address':address,'label':row['label'],'hex':f['bytes_hex']})
        if a.matrix in ('reject','pending'):
            rejection_gate=evidence(BATCH/'rejections-static-replay-v2/report.json')
            check('rejection error delivery static gate',rejection_gate['status']=='passed_attribute_rejection_static' and all(r['passed'] for r in rejection_gate['checks']))
            for row in rejection_gate['inputs']:same('rejection static input '+row['path'],sha(row['path']),row['sha256'])
            for row in rejection_gate['ranges']:
                if row['address'] not in {r['address'] for r in ranges}:ranges.append(row)
        if a.matrix=='pending':
            pending_static=evidence(BATCH/'pending-static-replay-v1/report.json')
            check('real bracket static gate',pending_static['status']=='passed_attribute_pending_static' and all(r['passed'] for r in pending_static['checks']))
            for row in pending_static['inputs']:same('pending static input '+row['path'],sha(row['path']),row['sha256'])
            for row in pending_static['ranges']:
                if row['address'] not in {r['address'] for r in ranges}:ranges.append(row)
        if a.matrix=='detached':
            detached_static=evidence(BATCH/'detached-static-replay-v1/report.json')
            check('detached static gate',detached_static['status']=='passed_detached_attribute_static' and all(r['passed'] for r in detached_static['checks']))
            for row in detached_static['inputs']:same('detached static input '+row['path'],sha(row['path']),row['sha256'])
            for row in detached_static['ranges']:
                if row['address'] not in {r['address'] for r in ranges}:ranges.append(row)
        same('loaded sample copy',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(Path(owner['fixture']['copy']).resolve()))
        admitted=True;first=native('baseline');baseline=copy.deepcopy(first['before']['tracks']);original=semantic(first['before']['noteAttributes']);report['baseline']=baseline;report['original']=original
        same('file-backed raw baseline',original,report['file_expected']);preserved('baseline after',first['after'],original,baseline);official(original)
        if a.read_only:
            if a.matrix=='pending':
                v=native('pending-read','attribute-pending','read');preserved('pending read before',v['before'],original,baseline);preserved('pending read after',v['after'],original,baseline)
                same('read bracket full history',v['before']['history'],v['after']['history'])
                info=v['attributePending'];check('read bracket completed',info['status']==info['finishStatus']==0 and info['prepareCalled'] and info['commitCalled'])
                same('pending sequence',[info[k]['pending'] for k in ('beforePrepare','prepared','committed')],[0,1,0])
            if a.matrix=='detached':
                v=native('factory-read','attribute-detached','read');preserved('factory read before',v['before'],original,baseline);preserved('factory read after',v['after'],original,baseline)
                info=v['attributeDetached'];same('read project history unchanged',v['before']['history'],v['after']['history'])
                same('factory raw defaults',semantic(info['default']['raw']),detached_static['default_attributes'])
                for k,wanted in detached_static['default_scalars'].items():same('factory scalar '+k,info['default'][k],wanted)
                check('factory getter/end',info['default']['getterStatus']==info['default']['getterCleanupStatus']==info['status']==info['endStatus']==0 and not info['activeAfterEnd'] and info['envAfterEnd']==0 and info['default']['provider']==0)
            final=native('final');preserved('final',final['after'],original,baseline);report.update(status='passed_attribute_read_baseline',restored=True);mutated=False;return
        reads=evidence(a.read_report);readgate=evidence(a.read_gate)
        check('independently admitted raw/file/official reads',reads['status']=='passed_attribute_read_baseline' and reads['restored'] and not reads['pending_remote_completion'] and
              readgate['status']=='passed_raw_attribute_read_baseline' and all(r['passed'] for r in readgate['checks']) and reads['creation_filetime']==report['creation_filetime'] and reads['original']==original)
        for row in readgate['inputs']:same('read gate input '+row['path'],sha(row['path']),row['sha256'])
        if a.matrix=='pending':
            check('separate real-pending read gate provided',a.pending_read_report is not None and a.pending_read_gate is not None)
            pr=evidence(a.pending_read_report);pg=evidence(a.pending_read_gate)
            check('closed independent real-pending reads',pr['status']=='passed_attribute_read_baseline' and pr['restored'] and not pr['pending_remote_completion'] and pr['creation_filetime']==report['creation_filetime'] and
                  pg['status']=='passed_raw_attribute_pending_reads' and all(v['passed'] for v in pg['checks']))
            for row in pg['inputs']:same('pending admitted read '+row['path'],sha(row['path']),row['sha256'])
            v=native('pending-reject','attribute-pending','reject');preserved('pending reject before',v['before'],original,baseline);preserved('pending reject after',v['after'],original,baseline)
            same('reject bracket history',v['before']['history'],v['after']['history']);same('reject bracket current',v['before']['current'],v['after']['current'])
            info=v['attributePending'];check('reject bracket completed',info['status']==info['finishStatus']==info['evalStatus']==0 and info['prepareCalled'] and info['commitCalled'])
            same('C scalar pending refusal',info['guardStatus'],-5);same('C guard bookkeeping',info['guardCommitsBefore'],info['guardCommitsAfter'])
            rows=Path(report['steps'][-1]['lua_output']).read_text(encoding='utf-8').splitlines();decoded=[]
            for line in rows:
                fields=line.split('\t');check('pending raw Lua fields',len(fields)==7);decoded.append([*fields[:2],*[bytes.fromhex(s).decode('utf-8') for s in fields[2:]]])
            report['steps'][-1]['lua_rows']=decoded;save();same('pending labels',[r[0] for r in decoded],['sparse','empty-object','phonemes-array','continued'])
            for row in decoded[:3]:
                same(row[0]+' protected rejection',row[1:5],['false','table','InvocationError','setAttributes'])
                messages=('无效的输入类型。','Invalid input type.') if row[0]=='empty-object' else ('目标音符组有未完成的编辑操作。','The target group has unfinished edits.')
                check(row[0]+' localized refusal',row[5] in messages)
        if a.matrix=='detached':
            check('separate detached read evidence provided',a.detached_read_report is not None and a.detached_read_gate is not None)
            dr=evidence(a.detached_read_report);dg=evidence(a.detached_read_gate)
            check('closed independent detached reads',dr['status']=='passed_attribute_read_baseline' and dr['restored'] and not dr['pending_remote_completion'] and dr['creation_filetime']==report['creation_filetime'] and
                  dg['status']=='passed_raw_detached_attribute_reads' and all(v['passed'] for v in dg['checks']))
            for row in dg['inputs']:same('detached admitted read '+row['path'],sha(row['path']),row['sha256'])
            same('empty main group',baseline[0]['refs'][0]['notes'],[])
            configured_model=copy.deepcopy(baseline)
            configured_model[0]['refs'][0]['notes']=[{'pitch':64.,'onset':0,'duration':705600000,'lyrics':'detached-ABI','phonemes':'a','detune':0,'language':'mandarin'}]
            default=detached_static['default_attributes'];full=full_attributes(default)
            for mode in ('discard','attach'):
                v=native(mode,'attribute-detached',mode);preserved(mode+' selected attrs before',v['before'],original,baseline)
                preserved(mode+' project after',v['after'],original,configured_model if mode=='attach' else baseline)
                info=v['attributeDetached'];same(mode+' default attrs',semantic(info['default']['raw']),default);same(mode+' configured attrs',semantic(info['configured']['raw']),full)
                check(mode+' detached and complete',info['default']['detached'] and info['configured']['detached'] and info['default']['provider']==info['configured']['provider']==0 and info['status']==info['endStatus']==0 and info['envAfterEnd']==0 and not info['activeAfterEnd'])
                same(mode+' detached history',info['configured']['history'],info['default']['history'])
                if mode=='discard':same('discard preserves full history',v['after']['history'],v['before']['history'])
                else:
                    same('attached attrs',semantic(info['attached']['raw']),full);check('attached provider',not info['attached']['detached'] and info['attached']['provider']!=0)
                    same('single add action',v['after']['history']['cursor'],1)
            for action,label,model,count in [('undo','attach-undo',baseline,0),('redo','attach-redo',configured_model,1),('undo','attach-undo-again',baseline,0)]:
                v=native(label,action);preserved(label,v['after'],original,model)
                step=native(label+'-inspect','attribute-detached','inspect');preserved(label+' inspect',step['after'],original,model)
                info=step['attributeDetached'];same(label+' membership count',info['mainCountBefore'],count)
                if count:same(label+' restored attributes',semantic(info['observed']['raw']),full)
        if a.matrix=='coercions':
            coercion=evidence(BATCH/'coercions-admission-live-v1/report.json');coercion_gate=evidence(BATCH/'coercions-admission-replay-v1/report.json')
            check('closed coercion admission',coercion['status']=='passed_coercion_attribute_input_admission' and coercion['restored'] and not coercion['pending_remote_completion'] and
                  coercion_gate['status']=='passed_raw_attribute_coercion_admission' and all(row['passed'] for row in coercion_gate['checks']))
            same('same coercion creation',coercion['creation_filetime'],report['creation_filetime'])
            for row in coercion_gate['inputs']:same('coercion admitted source '+row['path'],sha(row['path']),row['sha256'])
            coercion_build=evidence(BATCH/'coercions-native-build-v1/report.json')
            for relative in ('adapter/tests/attribute_input_tree.h','adapter/tests/probe_attribute_input.h','sdk/backend/live/sv_thunk.c'):
                same('same admitted code '+relative,next(r['sha256'] for r in coercion_build['sources'] if r['path']==relative),next(r['sha256'] for r in build['sources'] if r['path']==relative))
            same('fresh coercion history',[first['before']['history']['count'],first['before']['history']['cursor']],[0,0])
            converted=copy.deepcopy(original);converted.update(overrideBits=[bits(v) for v in (-7.,1.,-.625,0.,9.,0.,2.75,.5)],muted=1,evenSyllableDuration=0,
                   languageOverride='42',phonesetOverride='',phonemes=[[bits(v) for v in row]+[0] for row in ((-2.,1.,.25,0.),(.375,1.,0.,-1.))])
            converted_model=copy.deepcopy(baseline);seed_model=copy.deepcopy(baseline)
            for target_model,text in ((converted_model,'42'),(seed_model,'mandarin')):
                for track in target_model:
                    for ref in track['refs']:
                        if ref['uuid']==selected['uuid']:ref['notes'][0]['language']=text
            write_checked('typed-coercions','typed-coercions',original,converted,baseline,converted_model)
            for action,label,wanted,model in [('undo','typed-undo',original,baseline),('redo','typed-redo',converted,converted_model),('undo','typed-undo-again',original,baseline)]:
                v=native(label,action);preserved(label,v['after'],wanted,model);official(wanted)
            seeded=full_attributes(original);write_checked('seed-full','full',original,seeded,baseline,seed_model)
            unchanged=write_checked('nonarray-preserves','nonarray-phonemes',seeded,seeded,seed_model,seed_model)
            same('nonarray preserves entire history',unchanged['before']['history'],unchanged['after']['history'])
            mixed=copy.deepcopy(seeded);mixed['phonemes']=[[0x7fc00000]*3+[bits(1.),0]]
            filtered=copy.deepcopy(seeded);filtered['phonemes']=[]
            for prefix,mode,wanted in [('mixed','mixed-phonemes',mixed),('filtered','filtered-phonemes',filtered)]:
                write_checked(prefix,mode,seeded,wanted,seed_model,seed_model)
                for action,suffix,expected in [('undo','undo',seeded),('redo','redo',wanted),('undo','undo-again',seeded)]:
                    v=native(prefix+'-'+suffix,action);preserved(prefix+'-'+suffix,v['after'],expected,seed_model);official(expected)
            v=native('seed-undo','undo');preserved('seed-undo',v['after'],original,baseline);official(original)
        if a.matrix=='reject':
            same('fresh rejection history',[first['before']['history']['count'],first['before']['history']['cursor']],[0,0])
            for mode in ('capability','reject'):
                v=native(mode,'attribute-reject',mode)
                preserved(mode+' before',v['before'],original,baseline);preserved(mode+' after',v['after'],original,baseline)
                same(mode+' history',v['after']['history'],v['before']['history'])
                same(mode+' current',v['after']['current'],v['before']['current'])
                info=v['attributeRejection']
                check(mode+' eval finish',info['status']==info['finishStatus']==0 and not info['activeAfter'] and info['gui']==v['guiBefore'])
                same(mode+' commit count',info['commitsAfter']-info['commitsBefore'],1)
                rows=Path(report['steps'][-1]['lua_output']).read_text(encoding='utf-8').splitlines()
                decoded=[]
                for line in rows:
                    fields=line.split('\t');check(mode+' raw fields',len(fields)==7)
                    decoded.append([*fields[:2],*[bytes.fromhex(s).decode('utf-8') for s in fields[2:]]])
                report['steps'][-1]['lua_rows']=decoded;save()
                same(mode+' labels',[r[0] for r in decoded],['capability'] if mode=='capability' else ['capability','arity0','arity2','nil','false','true','number','string','continued'])
                for row in decoded[1:-1]:
                    same(row[0]+' rejected',row[1:5],['false','table','InvocationError','setAttributes'])
                    messages=({'arity0':('1 argument(s) expected, got 0.','预期 1 个参数，实际得到 0 个。'),
                               'arity2':('1 argument(s) expected, got 2.','预期 1 个参数，实际得到 2 个。')}.get(row[0]) or
                              ('Invalid input type.','无效的输入类型。'))
                    check(row[0]+' localized message',row[5] in messages)
        if a.matrix=='bounds':
            numeric_admission=evidence(BATCH/'bounds-admission-live-v1/report.json');numeric_gate=evidence(BATCH/'bounds-admission-replay-v1/report.json')
            check('closed independently verified numeric admission',numeric_admission['status']=='passed_numeric_attribute_input_admission' and numeric_admission['restored'] and
                  not numeric_admission['pending_remote_completion'] and numeric_gate['status']=='passed_raw_numeric_attribute_input_admission' and all(row['passed'] for row in numeric_gate['checks']))
            same('numeric admission exact process',numeric_admission['creation_filetime'],report['creation_filetime'])
            for row in numeric_gate['inputs']:same('numeric evidence '+row['path'],sha(row['path']),row['sha256'])
            admitted_build=evidence(BATCH/'bounds-native-build-v1/report.json')
            for relative in ('adapter/tests/attribute_input_tree.h','adapter/tests/probe_attribute_input.h','sdk/backend/live/sv_thunk.c'):
                same('identical admitted input source '+relative,next(r['sha256'] for r in admitted_build['sources'] if r['path']==relative),next(r['sha256'] for r in build['sources'] if r['path']==relative))
            arithmetic=evidence(BATCH/'bounds-static-replay-v1/report.json')
            check('real-byte own-process arithmetic gate',arithmetic['status']=='passed_static_and_own_process_attribute_clamps' and all(row['passed'] for row in arithmetic['checks']))
            for row in arithmetic['inputs']:same('arithmetic evidence '+row['path'],sha(row['path']),row['sha256'])
            same('fresh numeric history',[first['before']['history']['count'],first['before']['history']['cursor']],[0,0])
            finite=full_attributes(original);finite.update(overrideBits=[bits(v) for v in (-2.25,2.5,-3.75,3.5,-4.25,4.5,-5.75,5.5)],
                  phonemes=[[bits(v) for v in row]+[0] for row in ((-2.5,0.,1.,-1.),(2.5,1.,0.,1.))])
            numeric_model=copy.deepcopy(baseline)
            for track in numeric_model:
                for ref in track['refs']:
                    if ref['uuid']==selected['uuid']:ref['notes'][0]['language']='mandarin'
            write_checked('finite-clamps','finite-bounds',original,finite,baseline,numeric_model)
            nan=copy.deepcopy(finite);nan.update(overrideBits=[0x7fc00000]*8,phonemes=[[0x7fc00000]*4+[0] for _ in range(2)])
            write_checked('quiet-nan-reset','quiet-nan',finite,nan,numeric_model,numeric_model)
            for action,label,expected,expected_model in [('undo','nan-undo',finite,numeric_model),('redo','nan-redo',nan,numeric_model),
                                                        ('undo','nan-undo-again',finite,numeric_model),('undo','finite-undo',original,baseline)]:
                step=native(label,action);preserved(label,step['after'],expected,expected_model)
                same(label+' history cursor',step['after']['history']['cursor'],step['before']['history']['cursor']+(-1 if action=='undo' else 1));official(expected)
        if a.matrix=='clear':
            prior=evidence(BATCH/'write-live-v2/report.json');prior_gate=evidence(BATCH/'write-replay-v1/report.json')
            check('closed earlier full setter/history gate',prior['status']=='passed_fixed_attribute_setter_matrix' and prior['restored'] and not prior['pending_remote_completion'] and
                  prior_gate['status']=='passed_raw_fixed_attribute_setter_matrix' and all(row['passed'] for row in prior_gate['checks']))
            for row in prior_gate['inputs']:same('earlier setter evidence '+row['path'],sha(row['path']),row['sha256'])
            same('fresh clear history',[first['before']['history']['count'],first['before']['history']['cursor']],[0,0])
            seeded=full_attributes(original);seed_model=copy.deepcopy(baseline)
            for track in seed_model:
                for ref in track['refs']:
                    if ref['uuid']==selected['uuid']:ref['notes'][0]['language']='mandarin'
            write_checked('seed-nonempty','full',original,seeded,baseline,seed_model)
            unchanged=write_checked('missing-array-preserves','empty-object',seeded,seeded,seed_model,seed_model)
            same('missing-array keeps entire history',unchanged['after']['history'],unchanged['before']['history'])
            cleared=copy.deepcopy(seeded);cleared['phonemes']=[]
            clear=write_checked('clear-nonempty','empty-array',seeded,cleared,seed_model,seed_model)
            check('actually clear2 to0',len(clear['before']['noteAttributes']['phonemes'])==2 and clear['after']['noteAttributes']['phonemes']==[])
            for action,label,expected,expected_model in [('undo','clear-undo',seeded,seed_model),('redo','clear-redo',cleared,seed_model),
                                                        ('undo','clear-undo-again',seeded,seed_model),('undo','seed-undo',original,baseline)]:
                step=native(label,action);preserved(label,step['after'],expected,expected_model)
                same(label+' history cursor',step['after']['history']['cursor'],step['before']['history']['cursor']+(-1 if action=='undo' else 1));official(expected)
        plan=[('sparse','sparse',False),('full','full',False),('empty-object','empty-object',False),('empty-array','empty-array',False),('explicit-sparse','sparse',True)] if a.matrix=='basic' else []
        for label,mode,explicit in plan:
            wanted=copy.deepcopy(original);model=copy.deepcopy(baseline)
            if mode=='sparse':wanted['overrideBits'][0]=bits(.125)
            if mode=='full':
                wanted=full_attributes(original)
                for tr in model:
                    for ref in tr['refs']:
                        if ref['uuid']==selected['uuid']:ref['notes'][0]['language']='mandarin'
            if mode=='empty-array':wanted['phonemes']=[]
            write_checked(label,mode,original,wanted,baseline,model,explicit)
            changed=wanted!=original
            if not changed:continue
            for action,suffix,expected,expected_model in [('undo','undo',original,baseline),('redo','redo',wanted,model),('undo','undo-again',original,baseline)]:
                step=native(label+'-'+suffix,action);preserved(label+' '+suffix,step['after'],expected,expected_model)
                same(label+' '+action+' cursor',step['after']['history']['cursor'],step['before']['history']['cursor']+(-1 if action=='undo' else 1));official(expected)
        finish();rpc('ui.open_project',{'path':owner['fixture']['copy']});final=native('final-restored');preserved('final reopened',final['after'],original,baseline)
        same('history restored',final['after']['history']['cursor'],0)
        status={'basic':'passed_fixed_attribute_setter_matrix','clear':'passed_attribute_nonempty_clear_matrix','bounds':'passed_attribute_numeric_matrix','reject':'passed_attribute_rejection_matrix','coercions':'passed_attribute_coercion_matrix','detached':'passed_detached_attribute_transfer_matrix','pending':'passed_attribute_pending_rejection_matrix'}[a.matrix]
        report.update(status=status,restored=True);mutated=False
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        if admitted and not report['pending_remote_completion'] and process and process.state()==(True,None):
            try:
                finish()
                if mutated:
                    rpc('ui.open_project',{'path':owner['fixture']['copy']});v=native('failure-restored');preserved('failure reopen',v['after'],report['file_expected'],baseline);report['restored']=True
                for path in (owner['fixture']['copy'],owner['fixture']['source']):same('final fixture '+path,sha(path),owner['fixture']['sha256'])
                same('survived10 seconds',process.state(10000),(True,None))
            except Exception as exc:report['cleanup_failure']=repr(exc)
        if process:process.close()
        save();print(json.dumps({'status':report['status'],'steps':len(report['steps']),'restored':report['restored'],'pending':report['pending_remote_completion']}),flush=True)


if __name__=='__main__':main()
