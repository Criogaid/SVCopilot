"""Flag1 starts resize originals at zero duration; undo snapshots remain file values."""
import copy
from note_resize_write_oracle import state as resize

def clear_source(source,chosen):
    result=copy.deepcopy(source)
    for i in chosen:result[i]['duration']=0
    return result

def state(source,chosen,left,pixels,grid,offset=0,adjacent=None,previous=None):
    return resize(clear_source(source,chosen),chosen,left,pixels,grid,offset,adjacent,previous)
