"""Independent selected raw/official/file baseline replay; no host calls."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'limits':['Selected attached first Note normal-state attributes only; not mutation, bounds, pending or lifetime proof.']}
    def check(label,ok):r['checks'].append({'label':label,'passed':bool(ok)});assert ok,label
    def read(path,digest=None):
        path=Path(path).resolve();actual=sha(path)
        if digest:check('digest '+str(path),actual==digest)
        r['inputs'].append({'path':str(path),'sha256':actual});return json.loads(path.read_bytes().rstrip(b'\0'))
    try:
        live=read(a.live);check('closed read report',live['status']=='passed_attribute_read_baseline' and live['mode']=='read-only' and live['restored'] and not live['pending_remote_completion'])
        for row in live['inputs']:read(row['path'],row['sha256'])
        check('controller checks',all(row['passed'] for row in live['checks']))
        owner=read(next(row['path'] for row in live['inputs'] if row['path'].endswith('deployment-v1\\report.json')))
        fixture=read(owner['fixture']['copy'],owner['fixture']['sha256']);check('source unchanged',sha(owner['fixture']['source'])==owner['fixture']['sha256'])
        ti,ri=live['target']['track'],live['target']['ref'];track=fixture['tracks'][ti]
        group=track['mainGroup'] if ri==0 else next(g for g in fixture['library'] if g['uuid']==track['groups'][ri-1]['groupID'])
        check('file selected group',group['uuid']==live['target_uuid'] and group['notes'])
        saved=group['notes'][0].get('attributes',{});expected=dict(saved)
        for k in ('languageOverride','phonesetOverride'):expected.setdefault(k,'')
        for k in ('muted','evenSyllableDuration'):expected.setdefault(k,False)
        expected.setdefault('phonemes',[]);expected['phonemes']=[{k:v for k,v in p.items() if k!='alt'} for p in expected['phonemes']]
        wire=[]
        for row in live['calls']:
            if row['request']['method']=='bridge.call' and row['request']['params']['method']=='getAttributes':
                frame=json.loads(row['response']);check('official raw frame',row['http_status']==200 and 'error' not in frame);wire.append(frame['result'])
        check('one official getter',len(wire)==1);check('official getter vs file',wire[0]==expected)
        check('two read steps',len(live['steps'])==2)
        baseline=None
        keys=('rTone','rIntonation','dF0VbrMod','expValueX','expValueY','cTimeDispersion','cPhraseTailDispersion','cPitchDispersion')
        raw_expected={'overrideBits':[struct.unpack('<I',struct.pack('<f',saved[k]))[0] if k in saved else 0x7fc00000 for k in keys],
                      'muted':int(saved.get('muted',False)),'evenSyllableDuration':int(saved.get('evenSyllableDuration',False)),
                      'languageOverride':saved.get('languageOverride',''),'phonesetOverride':saved.get('phonesetOverride',''),
                      'phonemes':[[struct.unpack('<I',struct.pack('<f',p[k]))[0] if k in p else 0 if k=='strength' else 0x7fc00000
                                   for k in ('leftOffset','position','activity','strength')]+[p.get('alt',0)] for p in saved.get('phonemes',[])]}
        for step in live['steps']:
            q=read(step['request'],step['request_sha256']);v=read(step['output'],step['output_sha256'])
            check('only read action',q['action']=='read' and not q['explicit'])
            check('exact native completion',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check('actual GUI snapshot',v['snapshotValid'] and v['guiBefore']==v['guiAfter']!=v['worker'] and v['pid']==live['pid'] and all(v[k]==0 for k in ('setupStatus','status','cleanupStatus')))
            check('complete native ranges',len(v['loadedByteChecks'])==len(q['ranges']))
            image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
            check('authoritative original image',hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
            for actual,e in zip(v['loadedByteChecks'],q['ranges']):
                raw=bytes.fromhex(e['hex']);offset=e['address']-0x140000000
                check('original loaded '+e['label'],raw==image[offset:offset+len(raw)] and actual['match'] and actual['actualHex']==e['hex'])
            if baseline is None:baseline={k:v['before'][k] for k in ('tracks','history','current')}
            for side in ('before','after'):
                for k in baseline:check('all model/history/current preserved '+side+k,v[side][k]==baseline[k])
                attrs=v[side]['noteAttributes'];check('typed selected receiver',attrs['note']==attrs['typed']!=0)
                check('raw vs file '+side,{k:v for k,v in attrs.items() if k not in ('note','typed')}==raw_expected)
        r['status']='passed_raw_attribute_read_baseline'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks'])}))


if __name__=='__main__':main()
