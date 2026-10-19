"""Original-relative move and snapshot-aware neighbour trim, no host access."""
import copy
FLOOR=44100000

def state(source,chosen,requested,pitch_delta,offset=0,adjacent=None,previous=None):
    notes=copy.deepcopy(previous if previous is not None else source)
    delta=max(requested,-(min(source[i]['onset'] for i in chosen)+offset))
    for i in chosen:
        assert 0<=source[i]['pitch']+pitch_delta<=127
        notes[i]['onset']=source[i]['onset']+delta;notes[i]['pitch']=source[i]['pitch']+pitch_delta
    leading=max(chosen,key=lambda i:source[i]['onset']+source[i]['duration']) if delta>0 else min(chosen,key=lambda i:source[i]['onset'])
    candidate=leading+(1 if delta>0 else -1)
    if 0<=candidate<len(source):
        assert candidate not in chosen
        old=source[candidate];selected=notes[leading];end=old['onset']+old['duration'];selected_end=selected['onset']+selected['duration']
        boundary=selected_end-old['onset'] if delta>0 else end-selected['onset']
        if boundary>0 or (adjacent is not None and boundary==0):
            adjacent=candidate;overlap=selected['onset']<end and old['onset']<selected_end
            if delta>0:
                notes[candidate]['onset']=min(end-FLOOR,selected_end) if overlap else old['onset'];notes[candidate]['duration']=end-notes[candidate]['onset']
            else:notes[candidate]['duration']=max(FLOOR,selected['onset']-notes[candidate]['onset']) if overlap else old['duration']
    return notes,adjacent,delta
