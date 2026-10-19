"""Source-defined move boundaries, without editing the integration fixture."""
from extract_note_move_boundaries_ida import ROOT,BATCH,PRIOR
from note_prepare_clear_cases import cases as clear_cases

def cases(fixture,admission=False,first=False):
    old=clear_cases(fixture);zero=old[0];shared=old[4]
    def source(base):return next(x['notes'] for x in fixture['library'] if x['uuid']==base['uuid'])
    z=source(zero);s=source(shared);ref=fixture['tracks'][shared['track']]['groups'][shared['ref']-1]
    def row(label,base,chosen,dt,dp):
        return {**{k:v for k,v in base.items() if k not in ('label','noteIndices','left','pixels','prepareFlag')},'label':label,'noteIndices':chosen,'moveDeltas':dt,'pitchDeltas':dp,'prepareFlag':0}
    unit=z[1]['duration'];pair=[0,1];top=max(z[i]['pitch'] for i in pair);origin=z[0]['onset'];absolute=s[0]['onset']+ref['blickOffset'];low=z[3]['pitch']
    result=[row('right-adjacent',zero,[1],[16,32],[1,2]),row('left-adjacent',zero,[1],[-16,-32],[0,0]),row('left-floor',zero,[1],[-unit+16,-unit+32],[0,0]),row('right-floor',zero,[1],[unit-16,unit-32],[0,0]),row('zero-origin',zero,[0],[-origin-16,-origin-32],[1,2]),row('shared-origin',shared,[0],[-absolute-16,-absolute-32],[1,2]),row('pitch-low',zero,[3],[0,0],[-low,1-low]),row('pitch-high-pair',zero,pair,[-16,-32],[126-top,127-top])]
    if admission:return [result[0],result[5]]
    return result[:1] if first else result
