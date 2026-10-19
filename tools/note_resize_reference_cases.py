"""Select existing sample references; no fixture or host state changes."""
from extract_note_resize_reference_ida import ROOT,BATCH,PRIOR
UNIT=705600000//8

def cases(fixture,admission=False):
    groups={g['uuid']:g for g in fixture['library']}
    def aliases(gid):return [{'track':ti,'ref':ri} for ti,t in enumerate(fixture['tracks']) for ri,r in enumerate(t['groups'],1) if r['groupID']==gid]
    rows=[(ti,ri,r,groups[r['groupID']]) for ti,t in enumerate(fixture['tracks']) for ri,r in enumerate(t['groups'],1)]
    shared=next(x for x in rows if x[2]['blickOffset']%UNIT and len(aliases(x[2]['groupID']))==2 and x[3]['notes'])
    origin=next(x for x in rows if x[2]['blickOffset']>0 and x[3]['notes'] and x[3]['notes'][0]['onset']==0)
    ti,ri,r,g=shared;n=g['notes'];touch=next(i for i in range(1,len(n)-1) if n[i-1]['onset']+n[i-1]['duration']==n[i]['onset'] and n[i]['onset']+n[i]['duration']==n[i+1]['onset']);gap=next(i for i,x in enumerate(n[:-1]) if n[i+1]['onset']-x['onset']-x['duration']>2*UNIT)
    def row(label,target,chosen,left,pixels):
        ti,ri,r,g=target
        return {'label':label,'track':ti,'ref':ri,'uuid':g['uuid'],'type':'mouthOpening','expectedNotes':len(g['notes']),'referenceAliases':aliases(g['uuid']),'noteIndices':chosen,'left':left,'pixels':pixels}
    if admission:return [row('shared-admission',shared,[touch],True,[-16,-32]),row('origin-admission',origin,[0],True,[-2048,-4096])]
    return [row('shared-left',shared,[touch],True,[-16,-32]),row('shared-right',shared,[touch],False,[16,32]),row('shared-gap',shared,[gap],False,[16,32]),row('shared-left-minimum',shared,[touch],True,[512,1024]),row('shared-right-minimum',shared,[touch],False,[-512,-1024]),row('shared-pair-left',shared,sorted([touch,gap]),True,[-16,-32]),row('shared-pair-right',shared,sorted([touch,gap]),False,[16,32]),row('origin-negative',origin,[0],True,[-2048,-4096])]
