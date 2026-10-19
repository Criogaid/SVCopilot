"""File-only mode1 oracle from build131585 BE5163..BE519F.

The captured pi literal is 3.1415926535, not math.pi. Kernel implementation
is host-specific; final IEEE float32 equality is checked on exercised inputs,
not asserted universally for all platforms or argument magnitudes.
"""
import bisect,math
from automation_interpolation_oracle import evaluate as normal_evaluate,f32

PI=float.fromhex('0x1.921fb54411744p+1')

def evaluate(points,blick,mode='cosine',default=0.0):
    if mode!='cosine':return normal_evaluate(points,blick,mode,default)
    if not points:return f32(default)
    if blick<=points[0][0]:return f32(points[0][1])
    if blick>=points[-1][0]:return f32(points[-1][1])
    right=bisect.bisect_left([p[0] for p in points],blick);xl,yl=points[right-1];xr,yr=points[right]
    t=f32(f32(blick-xl)/f32(xr-xl))
    weight=f32((1.0-math.cos(t*PI))*0.5)
    return f32(f32(f32(1.0-weight)*f32(yl))+f32(weight*f32(yr)))
