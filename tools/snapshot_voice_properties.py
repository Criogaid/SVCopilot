"""Freeze current descriptive metadata for already independently known voices.

Test oracle only. Installation remains the native manager's decision. Reads
only the exact known voice m files and corresponding descriptive JSON records;
never loads license/session data or performs account/catalogue refresh.
"""
import argparse
import hashlib
import json
from pathlib import Path


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--physical',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();root=Path(__file__).resolve().parents[1];out=a.out.resolve()
    snapshots=out.with_suffix('')
    assert out.suffix=='.json' and out.is_relative_to(root/'captures') and not out.exists() and not snapshots.exists()
    data=json.loads(a.physical.read_text(encoding='utf8'))
    assert data['status']=='physical_metadata_decoded'
    data['physical_source']={'path':str(a.physical.resolve()),'sha256':sha(a.physical)}
    changes=[]
    snapshots.mkdir(parents=True)
    for index,voice in enumerate(data['voices']):
        assert sha(voice['metadata_path'])==voice['sha256']
        assert len(voice['catalogue_matches'])==1
        record=voice['catalogue_matches'][0];path=Path(record.get('source_path',record['path']))
        raw=path.read_bytes();description=json.loads(raw)
        assert description['name']==voice['name'] and description['vendor']==voice['vendor']
        assert isinstance(description['pitchRange'],str) and isinstance(description['languages'],list)
        assert all(isinstance(x,str) and x and ',' not in x for x in description['languages'])
        frozen=snapshots/('description-%02d.json'%index);frozen.write_bytes(raw)
        digest=hashlib.sha256(raw).hexdigest()
        changes.append({'path':str(path),'previous_sha256':record['sha256'],'current_sha256':digest,
                        'snapshot':str(frozen),
                        'language_names':description['languages'],'pitch_range':description['pitchRange']})
        record.update(source_path=str(path),path=str(frozen),sha256=digest)
    data['descriptive_metadata_snapshots']=changes
    out.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    out.with_suffix('.producer.py').write_bytes(Path(__file__).read_bytes())
    print(json.dumps(changes,ensure_ascii=False))


if __name__=='__main__':main()
