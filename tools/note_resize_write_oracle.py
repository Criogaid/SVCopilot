"""Predict fixed8/snap1 resize from file Notes and original native instructions.

No host access. Adjacent virtual end uses original saved times after snapshot;
selected delta always references the prepared originals, never previous resize.
"""
import copy,math
QUARTER=705600000

def state(source,chosen,left,pixels,grid,offset=0,adjacent=None,previous=None):
    assert grid['rawDivision']==8 and grid['snapEnabled']==1 and grid['overlaplessResizing']==1
    notes=copy.deepcopy(previous if previous is not None else source);unit=QUARTER//8;minimum=unit//2;floor=QUARTER//16
    delta=math.trunc(float(pixels)/grid['scale'])
    def snap(value,base):
        def nearest(v):q,r=divmod(v,unit);return (q+(2*r>=unit))*unit
        result=nearest(value)
        if left and base-result<minimum:result=nearest(value-minimum)
        elif not left and result-base<minimum:result=nearest(value+minimum-1)
        return result
    candidate=(chosen[0]-1 if left else chosen[0]+1) if len(chosen)==1 else None
    if candidate is not None and not 0<=candidate<len(source):candidate=None
    for i in chosen:
        original=source[i];end=original['onset']+original['duration']
        if left:
            onset=original['onset']+min(delta,original['duration']-minimum)
            if candidate is not None:
                prev=source[candidate];onset=max(onset,min(prev['onset']+minimum,prev['onset']+prev['duration']))
            onset=max(0,snap(onset+offset,end+offset))-offset;notes[i]['onset']=onset;notes[i]['duration']=end-onset
        else:
            onset=notes[i]['onset'];end=onset+original['duration']+max(delta,minimum-original['duration'])
            if candidate is not None:
                following=source[candidate];end=min(end,max(following['onset'],following['onset']+following['duration']-minimum-1))
            end=snap(end+offset,onset+offset)-offset;notes[i]['duration']=end-onset
    if candidate is not None:
        old=source[candidate];selected=notes[chosen[0]];end=old['onset']+old['duration']
        overlaps=end>selected['onset'] if left else old['onset']<selected['onset']+selected['duration']
        equals=end==selected['onset'] if left else old['onset']==selected['onset']+selected['duration']
        if overlaps or (adjacent is not None and equals):
            adjacent=candidate
            if left:notes[candidate]['duration']=max(floor,selected['onset']-notes[candidate]['onset'])
            else:notes[candidate]['onset']=min(end-floor,selected['onset']+selected['duration']);notes[candidate]['duration']=end-notes[candidate]['onset']
    return notes,adjacent,delta
