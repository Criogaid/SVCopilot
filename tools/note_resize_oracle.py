"""File/time-grid oracle; no native code, project edits or host access."""
QUARTER=705600000

def trunc_div(a,b):
    assert b>0
    return a//b if a>=0 else -((-a)//b)

def automatic_division(raw,scale):
    denominator=256 if raw==0xFF01 else raw or 1
    step=QUARTER//denominator;threshold=10 if raw==0xFF01 else 5
    assert step>0 and scale>0
    for _ in range(64):
        if threshold<=float(step)*scale:return QUARTER//step
        step*=2
    raise ValueError('outside bounded native time-grid domain')

def minimum(raw,automatic):return QUARTER//(automatic if raw==0xFF01 else raw or 32)//2

def snap(grid,value,min_value,base,left):
    raw=grid['rawDivision']
    if not raw or not grid['snapEnabled']:return value
    unit=QUARTER//(grid['automaticDivision'] if raw==0xFF01 else raw) if raw<=0xFF01 else QUARTER
    def nearest(v):return unit*trunc_div(v+unit//2 if v>0 else v-unit//2+1 if v<0 else 0,unit)
    result=nearest(value)
    if left and base-result<min_value:return nearest(value-min_value)
    if not left and result-base<min_value:return nearest(value+min_value-1)
    return result

def queries(group,grid):
    raw=grid['rawDivision'];denominator=grid['automaticDivision'] if raw==0xFF01 else raw or 32;unit=QUARTER//denominator
    note=group['notes'][3];result=[]
    for base in (0,note['onset'],note['onset']+note['duration']):
        for left in (False,True):
            for delta in (-unit,-unit//2,-1,0,1,unit//2,unit):result.append({'value':base+delta,'minimum':grid['minimum'],'base':base,'left':left})
    return result
