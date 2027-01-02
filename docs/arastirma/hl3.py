# sureklilik: gecmis kar gelecek kari soyluyor mu?
import json,glob,bisect,sys,numpy as np,datetime as d
from scipy.stats import spearmanr
GU=86400000
def g0(s): return (d.date.fromisoformat(s)-d.date(1970,1,1)).days
AY=[f'{y}-{m:02d}-01' for y in(2024,2025,2026) for m in range(1,13)]; AY=AY[:AY.index('2026-12-01')+1]
def oku():
    O={}
    for y in glob.glob('hl/p/*.json'):
        r=dict(json.load(open(y))); w=r.get('allTime')
        if not w or len(w['pnlHistory'])<3: continue
        O[y[5:-5]]=([x[0] for x in w['pnlHistory']],[float(x[1]) for x in w['pnlHistory']],[x[0] for x in w['accountValueHistory']],[float(x[1]) for x in w['accountValueHistory']])
    return O
def son_(t,v,z):
    i=bisect.bisect_right(t,z)-1; return v[i] if i>=0 else None
def tablo(O,gun=90,ileri=30):
    "ay -> [(hesap, gecmis kar, deger, sonraki kar)]; yalniz o tarihten onceki noktalarla secim"
    T={}
    for a in AY[:-1]:
        z=g0(a)*GU; s=[]
        for h,(t,p,tv,v) in O.items():
            if t[0]>z-gun*GU or t[-1]<z: continue
            dg=son_(tv,v,z)
            if dg is None or dg<1e4: continue
            p1=son_(t,p,z); s.append((h,p1-son_(t,p,z-gun*GU),dg,son_(t,p,z+ileri*GU)-p1))
        T[a]=s
    return T
if __name__=='__main__':
    O=oku(); print('hesap',len(O),'nokta ortanca',np.median([len(x[0]) for x in O.values()]),'nokta araligi gun',np.median([(x[0][-1]-x[0][0])/GU/len(x[0]) for x in O.values()]))
    for gun in(30,90,180):
        T=tablo(O,gun); rk=[];rr=[];U=[];H=[];Z=[];UR=[];HR=[]
        for a,s in T.items():
            if len(s)<100: continue
            x=np.array([q[1:] for q in s]); rk.append(spearmanr(x[:,0],x[:,2])[0]); roi=x[:,0]/x[:,1]; rs=x[:,2]/x[:,1]; rr.append(spearmanr(roi,rs)[0]); i=np.argsort(-x[:,0]); n=min(50,len(x)//4)
            U.append((rs[i[:n]]>0).mean()); H.append((rs>0).mean()); Z.append((rs[i[-n:]]>0).mean()); UR.append(np.median(rs[i[:n]])); HR.append(np.median(rs))
        print(f'{gun} gun: ay {len(rk)}, ayda hesap {np.mean([len(s) for s in T.values() if len(s)>=100]):.0f} | sira korelasyonu kar {np.mean(rk):+.3f} (arti ay {np.mean(np.array(rk)>0):.0%}) getiri {np.mean(rr):+.3f} | sonraki ay karda: en iyi 50 {np.mean(U):.0%}, herkes {np.mean(H):.0%}, en kotu 50 {np.mean(Z):.0%} | ortanca aylik getiri en iyi {np.mean(UR):+.1%} herkes {np.mean(HR):+.1%}')
    T=tablo(O); print({a[2:7]:len(s) for a,s in T.items()}); print('secilecek farkli hesap',len({q[0] for s in T.values() if len(s)>=100 for q in sorted(s,key=lambda q:-q[1])[:50]}))
