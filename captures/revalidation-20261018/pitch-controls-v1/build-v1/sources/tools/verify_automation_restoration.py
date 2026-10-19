"""Replay restored Automation and full voice getter results from raw evidence.

Automation/voice expectations are independently rebuilt from the SVP and live
definition table bytes. Existing sample-reader comparisons are re-evaluated;
this does not claim a new independent oracle for all of that reader's fields.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/automation-setters-v1'
def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def f32(value):return struct.unpack('<f',struct.pack('<f',value))[0]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'inputs':[],'counts':{'definitions':0,'point_lists':0,'points':0,'voices':0}}
    def check(label,value):report['checks'].append({'label':label,'passed':bool(value)});assert value,label
    def same(label,x,y):check(label,x==y)
    def retained(path):
        report['inputs'].append({'path':str(Path(path).resolve()),'sha256':sha(path)});return load(path)
    try:
        matrix=retained(BATCH/'live-v1/report.json');check('matrix terminal',matrix['status']=='passed' and not matrix['pending_remote_completion'])
        fixture=retained(matrix['fixture']['path']);same('file hash',sha(matrix['fixture']['path']),matrix['fixture']['sha256'])
        library={g['uuid']:g for g in fixture['library']};groups={**library,**{('main',i):t['mainGroup'] for i,t in enumerate(fixture['tracks'])}}
        def frames(path,expected):
            rows=[json.loads(line) for line in (path/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
            same('retained raw RPC '+path.name,rows,expected)
            for row in rows:
                frame=json.loads(row['response']);same('RPC envelope id',frame['id'],row['request']['id'])
                check('successful read envelope',row['http_status']==200 and 'result' in frame and 'error' not in frame)
            return rows
        curves_path=BATCH/'restored-curves-v1';curves=retained(curves_path/'report.json')
        check('restored curves terminal',curves['status']=='passed_sample_definition_reads' and curves['pid']==matrix['pid'] and curves['identity']==matrix['identity'])
        same('curves fixture identity',curves['fixture'],matrix['fixture'])
        memory=curves['memory'];tables=[bytes.fromhex(x['hex']) for x in memory if x['label'].startswith('definition table ')]
        check('complete stable table',len(tables)==2 and tables[0]==tables[1] and len(tables[0])==616)
        octets={int(x['address'],16):bytes.fromhex(x['hex']) for x in memory if len(x['hex'])==2}
        def string(address):
            result=bytearray()
            for i in range(4096):
                byte=octets[address+i]
                if byte==b'\0':return result.decode('utf-8')
                result.extend(byte)
            raise AssertionError('missing String terminator')
        definitions={}
        for i in range(11):
            row=tables[0][i*56:(i+1)*56];display,name=struct.unpack_from('<QQ',row,8)
            definitions[string(name)]={'displayName':string(display),'typeName':string(name),
                                      'range':list(struct.unpack_from('<ff',row,24)),'defaultValue':struct.unpack_from('<f',row,52)[0]}
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        for row in curves['static_evidence']:
            e=retained(row['path']);start,end=int(e['va'],16),int(e['end_va'],16)
            same('restored static hash',sha(row['path']),row['sha256'])
            same('restored static bytes',e['bytes_hex'],image[start-0x140000000:end-0x140000000].hex())
            loaded=[m for m in memory if m['label']==e['label']]
            check('restored complete loaded range',len(loaded)==1 and loaded[0]['hex']==e['bytes_hex'] and loaded[0]['address']==e['va'])
        handles={};seen=set()
        for row in frames(curves_path,curves['calls']):
            q=row['request'];params=q['params'];value=json.loads(row['response'])['result']
            if q['method']=='bridge.free':check('curve handle released',params['handle'] in handles);del handles[params['handle']];continue
            if q['method']!='bridge.call':check('curve outer getter',q['method'] in ('session.status','sv_get_project_info'));continue
            name,args_=params['method'],params['args'];parent=handles.get(params.get('handle'));binding=None
            if name=='getProject':binding=('Project',)
            elif name=='getNumTracks':same('restored Track count',value,len(fixture['tracks']))
            elif name=='getNumNoteGroupsInLibrary':same('restored library count',value,len(library))
            elif name=='getNoteGroup':binding=('Library',)
            elif name=='getTrack':binding=('Track',args_[0]-1)
            elif name=='getGroupReference':binding=('Ref',parent[1],args_[0]-1)
            elif name=='getTarget':
                t,r=parent[1:];binding=('Group',('main',t) if r==0 else fixture['tracks'][t]['groups'][r-1]['groupID'])
            elif name=='getUUID':
                if parent[0]=='Library':check('library UUID membership',value in library);handles[params['handle']]=('Group',value)
                else:same('file Group UUID',value,groups[parent[1]]['uuid'])
            elif name=='getParameter':binding=('Curve',parent[1],args_[0])
            elif name in ('getType','getDefinition','getAllPoints'):
                check('typed Curve handle',parent[0]=='Curve');key,kind=parent[1:]
                if name=='getType':same('restored curve type',value,kind)
                elif name=='getDefinition':same('independent native definition',value,definitions[kind]);report['counts']['definitions']+=1
                else:
                    flat=groups[key]['parameters'][kind]['points'];wanted=[[flat[i],f32(flat[i+1])] for i in range(0,len(flat),2)]
                    same('independent restored points',value,wanted);check('unique restored curve',(key,kind) not in seen);seen.add((key,kind))
                    report['counts']['point_lists']+=1;report['counts']['points']+=len(wanted)
            else:raise AssertionError('Unexpected getter '+name)
            if binding:
                token=value['__handle__'];check('fresh curve token',token not in handles);handles[token]=binding
        check('all curve handles freed',not handles)
        same('all file curves read',seen,{(key,kind) for key,group in groups.items() for kind in group['parameters']})
        same('unchanged curve session bookkeeping',curves['session_after'],curves['session_before'])
        voices_path=BATCH/'restored-voices-v1';voices=retained(voices_path/'report.json')
        check('voice reader terminal',voices['status']=='passed' and voices['identity']==matrix['identity'] and voices['ownership']==matrix['ownership'])
        same('voice fixture identity',voices['fixture'],matrix['fixture'])
        scalars=('paramLoudness','paramTension','paramBreathiness','paramGender','paramToneShift','consonantStrength')
        expected=[]
        for track in fixture['tracks']:
            refs=[]
            for ref in [track['mainRef']]+track['groups']:
                source=ref['voice'];value={key:f32(source[key]) for key in scalars if key in source}
                value.update(vocalModeParams=source.get('vocalModeParams',{}),singers=source.get('choirNumStems',1),spacing=f32(source.get('choirSeatingSeparation',0.7)))
                refs.append(value)
            expected.append(refs)
        handles={};voice_seen=[]
        for row in frames(voices_path,voices['calls']):
            q=row['request'];params=q['params'];value=json.loads(row['response'])['result']
            if q['method']=='bridge.free':check('voice handle release',params['handle'] in handles);del handles[params['handle']];continue
            if q['method']!='bridge.call':check('voice outer getter',q['method'] in ('session.status','sv_get_project_info'));continue
            name,args_=params['method'],params['args'];parent=handles.get(params.get('handle'));binding=None
            if name=='getProject':binding=('Project',)
            elif name=='getTrack':binding=('Track',args_[0]-1)
            elif name=='getGroupReference':binding=('Ref',parent[1],args_[0]-1)
            elif name=='getVoice':same('full voice/mode file oracle',value,expected[parent[1]][parent[2]]);voice_seen.append(parent[1:]);report['counts']['voices']+=1
            elif name=='getNumTracks':same('voice Track count',value,len(expected))
            elif name=='getName':same('voice Track name',value,fixture['tracks'][parent[1]]['name'])
            elif name=='getNumGroups':same('voice Ref count',value,len(expected[parent[1]]))
            else:raise AssertionError('Unexpected voice getter '+name)
            if binding:
                token=value['__handle__'];check('fresh voice token',token not in handles);handles[token]=binding
        same('all42 voice routes',voice_seen,[(t,r) for t,refs in enumerate(expected) for r in range(len(refs))]);check('all voice handles freed',not handles)
        same('three final native steps',len(voices['steps']),3)
        wanted=copy_matrix=matrix['baseline']
        # Build the preservation projection without modifying the retained input.
        import copy
        wanted=copy.deepcopy(copy_matrix)
        for track in wanted:
            track.pop('mixer')
            for ref in track['refs']:ref.pop('database');ref.pop('localDatabase')
        for row in voices['steps']:
            q,value=retained(row['request']),retained(row['output'])
            check('voice native terminal/GUI',row['driver_exit']==0 and row['driver_stdout'].endswith('unload terminal 1\n') and value['guiBefore']==value['guiAfter']!=value['worker'] and value['snapshotValid'] and value['status']==value['setupStatus']==value['cleanupStatus']==0)
            check('voice native reads only',q['action'] in ('read','finish'))
            same('voice native before preservation',value['before']['tracks'],wanted);same('voice native after preservation',value['after']['tracks'],wanted)
        content=retained(BATCH/'restored-content-v1/report.json');check('existing content reader terminal',content['status']=='passed' and content['before']==matrix['identity']==content['after'])
        same('existing content comparison count',len(content['checks']),3770)
        for row in content['checks']:
            tolerance=row.get('tolerance');actual,expected_value=row['actual'],row['expected']
            passed=abs(actual-expected_value)<=tolerance if tolerance is not None and isinstance(actual,(int,float)) else actual==expected_value
            check('re-evaluated existing comparison '+row['path'],passed)
        rows=[json.loads(line) for line in (BATCH/'restored-content-v1/rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        same('existing content raw request count',len(rows),content['calls'])
        for row in rows:
            q=row['request'];frame=json.loads(row['response'])
            check('existing content raw envelope',row['http_status']==200 and frame['id']==q['id'] and 'result' in frame and 'error' not in frame)
            if q['method']=='bridge.call':check('existing content getter only',q['params']['method'].startswith(('get','is')))
            else:check('existing content allowed read/free',q['method'] in ('bridge.free','session.status','bridge.ping','sv_get_project_info','sv_get_track_info','sv_get_track_name','sv_get_notes','sv_timeaxis_info','sv_timeaxis_get_tempo','sv_timeaxis_get_meter'))
        same('complete restored counts',report['counts'],{'definitions':351,'point_lists':351,'points':84,'voices':42})
        check('final exact survival/unloaded',voices['host_after_cleanup']=={'alive':True,'exit_code':None} and not any('probe_track_removal_native' in path.lower() for path in voices['module_paths']))
        check('final native inactive',value['after']['sessionActive'] is False)
        report['status']='passed_sample_automation_restoration'
    except Exception as error:report.update(status='failed',failure=repr(error));raise
    finally:(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'checks':len(report['checks']),'counts':report['counts']}))


if __name__=='__main__':main()
