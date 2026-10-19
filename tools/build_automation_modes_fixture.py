"""Generate reduced missing-mode read fixtures; preserve Notes/voices/points."""
import argparse,copy,json,shutil
from pathlib import Path
from extract_automation_modes_ida import ROOT,BATCH
from revalidate_sample_reads import sha

def generate(source,mode):
    selected=[]
    for count in (4,25,1):
        selected.append(next(g for g in source['library'] if any(len(c.get('points',[]))==count*2 for c in g['parameters'].values())))
    ids={g['uuid'] for g in selected};assert len(ids)==3
    track=next(t for t in source['tracks'] if ids.issubset({r['groupID'] for r in t['groups']}))
    result=copy.deepcopy(source);result['library']=copy.deepcopy(selected);result['tracks']=[copy.deepcopy(track)]
    result['tracks'][0]['groups']=[copy.deepcopy(r) for r in track['groups'] if r['groupID'] in ids]
    assert len(result['tracks'][0]['groups'])==3
    for group in result['library']:
        for curve in group['parameters'].values():
            if curve.get('points'):curve['mode']=mode
    assert not result['library'][0]['parameters']['pitchDelta']['points']
    result['library'][0]['parameters']['pitchDelta']['mode']=mode
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    source=ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp';original=source.read_bytes();data=json.loads(original.rstrip(b'\0'));r={'status':'incomplete','source':{'path':str(source),'sha256':sha(source)},'tool_sha256':sha(Path(__file__)),'fixtures':[],'limits':['Generated read fixtures, not setter/undo proof. Source and original disposable copy remain unchanged.']}
    for mode in ('linear','cosine'):
        fixture=generate(data,mode);path=out/(mode+'.svp');path.write_text(json.dumps(fixture,ensure_ascii=False,separators=(',',':')),encoding='utf-8');assert source.read_bytes()==original
        r['fixtures'].append({'mode':mode,'path':str(path),'sha256':sha(path),'tracks':1,'groups':3,'nonemptyPoints':30,'notes':sum(len(g['notes']) for g in fixture['library'])})
    r['status']='generated_missing_mode_fixtures';(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print(json.dumps(r))
if __name__=='__main__':main()
