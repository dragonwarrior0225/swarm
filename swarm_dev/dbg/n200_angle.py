"""How the view direction at the hole changes what is seen: by the angle between the line of sight and the way in
(inward normal), the recall of men outside at the fence, the error of the inside test near the hole, merged boxes.
python dbg/n200_angle.py DIR [DIR...]"""
import json, glob, math, sys
import numpy as np
def iou(a,b):
    w=max(0,min(a[2],b[2])-max(a[0],b[0])); h=max(0,min(a[3],b[3])-max(a[1],b[1])); s=w*h; u=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-s
    return s/u if u>0 else 0
R=[]   # per (frame, truth man near the hole): ang, range, stage-inside flag, true in_by, detected, est in_by error, score
for D in sys.argv[1:]:
  for f in sorted(glob.glob(D+"/*.json")):
    r=json.load(open(f))
    if "nframes" not in r or not r.get("timeline"): continue
    tl=r["timeline"]; nmen=len(tl[0])-2
    # the hole and the way in: the first man's place at his first inside second and his step over it
    hole=inward=None
    for n in range(nmen):
        prev=None
        for row in tl:
            m=row[2+n]
            if m is None: prev=None; continue
            if prev is not None and prev[3]==0 and m[3]==1:
                a=np.array(prev[:2],float); b=np.array(m[:2],float)
                if np.hypot(*(b-a))>0.5:
                    hole=(a+b)/2; inward=(b-a)/np.hypot(*(b-a))
                break
            prev=m
        if hole is not None: break
    if hole is None: continue
    tf={x["fid"]:x for x in r["tframes"]}
    for i,x in enumerate(r["nframes"]):
        t=tf.get(i+1)
        if not t: continue
        eye=np.array(t["eye"][:2]); los=hole-eye; rng=float(np.hypot(*los))
        if not 40<=rng<=100: continue
        los/=rng; c=abs(float(los@inward)); ang=math.degrees(math.acos(min(1,c)))   # 0 = looking across the fence, 90 = along it
        men=[l for l in t["labs"] if l[0]=="thief" and l[7] is not None and np.hypot(*(np.array(l[7])-hole))<8 and l[5]-l[3]>=14]
        for l in men:
            tin=float((np.array(l[7])-hole)@inward)
            best=max(((iou(l[2:6],d[2:6]),d) for d in x["dets"] if d[0]==0),default=(0,None),key=lambda z:z[0])
            other=max((iou(l[2:6],q[2:6]) for q in t["labs"] if q is not l and q[0]=="thief"),default=0)
            det=best[0]>=0.5
            ein=None
            if det:
                ein=float((np.array(best[1][6:8])-hole)@inward)-tin
            R.append((ang,rng,l[6],tin,det,ein if ein is not None else np.nan,best[1][1] if det else 0,other,l[5]-l[3], best[0]))
a=np.array(R,float); print("n",len(a))
for lo,hi in ((0,20),(20,40),(40,60),(60,75),(75,90)):
    s=a[(a[:,0]>=lo)&(a[:,0]<hi)]
    if len(s)<30: print(lo,hi,"n",len(s)); continue
    out=s[s[:,3]<-0.5]; ins=s[s[:,3]>0.5]
    d=s[s[:,4]==1]; e=d[:,5]
    q=lambda v,p: float(np.percentile(v,p)) if len(v) else float('nan')
    alone=s[s[:,7]<0.05]; crowd=s[s[:,7]>=0.05]
    print(f"angle {lo:2d}-{hi:2d} n {len(s):5d} | found: outside {out[:,4].mean() if len(out) else float('nan'):.2f} (n {len(out)}) inside {ins[:,4].mean() if len(ins) else float('nan'):.2f} (n {len(ins)})"
          f" | inside-test error med {np.median(e):+.2f} |abs| p50 {q(abs(e),50):.2f} p90 {q(abs(e),90):.2f} p99 {q(abs(e),99):.2f}"
          f" | overlapped by a mate {len(crowd)/len(s):.2f}, found then {crowd[:,4].mean() if len(crowd) else float('nan'):.2f} / alone {alone[:,4].mean():.2f}"
          f" | score>=0.8 when found {np.mean(d[:,6]>=0.8):.2f}")
