"""Offline oracle regression: large integral times must never use tolerance."""
import argparse
import hashlib
import json
from pathlib import Path

import probe_track_retention as probe


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve()
    if out.exists() or not out.is_relative_to(probe.BATCH):raise ValueError('Use NEW batch output')
    out.mkdir(parents=True)
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    (out/'probe.py').write_bytes(Path(probe.__file__).read_bytes())
    cases=[('one blick above 2^53',2**53+1,2**53,False),
           ('one stamp unit above 2^60',2**60+1,2**60,False),
           ('float rounded large expected integer',float(2**53+1),2**53+1,False),
           ('exact large integer',2**60,2**60,True),
           ('nested integral mismatch',{'points':[[2**53+1,0.5]]},{'points':[[2**53,0.5]]},False),
           ('integer vs bool',True,1,False),('bool vs integer',1,True,False),
           ('float noise',0.500000001,0.5,True),('float change',0.501,0.5,False),
           ('NaN',float('nan'),0.5,False),('infinity',float('inf'),float('inf'),False)]
    rows=[{'label':label,'actual_result':probe.equal(x,y),'expected_result':want} for label,x,y,want in cases]
    for row in rows:row['passed']=row['actual_result']==row['expected_result']
    report={'status':'passed' if all(row['passed'] for row in rows) else 'failed','checks':rows,
            'probe_sha256':hashlib.sha256(Path(probe.__file__).read_bytes()).hexdigest(),
            'limit':'Offline comparator regression, no host operation or additional ABI coverage.'}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'checks':len(rows)}))
    if report['status']!='passed':raise AssertionError('Comparator regression')


if __name__=='__main__':main()
