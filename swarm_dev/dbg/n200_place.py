"""Where the placement error of men seen from afar comes from: the agent's pose against the true camera, and the
error along and across the line of sight.  python dbg/n200_place.py DIR"""
import json, glob, math, sys
import numpy as np
def iou(a,b):
    w=max(0,min(a[2],b[2])-max(a[0],b[0])); h=max(0,min(a[3],b[3])-max(a[1],b[1])); s=w*h; u=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-s
    return s/u if u>0 else 0
rows=[]
for f in sorted(glob.glob(sys.argv[1]+"/*.json")):
    r=json.load(open(f))
    if "nframes" not in r: continue
    tf={x["fid"]:x for x in r["tframes"]}
    for i,x in enumerate(r["nframes"]):
        t=tf.get(i+1)
        if not t: continue
        fw=t["fwd"]; ttilt=math.degrees(math.asin(fw[2])); thead=math.degrees(math.atan2(fw[0],fw[1]))
        dt=x["tilt"]-ttilt; dh=(x["heading"]-thead+180)%360-180
        de=np.array(x["eye"])-np.array(t["eye"])
        for d in x["dets"]:
            if d[0]!=0 or d[1]<0.6: continue
            m=max(((iou(l[2:6],d[2:6]),l) for l in t["labs"] if l[0]=="thief"),default=(0,None),key=lambda z:z[0])
            if m[0]<0.5: continue
            tx=np.array(m[1][7]); ex=np.array(d[6:8]); eye=np.array(t["eye"][:2])
            los=tx-eye; rng=float(np.hypot(*los)); los/=max(rng,1e-6); perp=np.array([-los[1],los[0]])
            e=ex-tx
            rows.append((rng, float(e@los), float(e@perp), dt, dh, float(np.hypot(*de[:2])), de[2], d[12], x["stage"], d[5]-d[3]))
a=np.array([[v for v in row[:8]]+[row[9]] for row in rows],dtype=float)
print("n",len(a))
for lo,hi in ((0,40),(40,60),(60,70),(70,80),(80,95),(95,200)):
    s=a[(a[:,0]>=lo)&(a[:,0]<hi)]
    if len(s)<20: continue
    q=lambda v,p: float(np.percentile(v,p))
    print(f"range {lo:3d}-{hi:3d} n {len(s):5d} | along med {np.median(s[:,1]):+.2f} p10 {q(s[:,1],10):+.2f} p90 {q(s[:,1],90):+.2f} |abs| p90 {q(abs(s[:,1]),90):.2f} p99 {q(abs(s[:,1]),99):.2f}"
          f" | across |abs| p50 {q(abs(s[:,2]),50):.2f} p90 {q(abs(s[:,2]),90):.2f} p99 {q(abs(s[:,2]),99):.2f}"
          f" | tilt err med {np.median(s[:,3]):+.2f} sd {s[:,3].std():.2f} | head err sd {s[:,4].std():.2f} | eye xy p90 {q(s[:,5],90):.2f} z sd {s[:,6].std():.2f}"
          f" | corr(along,tilt) {np.corrcoef(s[:,1],s[:,3])[0,1]:+.2f} corr(along,dz) {np.corrcoef(s[:,1],s[:,6])[0,1]:+.2f}")
# what the along error would be with the true tilt: remove the linear part
s=a[(a[:,0]>=60)&(a[:,0]<95)]
A=np.c_[s[:,3],s[:,6],np.ones(len(s))]; co=np.linalg.lstsq(A,s[:,1],rcond=None)[0]; res=s[:,1]-A@co
print("60-95 m: along = %.2f*tilt_err + %.2f*dz + %.2f ; residual sd %.2f (raw sd %.2f) p90 |res| %.2f"%(co[0],co[1],co[2],res.std(),s[:,1].std(),np.percentile(abs(res),90)))
