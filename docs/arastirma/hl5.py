import json,os,bisect,sys,pickle,random,numpy as np,evren,hl3,hl4
from hl3 import GU,g0,AY
from concurrent.futures import ProcessPoolExecutor
MAL=.0015; B,S=g0('2025-01-01'),g0('2026-11-30')
def ad(c): return c[1:] if c[0]=='k' and c[1:].isupper() else c
def poz(a):
    "(kapsam baslangici, {coin: [(t, sonra, once, fiyat)]}) ya da None"
    y=f'hl/f/{a}.json'
    if not os.path.exists(y): return None
    j=json.load(open(y))
    if j['hizli']: return None
    D={}
    for t,c,yon,px,sz,o in j['f']: D.setdefault(ad(c),[]).append((t,o+(sz if yon=='B' else -sz),o,px))
    for v in D.values(): v.sort(key=lambda x:x[0])
    return (min((v[0][0] for v in D.values()),default=0) if j['n']>=9000 else 0),D
def gunluk(a):
    "hesap -> (kapsam, {gun: {coin: net USD}}, [(gun, coin) sifirdan long acis])"
    p=poz(a)
    if p is None: return a,None
    k,D=p; G={}; O=[]
    for c,v in D.items():
        T=[x[0] for x in v]
        for g in range(max(B,-(-k//GU)),S+1):
            i=bisect.bisect_left(T,g*GU)-1; q,px=(v[i][1],v[i][3]) if i>=0 else (v[0][2],v[0][3])
            if abs(q*px)>=1000: G.setdefault(g,{})[c]=q*px
        for (t,s,o,px) in v:
            if o<=1e-9 and s*px>=1000: O.append((int(t//GU)+1,c))
    return a,(k,G,sorted(set(O)))
def fiyat():
    D=evren.yukle(); U=evren.ilk50(D); C=sorted({c for g in range(B,S+2) for c in U.get(g,())}-{'BTC','ETH'})+['BTC']; A=np.full((S+15-B,len(C)),np.nan)
    for j,c in enumerate(C):
        for x in D[c]:
            g=int(x[0]//GU)-B
            if 0<=g<len(A): A[g,j]=x[1]
    return C,A,{g:U.get(g,set())-{'BTC','ETH'} for g in range(B,S+1)}
def kos(sec,G,C,A,U,tut=5,enaz=3,m=MAL,ayrinti=False):
    "sec: gun -> hesap listesi. Slotlu: cikan satilir, giren %100/tut ile alinir."
    ix={c:j for j,c in enumerate(C)}; nak=1.; el={}; V=[]; n=0; son={}; dolu=0
    for g in range(B,S+1):
        say={}
        for h in sec[g]:
            for c,u in G[h][1].get(g,{}).items():
                if u>0 and c in U[g]: say[c]=say.get(c,0)+1
        hed=[c for c,k in sorted(say.items(),key=lambda x:(-x[1],x[0])) if k>=enaz and A[g-B,ix[c]]==A[g-B,ix[c]]][:tut]
        for c in list(el):
            p=A[g-B,ix[c]]; son[c]=p if p==p else son[c]
            if c not in hed: nak+=el.pop(c)*son[c]*(1-m); n+=1
        top=nak+sum(q*son[c] for c,q in el.items())
        for c in hed:
            if c not in el:
                t=min(top/tut,nak)
                if t>.01*top: son[c]=A[g-B,ix[c]]; el[c]=t/(1+m)/son[c]; nak-=t; n+=1
        V.append(nak+sum(q*son[c] for c,q in el.items())); dolu+=len(el)
    return np.array(V),n,dolu/len(V)/tut
def olc(V): V=np.r_[1,V]; r=np.diff(np.log(V)); return V[-1]-1,r.mean()/r.std()*365**.5,(V/np.maximum.accumulate(V)-1).min()
