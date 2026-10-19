"""Independently check public project-binding C queries against the saved project; no host calls."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from audit_c_abi_ida import without_comments

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/project-singers-v1'


def tokens(path):
    # Lexical provenance check; retain literal contents and identifier boundaries.
    return re.findall(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\w+|[^\s]',
                      without_comments(Path(path).read_text(encoding='utf-8')))


def descriptor(track,index):
    raw=([track['mainRef']]+track['groups'])[index]['database'];result=dict(raw)
    if index and not raw['name']:
        result=dict(track['mainRef']['database'])
        if raw['languageOverride']:
            result['languageOverride']=raw['languageOverride'];result['phonesetOverride']=raw['phonesetOverride']
        if raw['version']!='-2':result['version']=raw['version']
    if result['version']=='-2':result['version']='-1'
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--fixed',action='store_true')
    parser.add_argument('--sources',type=Path)
    parser.add_argument('--checkpoint',type=Path)
    parser.add_argument('--executed-controller-sha256',help='Explicit historical controller anchor when current source has changed')
    parser.add_argument('--historical',action='store_true',help='Require unchanged current readers/aggregation and retain original deployed DLL identity')
    args=parser.parse_args();out=args.out.resolve();live=args.live.resolve()
    if args.historical and (not args.fixed or args.sources or args.checkpoint):parser.error('--historical requires --fixed and excludes global source/checkpoint checks')
    assert out.is_relative_to(BATCH) and live.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'observed_defects':[],
            'limits':['Sample has five distinct names; >8/>16 and a distinct extra-ref-only name need separate boundary evidence.',
                      'Project bindings never prove installed or activated inventory.']}
    def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
    def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    def check(label,value):
        report['checks'].append({'label':label,'passed':bool(value)});assert value,label
    try:
        if args.historical:
            from verify_voice_state import compare_voice_readers
            compare_voice_readers(BATCH/'build-inputs-v1', lambda label,x,y: check(label,x==y), project=True)
            report['limits'].append('Current typed reads, public layouts and project aggregation/wire owners match; original raw GUI/worker/capacity/membership records retain historical ownership. Not installation or activation.')
        runner=load(live/'report.json');check('runner completed',runner['status']=='passed' and not runner['pending_remote_completion'])
        report['executed_controller_sha256']=sha(live/'tool.py')
        if args.executed_controller_sha256 or args.fixed:
            check('executed controller provenance',sha(live/'tool.py')==(args.executed_controller_sha256 or sha(ROOT/'tools/probe_voice_inventory.py')))
        else:
            report['limits'].append('Historical controller retained without an independent hash anchor; no provenance claim from self-comparison.')
        owner=load(runner['ownership']['path']);check('exact ownership',sha(runner['ownership']['path'])==runner['ownership']['sha256'] and owner['after']==runner['identity'] and owner['new_pid']==runner['pid'])
        saved=load(runner['fixture']['path']);check('source/copy preserved',sha(runner['fixture']['path'])==sha(owner['fixture']['source'])==owner['fixture']['sha256'])
        for path in ((BATCH/'final-sources-v1/adapter/dwmapi.dll',) if args.historical else (ROOT/'adapter/dwmapi.dll',Path(runner['identity']['path']).with_name('dwmapi.dll'))):
            check('deployed identity '+str(path),sha(path)==owner['installed_after_sha256'])
        step=runner['steps'][0];request=load(step['request']);native=load(step['output'])
        check('raw native artifacts retained',sha(step['request'])==step['request_sha256'] and sha(step['output'])==step['output_sha256'])
        check('read only and GUI',request['action']=='read' and request['projectSingers'] is True and not request['explicit'] and native['guiBefore']==native['guiAfter']!=native['worker'] and native['pid']==runner['pid'])
        check('native completed/unloaded',step['driver_exit']==0 and step['driver_stdout'].endswith('unload terminal 1\n') and native['status']==native['setupStatus']==native['cleanupStatus']==0 and native['snapshotValid'])
        check('same before/after and inactive',native['before']==native['after'] and native['before']['sessionActive'] is False)
        check('loaded path',Path(native['before']['path']).resolve()==Path(runner['fixture']['path']).resolve())
        raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative image',hashlib.sha256(raw).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        check('15 loaded ranges',len(request['ranges'])==len(native['loadedByteChecks'])==15)
        for actual,want in zip(native['loadedByteChecks'],request['ranges']):
            start=want['address']-0x140000000;body=bytes.fromhex(want['hex'])
            check('loaded bytes '+want['label'],actual['match'] and actual['actualHex']==want['hex'] and raw[start:start+len(body)]==body)
        if 'cold_session_finish' in runner:
            finish=runner['cold_session_finish'];fq=load(finish['request']);fv=load(finish['output'])
            check('retained cold finish raw',sha(finish['request'])==finish['request_sha256'] and sha(finish['output'])==finish['output_sha256'])
            check('separate owned cold finish',runner['initial_session_active'] is True and fq['action']=='finish' and
                  fq['expectedPath']==request['expectedPath'] and not fq['explicit'] and not fq['projectSingers'] and not fq['workerSingers'])
            check('cold finish native completion',finish['driver_exit']==0 and finish['driver_stdout'].endswith('unload terminal 1\n') and
                  fv['pid']==runner['pid'] and fv['snapshotValid'] and fv['guiBefore']==fv['guiAfter']==native['guiBefore']!=fv['worker'] and
                  fv['status']==fv['setupStatus']==fv['cleanupStatus']==0)
            check('cold finish all loaded bytes',fv['loadedByteChecks']==native['loadedByteChecks'] and fq['ranges']==request['ranges'])
            fb,fa=dict(fv['before']),dict(fv['after'])
            check('cold finish active to inactive',fb.pop('sessionActive') is True and fa.pop('sessionActive') is False)
            check('cold finish retains all captured fields',fb==fa)
            check('cold finish content retained into read',fa=={k:v for k,v in native['before'].items() if k not in ('sessionActive','projectSingers')})
        library={g['uuid']:g for g in saved['library']}
        check('all sample tracks retained',len(native['before']['tracks'])==len(saved['tracks']))
        for t,(observed,track) in enumerate(zip(native['before']['tracks'],saved['tracks'])):
            check(f'track {t} name/index',observed['name']==track.get('name','') and observed['index']==t)
            refs=[track['mainRef']]+track['groups']
            check(f'track {t} reference count',len(observed['refs'])==len(refs))
            for r,(got,ref) in enumerate(zip(observed['refs'],refs)):
                group=track['mainGroup'] if r==0 else library[ref['groupID']]
                check(f'track {t} ref {r} offsets/name',got['offset']==ref.get('blickOffset',0) and got['pitchOffset']==ref.get('pitchOffset',0) and got['name']==group.get('name',''))
                check(f'track {t} ref {r} UUID',bool(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',got['uuid'])) if r==0 else got['uuid']==group['uuid'])
                expected_notes=[{'pitch':n['pitch'],'onset':n['onset'],'duration':n['duration'],'lyrics':n.get('lyrics',''),
                                 'phonemes':n.get('phonemes',''),'detune':n.get('detune',0),'language':n.get('attributes',{}).get('languageOverride','')}
                                for n in group['notes']]
                check(f'track {t} ref {r} all seven note fields',got['notes']==expected_notes)
        actual=native['before']['projectSingers'];names={};expected_refs=[]
        if args.fixed:
            check('worker public C queries match GUI',request['workerSingers'] and native['workerProjectSingers']==actual)
            check('typed invalid arguments preserve buffer',[actual['nullStatus'],actual['zeroStatus'],actual['negativeStatus']]==[-2,-3,-3] and bytes.fromhex(actual['invalidBufferHex'])==b'\xA5'*480)
        keys=['name','language','phoneset','languageOverride','phonesetOverride','backendType','version']
        for t,track in enumerate(saved['tracks']):
            for r in range(len(track['groups'])+1):
                db=descriptor(track,r)
                packed=b''.join(db[key].encode()+b'\0'+bytes(cap-len(db[key].encode())-1) for key,cap in zip(keys,[64]+[32]*6))
                expected_refs.append({'track':t,'ref':r,'status':0,'rawHex':packed.hex(),'name':db['name'],'language':db['language'],'version':db['version']})
                if db['name'] and db['name'] not in names:names[db['name']]={'name':db['name'],'vendor':'','version':db['version'],'language':db['language'],'pitchRange':'','vdbUri':db['name']}
        expected=list(names.values());check('all effective descriptors match independent file oracle',actual['refs']==expected_refs)
        check('exact project count',actual['count']==len(expected))
        check('all scan capacities exercised',[row['capacity'] for row in actual['scans']]==[1,8,16,64])
        for row in actual['scans']:
            capacity=row['capacity'];enough=capacity>=len(expected)
            want=expected if enough else expected[:capacity]
            status=len(want) if enough or not args.fixed else -7
            check('scan result status '+str(capacity),row['status']==status)
            check('scan complete items '+str(capacity),row['items']==(want if status>=0 else []))
            buffer=bytes.fromhex(row['bufferHex']);check('complete raw buffer '+str(capacity),len(buffer)==capacity*480)
            if args.fixed and status<0:check('small buffer unchanged',buffer==b'\xA5'*len(buffer))
            if status>=0:
                encoded=b''.join(b''.join(item[key].encode()+b'\0'+bytes(size-len(item[key].encode())-1) for key,size in zip(('name','vendor','version','language','pitchRange','vdbUri'),(64,64,32,32,32,256))) for item in want)
                check('raw C records '+str(capacity),buffer[:len(encoded)]==encoded)
                check('unused buffer records untouched '+str(capacity),buffer[len(encoded):]==b'\xA5'*(len(buffer)-len(encoded)))
        check('raw query sequence complete',[row['query'] for row in actual['queries']]==request['singerQueries'])
        check('file-derived exact/decorated query coverage',request['singerQueries']==[None,'','__missing_voice__']+list(names)+['__prefix__'+name+'__suffix__' for name in names])
        for row in actual['queries']:
            correct=row['query'] in names
            if row['valid']!=correct:report['observed_defects'].append({'kind':'substring accepted','query':row['query'],'expected':correct,'actual':row['valid']})
        check('query semantics',not report['observed_defects'] if args.fixed else len(report['observed_defects'])==len(expected))
        frames={}
        for row in runner['calls']:
            frame=json.loads(row['response']);method=row['request']['method']
            check('retained wire envelope '+method,row['http_status']==200 and frame['id']==row['request']['id'] and frame['jsonrpc']=='2.0' and not row.get('failure'))
            frames[method]=frame
        listing=frames['sv_list_singers']['result'];expected_wire=[{('lang' if key=='language' else key):value for key,value in item.items()} for item in expected]
        check('project wire matches oracle',listing=={'count':len(expected),'singers':expected_wire})
        installed=frames['sv_list_installed_singers']
        if args.fixed:check('installed inventory not forged',installed['error']['sdkCode']==-6 and installed['error']['code']==-32006 and 'result' not in installed)
        else:
            check('legacy installed alias reproduces project list',installed['result']==listing)
            report['observed_defects'].append({'kind':'installed alias returns project bindings','count':listing['count']})
        check('clean survival',runner['host_after']=={'alive':True,'exit_code':None} and not runner.get('cleanup_failure') and not any('probe_track_removal_native' in path.lower() for path in runner['module_paths']))
        helper=load(runner['helper_build']['path'])
        check('helper build provenance',helper['status']=='passed' and sha(runner['helper_build']['path'])==runner['helper_build']['sha256'])
        for row in helper['sources']+helper['outputs']:
            check('frozen helper '+row['path'],sha(row.get('snapshot',row['path']))==row['sha256'])
        if args.fixed:
            if not args.historical:
                for row in helper['sources']:check('helper current tokens '+row['path'],tokens(row['snapshot'])==tokens(ROOT/row['path']))
            check('deployment completed and detached',owner['status']=='deployed_and_open_readback_passed' and owner['old_host_exited'] and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
            for row in owner['build_logs']:check('successful build retained '+row['path'],sha(row['path'])==row['sha256'])
            before=BATCH/'before-v1';built=BATCH/'build-inputs-v1'
            for row in load(before/'manifest.json'):check('baseline preserved '+row['path'],sha(before/row['path'])==row['sha256'])
            for row in load(built/'manifest.json'):
                path=Path(row['path']);check('build input retained '+row['path'],sha(built/path)==row['sha256'])
                if not args.historical and path.parts[0] in ('sdk','adapter') and 'tests' not in path.parts:
                    if path.suffix in ('.c','.cpp','.h'):check('current product tokens '+row['path'],tokens(built/path)==tokens(ROOT/path))
                    elif path.suffix in ('.bat','.def'):check('current build recipe '+row['path'],sha(ROOT/path)==row['sha256'])
            def macros(path):return {k:v.strip() for k,v in re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',without_comments(path.read_text(encoding='utf-8')),re.M)}
            old,new=macros(before/'sdk/backend/live/sv_layout.h'),macros(ROOT/'sdk/backend/live/sv_layout.h')
            if not args.historical:check('all373 layout macros unchanged',len(old)==373 and old==new)
            proof=load(BATCH/'build-equivalence-v2/report.json')
            check('two archive object proofs',proof['status']=='passed' and len(proof['objects'])==2)
            for row in proof['objects']:
                archive=BATCH/'final-sources-v1/sdk/lib'/Path(row['archive']).name if args.historical else Path(row['archive'])
                check('archive object '+row['source'],row['equal'] and sha(archive)==row['archive_sha256'] and
                      sha(row['built'])==sha(row['member'])==row['built_sha256']==row['archive_member_sha256'] and
                      sha(built/'sdk'/row['source'])==row['source_sha256'])
            if not args.historical:
                check('adapter export definition unchanged',sha(ROOT/'adapter/dwmapi.def')==sha(before/'adapter/dwmapi.def'))
                check('public C declaration tokens unchanged',tokens(ROOT/'sdk/include/sv_sdk.h')==tokens(before/'sdk/include/sv_sdk.h'))
            import pefile
            report['exports']={}
            for path in ('adapter/dwmapi.dll','sdk/lib/sv_mock.dll'):
                def exports(file):
                    with pefile.PE(str(file)) as pe:
                        return sorted((s.name.decode('ascii') if s.name else '',s.ordinal,s.forwarder.decode('ascii') if s.forwarder else '')
                                      for s in pe.DIRECTORY_ENTRY_EXPORT.symbols)
                current_exports=exports(BATCH/'final-sources-v1'/path if args.historical else ROOT/path)
                check('actual PE exports unchanged '+path,current_exports==exports(before/path))
                report['exports'][path]={'sha256':sha(BATCH/'final-sources-v1'/path if args.historical else ROOT/path),'count':len(current_exports)}
        if args.checkpoint:
            cp=load(args.checkpoint)
            check('IDA note saved/read back',cp['status']=='saved_and_readback_passed' and cp['readback_count']==1 and
                  sha(cp['idb_path'])==cp['idb_sha256'] and sha(cp['notes_path'])==cp['notes_sha256'])
        if args.sources:
            for row in load(args.sources/'manifest.json'):check('final source '+row['path'],sha(args.sources/row['path'])==sha(ROOT/row['path'])==row['sha256'])
        report['complete_inventory_verified']=False
        report.update(status='passed_fixed_sample' if args.fixed else 'verified_legacy_defects',project_names=len(expected),refs=len(expected_refs))
    except Exception as exc:
        report.update(status='failed',failure=repr(exc));raise
    finally:
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'status':report['status'],'checks':len(report['checks']),'defects':len(report['observed_defects'])}))


if __name__=='__main__':main()
