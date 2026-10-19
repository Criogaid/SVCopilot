"""Independently replay current native containers and their filesystem counterexample.

No host calls. Empty manager plus physical files is explicitly unresolved
inventory, never proof of no installed/activated voices.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
from audit_c_abi_ida import without_comments

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/voice-inventory-live-v1'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--checkpoint',type=Path);p.add_argument('--sources',type=Path)
    p.add_argument('--registry-publish',action='store_true',help='Replay the publication batch and its raw phase/timer gate')
    a=p.parse_args();live=a.live.resolve();out=a.out.resolve()
    batch=ROOT/'captures/revalidation-20261018/voice-registry-publish-v1' if a.registry_publish else BATCH
    if not live.is_relative_to(batch) or not out.is_relative_to(batch) or out.exists():raise ValueError('Use NEW batch output')
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'counts':{},'complete_inventory_verified':False,
            'limits':['Actual entry/version/product-item branches not exercised by empty live containers.',
                      'Positive/malformed branches have synthetic evidence only; physical files are not activation proof.']}
    def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
    def check(label,value):
        report['checks'].append({'label':label,'passed':bool(value)})
        if not value:raise AssertionError(label)
    def same(label,x,y):
        if isinstance(y,dict):
            check(label+' keys',isinstance(x,dict) and x.keys()==y.keys())
            for key in y:same(label+'/'+key,x[key],y[key])
        elif isinstance(y,list):
            check(label+' count',isinstance(x,list) and len(x)==len(y))
            for i,(value,want) in enumerate(zip(x,y)):same(label+f'/{i}',value,want)
        else:check(label,x==y and (type(y) is not bool or type(x) is bool))
    try:
        r=load(live/'report.json');check('runner completed',r['status']=='passed' and not r['pending_remote_completion'])
        check('executed runner preserved',sha(live/'tool.py')==sha(ROOT/'tools/probe_voice_inventory.py'))
        owner=load(r['ownership']['path']);check('exact owned detached host',sha(r['ownership']['path'])==r['ownership']['sha256'] and owner['new_pid']==r['pid'] and owner['after']==r['identity'] and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        fixture=load(r['fixture']['path']);check('source/copy unchanged',sha(r['fixture']['path'])==sha(owner['fixture']['source'])==r['fixture']['sha256']==owner['fixture']['sha256'])
        for path in (ROOT/'adapter/dwmapi.dll',Path(r['identity']['path']).with_name('dwmapi.dll')):check('deployed DLL identity '+str(path),sha(path)==owner['installed_after_sha256'])
        frames=r['calls'];same('three read-only RPC methods',[x['request']['method'] for x in frames],['sv_get_project_info','session.status','session.status'])
        for i,row in enumerate(frames):
            reply=json.loads(row['response']);check('complete raw RPC '+str(i),row['http_status']==200 and reply['id']==row['request']['id'] and 'error' not in reply)
            if i:check('session inactive '+str(i),reply['result']['active'] is False)
        check('one native read',len(r['steps'])==1)
        step=r['steps'][0];q=load(step['request']);native=load(step['output'])
        check('raw requests and results retained',sha(step['request'])==step['request_sha256'] and sha(step['output'])==step['output_sha256'])
        same('no mutation flags',[q['action'],q['explicit'],q['sdkVoice'],q['inventory']],['read',False,False,True])
        check('native driver completed/unloaded',step['driver_exit']==0 and 'run terminal 0\nunload thread ' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
        check('native GUI identity',native['pid']==r['pid'] and native['worker']!=native['guiBefore']==native['guiAfter'])
        same('native action status',[native['status'],native['setupStatus'],native['cleanupStatus'],native['snapshotValid']],[0,0,0,True])
        same('full before/after equality',native['before'],native['after'])
        raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative binary',hashlib.sha256(raw).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        ranges=[]
        for item in r['static_evidence']:
            evidence=load(item['path']);start,end=int(evidence['va'],16),int(evidence['end_va'],16)
            check('whole static bytes '+evidence['label'],sha(item['path'])==item['sha256'] and evidence['bytes_hex']==raw[start-0x140000000:end-0x140000000].hex())
            ranges.append({'label':evidence['label'],'address':start,'hex':evidence['bytes_hex']})
        literal=load(r['root_literals']['path']);check('root derivation evidence',sha(r['root_literals']['path'])==r['root_literals']['sha256'] and literal['input_sha256']==hashlib.sha256(raw).hexdigest())
        for item in literal['rows']:
            start=int(item['va'],16);data=bytes.fromhex(item['hex'])
            check('whole root literal '+item['value'],data==item['value'].encode()+b'\0' and raw[start-0x140000000:start-0x140000000+len(data)]==data)
            ranges.append({'label':'root literal '+item['value'],'address':start,'hex':item['hex']})
        same('requested whole code/string ranges',q['ranges'],ranges)
        range_count=24 if a.registry_publish else 15
        check(f'{range_count} loaded byte contracts',len(ranges)==range_count and len(native['loadedByteChecks'])==range_count)
        for i,(actual,want) in enumerate(zip(native['loadedByteChecks'],ranges)):
            check('loaded bytes '+str(i),actual['match'] is True and actual['actualHex']==want['hex'] and actual['label']==want['label'])
        build=load(r['helper_build']['path']);check('executed helper provenance',sha(r['helper_build']['path'])==r['helper_build']['sha256'] and build['status']=='passed')
        for item in build['sources']+build['outputs']:check('frozen helper '+item['path'],sha(item.get('snapshot',item['path']))==item['sha256'])
        data=native['before'];inventory=data['voiceInventory']
        check('typed initialized registry roots',inventory['vtable']==0x14158F3B0 and inventory['applicationVtable']==0x141592E80 and inventory['manager']>0 and inventory['application']>0)
        for symbol in ('Initialize','Enter','Leave'):check('actual WinAPI import '+symbol,inventory['import'+symbol]==inventory['expected'+symbol] and inventory['import'+symbol]>0)
        check('same host folder API import',inventory['folderImport']==inventory['folderExpected'] and inventory['folderImport']>0)
        same('lock gates and release',[inventory['lockApiMatches'],inventory['lockAcquired'],inventory['lockReleased']],[True,True,True])
        for key,items in (('arrayHeaderHex','entries'),('productsHeaderHex','products'),('catalogueHeaderHex','catalogue')):
            header=bytes.fromhex(inventory[key]);check('raw empty native header '+key,len(header)==16 and struct.unpack('<Qii',header)==(0,0,0) and inventory[items]==[])
        folder=bytes.fromhex(inventory['roamingAppDataWideHex']).decode('utf-16-le')
        same('host user folder exact UTF16',folder,inventory['roamingAppData']+'\0')
        root=Path(inventory['roamingAppData']).joinpath(*(item['value'] for item in literal['rows']))
        same('filesystem root from native code and OS',str(root),r['filesystem']['root'])
        check('native-derived root exists',root.is_dir() and r['filesystem']['exists'] is True)
        retained={row['relative']:row for row in r['filesystem']['entries']};actual=set()
        queue=[(root,0)]
        while queue:
            directory,depth=queue.pop()
            for item in os.scandir(directory):
                path=Path(item.path);relative=path.relative_to(root).as_posix();actual.add(relative)
                check('retained filesystem item '+relative,relative in retained)
                value=retained[relative];info=path.stat();linked=path.is_symlink() or path.is_junction()
                same('filesystem metadata '+relative,[path.is_dir(),linked,info.st_size,info.st_mtime_ns],[value['directory'],value['linked'],value['size'],value['mtime_ns']])
                if path.is_dir() and not linked and depth<2:queue.append((path,depth+1))
        same('bounded directory contents complete',sorted(actual),sorted(retained))
        dnni=[row for row in retained.values() if not row['directory'] and row['relative'].lower().endswith('.dnni') and row['size']>0]
        check('nonvacuous empty-registry counterexample',len(dnni)>0)
        saved_names={ref['database']['name'] for track in fixture['tracks'] for ref in [track['mainRef']]+track['groups'] if ref['database']['name']}
        check('project descriptors are distinct evidence',len(saved_names)>0)
        expected=[];library={g['uuid']:g for g in fixture['library']}
        for i,track in enumerate(fixture['tracks']):
            refs=[]
            for j,ref in enumerate([track['mainRef']]+track['groups']):
                group=track['mainGroup'] if not j else library[ref['groupID']]
                notes=[{'pitch':note['pitch'],'onset':note['onset'],'duration':note['duration'],'lyrics':note.get('lyrics',''),
                        'phonemes':note.get('phonemes',''),'detune':note.get('detune',0),'language':note.get('attributes',{}).get('languageOverride','')} for note in group['notes']]
                refs.append({'uuid':group['uuid'],'name':group.get('name',''),'offset':ref.get('blickOffset',0),'pitchOffset':ref.get('pitchOffset',0),'notes':notes})
            expected.append({'index':i,'name':track.get('name',''),'refs':refs})
        observed=json.loads(json.dumps(data['tracks']))
        for i,track in enumerate(observed):
            check('main UUID valid '+str(i),re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',track['refs'][0]['uuid']) is not None)
            track['refs'][0]['uuid']=expected[i]['refs'][0]['uuid']
        same('actual model still matches source fixture',observed,expected)
        check('inactive clean termination',data['sessionActive'] is False and r['host_after']=={'alive':True,'exit_code':None} and not r.get('cleanup_failure') and not any('probe_track_removal_native' in value.casefold() for value in r['module_paths']))
        before=batch/'before-v1'
        for item in load(before/'manifest.json'):
            archived=before/item['path'];relative=Path(item['path'])
            check('preserved baseline '+item['path'],sha(archived)==item['sha256'])
            if relative.suffix in ('.dll','.a'):check('product build unchanged '+item['path'],sha(ROOT/relative)==item['sha256'])
            elif relative.parts[0] in ('sdk','adapter') and 'tests' not in relative.parts and relative.name!='sv_layout.h' and relative.suffix in ('.c','.cpp','.h','.bat','.def'):
                check('product tokens unchanged '+item['path'],re.findall(r'\S',without_comments(archived.read_text(encoding='utf-8')))==re.findall(r'\S',without_comments((ROOT/relative).read_text(encoding='utf-8'))))
        def macros(path):return {k:v.strip() for k,v in re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',without_comments(Path(path).read_text(encoding='utf-8')),re.M)}
        old,new=macros(before/'sdk/backend/live/sv_layout.h'),macros(ROOT/'sdk/backend/live/sv_layout.h')
        added=new.keys()-old.keys()
        prior_count,added_count=(371,2) if a.registry_publish else (333,34)
        check(f'{prior_count} prior layout values unchanged',len(old)==prior_count and all(new.get(k)==v for k,v in old.items()))
        check(f'{added_count} scoped diagnostic additions',len(new)==prior_count+added_count and len(added)==added_count and all(k.startswith(('SV_DB_','SV_VA_DB_','SV_TAG_DB_','SV_TAG_VOICE_DB_','SV_TAG_PRODUCT_','SV_APP_FIELD_','SV_PRODUCT_')) for k in added))
        for folder in (ROOT/'sdk/backend/live',ROOT/'adapter/src'):
            for path in folder.glob('*'):
                if path.suffix not in ('.c','.cpp','.h') or path.name=='sv_layout.h':continue
                code=without_comments(path.read_text(encoding='utf-8'))
                check('new fields unused in product '+path.name,not any(re.search(r'\b'+key+r'\b',code) for key in added|{'SvVoiceArrayHeader','SvVoiceSharedPair','SvVoiceVersionVector','SvVoiceVersionKey'}))
        proof=load(BATCH/'build-equivalence-v1/report.json')
        check('actual C/archive objects unchanged',proof['status']=='passed' and len(proof['objects'])==3 and all(row['equal'] and sha(row['archive'])==row['archive_sha256'] and sha(row['member'])==row['built_sha256'] and sha(row['source'])==row['sha256'] for row in proof['objects']))
        if a.checkpoint:
            count=7 if a.registry_publish else 18
            cp=load(a.checkpoint);check(f'saved IDA{count} readback',cp['status']=='saved_and_readback_passed' and cp['readback_count']==count and sha(cp['idb_path'])==cp['idb_sha256'] and sha(cp['notes_path'])==cp['notes_sha256'])
        if a.registry_publish:
            from verify_voice_registry_publish import verify
            report['registry_state']=verify(ROOT,batch,raw,native,q,check,sha,load)
        if a.sources:
            for item in load(a.sources/'manifest.json'):check('final source '+item['path'],sha(a.sources/item['path'])==sha(ROOT/item['path'])==item['sha256'])
        report['counts']={'loaded_contracts':len(ranges),'manager_entries':0,'versions':0,'products':0,'catalogue':0,'filesystem_entries':len(retained),'physical_dnni_files':len(dnni),'project_named_bindings':len(saved_names)}
        report['conclusion']='Native initialized registry containers are empty despite physical DNNI files in host-derived data root; no installed/activated conclusion follows from empty registry or project bindings.'
        report['status']='passed_with_unresolved_inventory'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'status':report['status'],'checks':len(report['checks']),'counts':report['counts']}))


if __name__=='__main__':main()
