import math, random, json
from lineart import MOTIFS, expand, catmull
def f(v): return ("%.1f" % v).rstrip("0").rstrip(".")
def motif_paths(name):
    out=[]
    for st in MOTIFS[name]():
        st=expand(st)
        if len(st)<2: continue
        d="M%s %s"%(f(st[0][0]),f(100-st[0][1]))
        for (p0,c1,c2,p1) in catmull(st):
            d+="C%s %s %s %s %s %s"%(f(c1[0]),f(100-c1[1]),f(c2[0]),f(100-c2[1]),f(p1[0]),f(100-p1[1]))
        out.append(d)
    return out
def blob_layers(seed, layers=4, r=50, squash=1.0):
    rnd=random.Random(seed); out=[]
    for L in range(layers):
        n=28; ph=[rnd.uniform(0,6.28) for _ in range(4)]; amp=[rnd.uniform(0.05,0.14) for _ in range(4)]
        rr=r*(1-0.12*L); ox=rnd.uniform(-0.12,0.12)*r; oy=rnd.uniform(-0.12,0.12)*r; pts=[]
        for i in range(n):
            a=2*math.pi*i/n; k=1+sum(amp[j]*math.sin((j+2)*a+ph[j]) for j in range(4))+rnd.uniform(-0.03,0.03)
            pts.append((50+ox+rr*k*math.cos(a),50+oy+rr*k*squash*math.sin(a)))
        segs=catmull(pts+pts[:3])[1:n+1]
        d="M%s %s"%(f(segs[0][0][0]),f(segs[0][0][1]))
        for (p0,c1,c2,p1) in segs: d+="C%s %s %s %s %s %s"%(f(c1[0]),f(c1[1]),f(c2[0]),f(c2[1]),f(p1[0]),f(p1[1]))
        out.append(d+"Z")
    return out
ORDER=["violin","piano","composer","harp","opera","diva","clef","horn","cello"]
def data():
    return json.dumps({k:motif_paths(k) for k in ORDER+["notes"]},separators=(",",":")), json.dumps([blob_layers(s) for s in (3,11,27,42,58,77)],separators=(",",":"))
