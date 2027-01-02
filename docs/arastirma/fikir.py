import numpy as np, pickle, evren, sys, warnings; warnings.filterwarnings('ignore')
from ogr import *
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
MAL=.0015; i21,i24,i27=g0('2021-01-01'),g0('2024-01-01'),g0('2026-12-01')
def sma(x,n): return kay(x,n,np.mean)
def gost(a,z=1.0):
    "z: komsu ayar carpani"
    n=lambda k:max(2,int(round(k*z))); o,h,l,c,q=a[:,1],a[:,2],a[:,3],a[:,4],a[:,6]; pc=np.r_[c[0],c[:-1]]; tr=np.maximum(h,pc)-np.minimum(l,pc); X=dict(g=(a[:,0]//G).astype(int),o=o,h=h,l=l,c=c,q=q); X['atr']=ema(tr,0,1/14)
    f=np.diff(c,prepend=c[0]); u,d=ema(np.maximum(f,0),0,1/14),ema(np.maximum(-f,0),0,1/14); X['rsi']=100*u/np.where(u+d>0,u+d,1)
    m=ema(c,12)-ema(c,26); X['md']=m-ema(m,9); uh,dl=np.diff(h,prepend=h[0]),-np.diff(l,prepend=l[0]); p=ema(np.where((uh>dl)&(uh>0),uh,0),0,1/14)/X['atr']; e=ema(np.where((dl>uh)&(dl>0),dl,0),0,1/14)/X['atr']; X['adx']=ema(100*np.abs(p-e)/np.where(p+e>0,p+e,1),0,1/14)
    X['e20'],X['e50'],X['e200']=ema(c,n(20)),ema(c,n(50)),ema(c,n(200)); X['s20'],X['s200']=sma(c,n(20)),sma(c,n(200)); X['dip10']=kay(l,10,np.min); X['z55']=np.r_[np.nan,kay(h,n(55),np.max)[:-1]]
    sd=kay(c,20,np.std); X['bu']=sma(c,20)+2*sd; w=4*sd/sma(c,20); N=n(120); X['dar']=w<=kay(np.nan_to_num(w,nan=9),N,lambda s,ax:np.quantile(s,.1,axis=ax)); X['hk']=q>1.5*sma(q,20); return X
def son(b,k): return kay(b.astype(float),k,np.max)>0
def sinyal(X,ad):
    n=len(X['c']); ok=np.arange(n)>=200; c=X['c']
    if ad=='V':
        kes=lambda x,s:(x>s)&(np.r_[np.nan,x[:-1]]<=s); t=(X['adx']>25)&(X['e50']>X['e200'])&son(X['l']<=X['e50']*1.02,10)&son(kes(X['rsi'],30),10)&son(kes(X['md'],0),10); y=(X['adx']<20)&(X['rsi']<30); t&=~np.r_[False,t[:-1]]; return ok&(t|y),y
    if ad=='S': return ok&(c>X['s200'])&(c>X['s20'])&(X['rsi']<70),None
    if ad=='K': return ok&(c>X['z55']),None
    if ad=='B': return ok&son(X['dar'],5)&(c>X['bu'])&X['hk'],None
def cikis(X,i,ad,aralik):
    "giris i+1 acilisi. Donus: (giris, stop, [(gun indeksi, oran, fiyat)])"
    o,h,l,c,atr=X['o'],X['h'],X['l'],X['c'],X['atr']; n=len(c); g=o[i+1]; A=atr[i]; st=min(X['dip10'][i],g-2.5*A) if ad=='V' else g-(2.5 if ad=='S' else 3)*A
    if not 0<st<g: return None
    R=g-st; E=[]; kal=1.; s=st; zir=g
    for j in range(i+1,n):
        if l[j]<=s: E.append((j,kal,min(o[j],s) if j>i+1 else s)); return g,st,E
        if ad=='V' and not aralik and kal==1. and h[j]>=g+1.5*R: E.append((j,.5,g+1.5*R)); kal=.5
        zir=max(zir,c[j])
        if ad=='V': bit=X['rsi'][j]>70 if aralik else c[j]<X['e20'][j]
        elif ad=='S': bit=c[j]<X['s20'][j]
        else: bit=False
        if ad in'KB' or(ad=='V' and not aralik): s=max(s,zir-3*atr[j])
        if bit and j+1<n: E.append((j+1,kal,o[j+1])); return g,st,E
    E.append((n-1,kal,c[-1])); return g,st,E
def is_(arg):
    c,a,uye,ad,z=arg; X=gost(a,z); s,y=sinyal(X,ad); out=[]; hep=[]; g=X['g']; bos=-1
    for i in range(200,len(a)-1):
        if g[i+1]-g[i]!=1 or g[i]+1 not in uye or g[i]+1<i21: continue
        if not s[i] and (i*7+len(c))%5: continue       # rastgele giris havuzu: gunlerin beste biri
        r=cikis(X,i,ad,bool(y[i]) if y is not None and s[i] else False)
        if r is None: continue
        gi,st,E=r; net=sum(f*p for _,f,p in E); R=(net*(1-MAL)-gi*(1+MAL))/(gi-st); t=(int(g[i+1]),c,gi,st,[(int(g[j]),f,p) for j,f,p in E],R)
        hep.append((t[0],R))
        if s[i] and i+1>bos: out.append(t); bos=E[-1][0]
    return out,hep
def portfoy(T,P,C,a0,b0,b1,risk=.01,enk=.2,m=MAL):
    ix={c:j for j,c in enumerate(C)}; gir=defaultdict(list); [gir[t[0]].append(t) for t in T if b0<=t[0]<b1]; nakit=1.; ac=[]; v=[]; n=0; top=1.
    for d in range(b0,b1):
        for t in sorted(gir.get(d,()),key=lambda t:t[1]):
            bu=min(risk*top/(t[2]-t[3]),enk*top/t[2],nakit/(t[2]*(1+m)))
            if bu*t[2]<.01*top: continue
            nakit-=bu*t[2]*(1+m); ac.append([t,bu,bu]); n+=1
        for x in ac:
            for j,f,p in x[0][4]:
                if j==d: nakit+=x[2]*f*p*(1-m); x[1]-=x[2]*f
        ac=[x for x in ac if x[1]>1e-9*x[2]]; top=nakit
        for x in ac: p=P[d-a0,ix[x[0][1]]]; top+=x[1]*(p if np.isfinite(p) else x[0][2])
        v.append(top)
    return np.array(v),n
f=lambda x:'net %+.0f%% Sharpe %.2f dusus %.0f%%'%(100*x[0],x[1],100*x[2])
def kos(ad,z,h,D,U,tek=None):
    L=[(c,a,set(range(i21,i27+1)) if tek else U[c],ad,z) for c,a in D.items() if (c==tek if tek else c in U) and len(a)>260]
    o=[x for l in [h.map(is_,L,chunksize=8)] for x in l]; return sorted((t for a,_ in o for t in a),key=lambda t:(t[0],t[1])),[t for _,b in o for t in b]
if __name__=='__main__':
    z=np.load('ogr.npz',allow_pickle=True); a0=int(z['a0']); C=list(z['C']); P=z['P']; D=evren.yukle(); D={c:a[a[:,0]<i27*G] for c,a in D.items()}; E=evren.ilk50(D); uye=defaultdict(set); [uye[c].add(int(g)) for g,s in E.items() for c in s]
    B=P[:,C.index('BTC')]; b1,b2=olc(B[i21-a0:i24-a0]),olc(B[i24-a0:i27-a0]); print('BTC 21-23',f(b1),'| 24-26',f(b2)); rg=np.random.default_rng(0)
    with ProcessPoolExecutor(4) as h:
        for ad,kod,tek,enk in(('V1','V','BTC',.3),('V50','V',None,.3),('S1','S','BTC',1.),('S50','S',None,.05),('K','K',None,.2),('B','B',None,.2)):
            T,H=kos(kod,1.,h,D,uye,tek); k=[t for t in T if t[0]>=i24]; R=np.array([t[5] for t in k]); v1,n1=portfoy(T,P,C,a0,i21,i24,enk=enk); v2,n2=portfoy(T,P,C,a0,i24,i27,enk=enk); vc=portfoy(T,P,C,a0,i24,i27,enk=enk,m=.003)[0]
            ko=[olc(portfoy(kos(kod,x,h,D,uye,tek)[0],P,C,a0,i24,i27,enk=enk)[0])[0] for x in(.75,1.25)]; hr=np.array([r for g,r in H if g>=i24]); q=(rg.choice(hr,(4000,max(1,len(R)))).mean(1)<R.mean()).mean() if len(R) else 0
            a,o,c=olc(v1),olc(v2),olc(vc); sr=np.clip(R*.01,-.05,None); dd=np.quantile([(e/np.maximum.accumulate(e)-1).min() for e in (np.cumprod(1+rg.permutation(sr)) for _ in range(1000))],.05) if len(R) else 0
            sart=dict(e2=c[0]>0,e3=a[0]>0 and o[0]>0,e4=min(ko)>0,e5=dd>-.35,e6=o[0]>b2[0] and q>=.95,e7=n2>=(50 if tek else 100))
            print(ad,'| 21-23',f(a),n1,'| 24-26',f(o),'islem',n2,'karli %%%.0f ort R %+.3f'%(100*(R>0).mean() if len(R) else 0,R.mean() if len(R) else 0),'| 2x',f'{100*c[0]:+.0f}%','komsu',[f'{100*x:+.0f}%' for x in ko],'rastgeleden iyi %%%.0f'%(100*q),'| gecen',sum(map(bool,sart.values()))+1,'/7 kalan',[x for x,y in sart.items() if not y],flush=True)
