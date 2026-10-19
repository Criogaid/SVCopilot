"""Source-defined flag1 core cases; the UI caller itself is not invoked."""
from extract_note_prepare_clear_ida import ROOT,BATCH,ZERO,REF
from note_resize_reference_cases import cases as reference_cases
PRIOR=ZERO

def cases(fixture,admission=False,first=False):
    g=next(g for g in fixture['library'] if len(g['notes'])==12 and any(len(c['points'])==8 for c in g['parameters'].values()));ti,ri=next((ti,ri) for ti,t in enumerate(fixture['tracks']) for ri,r in enumerate(t['groups'],1) if r['groupID']==g['uuid']);n=g['notes'];gaps=[i for i,x in enumerate(n) if i+1==len(n) or x['onset']+x['duration']+64<n[i+1]['onset']];touch=next(i for i in range(1,len(n)-1) if n[i-1]['onset']+n[i-1]['duration']==n[i]['onset'] and n[i]['onset']+n[i]['duration']==n[i+1]['onset'])
    aliases=[{'track':t,'ref':r} for t,tr in enumerate(fixture['tracks']) for r,ref in enumerate(tr['groups'],1) if ref['groupID']==g['uuid']];zero={'track':ti,'ref':ri,'uuid':g['uuid'],'type':'mouthOpening','expectedNotes':len(n),'referenceAliases':aliases};shared=next(x for x in reference_cases(fixture) if x['label']=='shared-left');pair=next(x for x in reference_cases(fixture) if x['label']=='shared-pair-right')['noteIndices']
    def row(label,base,indices,left,pixels):return {**{k:v for k,v in base.items() if k not in ('label','noteIndices','left','pixels')},'label':label,'noteIndices':indices,'left':left,'pixels':pixels,'prepareFlag':1}
    result=[row('zero-single-right',zero,gaps[:1],False,[16,32]),row('zero-pair-right',zero,gaps[:2],False,[16,32]),row('zero-adjacent-right',zero,[touch],False,[128,256]),row('zero-core-left',zero,gaps[:1],True,[16,32]),row('shared-single-right',shared,shared['noteIndices'],False,[16,32]),row('shared-pair-right',shared,pair,False,[16,32]),row('shared-adjacent-right',shared,shared['noteIndices'],False,[128,256]),row('shared-core-left',shared,shared['noteIndices'],True,[16,32])]
    if admission:return [result[0],result[4]]
    return result[:1] if first else result
