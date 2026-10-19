"""File-only normal curve oracle, build131585 captured SSE arithmetic.

No host I/O. f32 rounds at captured SS/cvtpd2ps boundaries. Cubic uses the
host's specific tangent blend (including its unscaled linear-slope term), not
a generic spline package. Cosine/selected overlay are intentionally unproved.
"""
import bisect,struct
def f32(v):return struct.unpack('<f',struct.pack('<f',v))[0]

def evaluate(points,blick,mode='cubic',default=0.0):
    if not points:return f32(default)
    keys=[p[0] for p in points]
    if blick<=keys[0]:return f32(points[0][1])
    if blick>=keys[-1]:return f32(points[-1][1])
    right=bisect.bisect_left(keys,blick);left=right-1
    xl,yl=points[left];xr,yr=points[right];yl,yr=f32(yl),f32(yr)
    dx=f32(xr-xl);t=f32(f32(blick-xl)/dx)
    if mode=='linear' or(mode=='cubic' and len(points)<=2):return f32(f32(f32(1.0-t)*yl)+f32(t*yr))
    if mode!='cubic':raise ValueError('Only independently reconstructed linear/cubic oracle is admitted')
    xp,yp=points[left-1] if left>0 else (xl-1,yl)
    xn,yn=points[right+1] if right+1<len(points) else (xr+1,yr)
    slope=f32(f32(yr-yl)/dx)
    ml=f32(f32(f32(yr-f32(yp))/f32(xr-xp))*dx)
    mr=f32(f32(f32(f32(yn)-yl)/f32(xn-xl))*dx)
    weight=max(f32(f32(dx/705600000.0)-0.25),0.0)
    alpha=f32(1.0/(f32(weight*10.0)+1.0)) if weight<=4.0 else 0.0
    mixed=(1.0-alpha)*slope
    ml=f32(f32(alpha*ml)+mixed);mr=f32(f32(alpha*mr)+mixed)
    t2=f32(t*t);t3=f32(t2*t)
    h10=(t3-(t2+t2))+t;h00=((t3+t3)-t2*3.0)+1.0;h01=t2*3.0-(t3+t3);h11=t3-t2
    return f32(((h10*ml+h00*yl)+h01*yr)+mr*h11)
