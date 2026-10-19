"""Regenerate catalogue inputs/C for the verified PitchControl result family."""
import argparse
import json
from pathlib import Path
import shutil
from generate_thunk_catalogue import render
from verify_pitch_control_reads_static import ROOT, BATCH, sha


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'changes':[]}
    try:
        for relative,status in (('static-replay-v2/report.json','passed_pitch_control_read_static'),('legacy-replay-v2/report.json','passed_raw_pitch_control_reads_legacy')):
            path=BATCH/relative;v=json.loads(path.read_bytes());assert v['status']==status and all(x['passed'] for x in v['checks'])
            for x in v['inputs']:assert sha(x['path'])==x['sha256']
            r['inputs'].append({'path':str(path),'sha256':sha(path)})
        maps={k:json.loads((ROOT/f'captures/thunk-{k}.json').read_bytes()) for k in ('tables','arities','returns')}
        assert render(**maps)==(ROOT/'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf-8')
        name='NoteGroup.getPitchControl';assert maps['returns'][name]=='PitchControlPoint'
        assert int(maps['tables'][name],16)==0x14159AA18 and maps['arities'][name]==1
        for k in maps:
            path=ROOT/f'captures/thunk-{k}.json';r['inputs'].append({'path':str(path),'sha256':sha(path)})
        maps['returns'][name]='PitchControl'
        for k,v in maps.items():(out/f'thunk-{k}.json').write_text(json.dumps(v,ensure_ascii=False,indent=1,sort_keys=True)+'\n',encoding='utf-8')
        (out/'sv_thunk_tables.c').write_text(render(**maps),encoding='utf-8')
        r.update(status='generated_verified_pitch_control_family',baseline_exact=True,
                 changes=[{'method':name,'before':'PitchControlPoint','after':'PitchControl','meaning':'bridge RTTI chooses Point or Curve'}])
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status']}))
if __name__=='__main__':main()
