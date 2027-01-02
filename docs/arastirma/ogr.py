import numpy as np, evren, datetime as dt, sys, warnings; warnings.filterwarnings('ignore')
from concurrent.futures import ProcessPoolExecutor
G=86400000; g0=lambda s:(dt.date.fromisoformat(s)-dt.date(1970,1,1)).days
sw=np.lib.stride_tricks.sliding_window_view
def kay(x,n,f):
    o=np.full(len(x),np.nan)
    if len(x)>=n: o[n-1:]=f(sw(x,n),1)
    return o
def ema(x,n,k=None):
    k=k or 2/(n+1); o=np.empty(len(x)); s=x[0]
    for i,v in enumerate(x): s+=k*(v-s); o[i]=s
    return o
AD=[]
def oz(a,btc):
    """a: [ts,o,h,l,c,v,q]; btc: ayni tarihlerin BTC log getirisi. Hepsi t kapanisina kadar."""
    o,h,l,c,q=a[:,1],a[:,2],a[:,3],a[:,4],a[:,6]; lc=np.log(c); r=np.diff(lc,prepend=lc[0]); F={}
    for n in(1,3,7,14,30,60,90): F[f'get{n}']=lc-np.r_[np.full(n,np.nan),lc[:-n]] if len(c)>n else np.full(len(c),np.nan)
    for n in(20,55,100): F[f'zirve{n}']=c/kay(h,n,np.max)-1; F[f'dip{n}']=c/kay(l,n,np.min)-1
    for n in(5,10,20,50,100,200): F[f'ort{n}']=c/kay(c,n,np.mean)-1
    f=np.diff(c,prepend=c[0]); u,d=ema(np.maximum(f,0),14,1/14),ema(np.maximum(-f,0),14,1/14); F['rsi14']=u/np.where(u+d>0,u+d,1)
    m=ema(c,12)-ema(c,26); F['macd']=m/c; F['macdh']=(m-ema(m,9))/c
    F['boll']=(c-kay(c,20,np.mean))/kay(c,20,np.std)
    pc=np.r_[c[0],c[:-1]]; F['atr']=ema(np.maximum(h,pc)-np.minimum(l,pc),14,1/14)/c
    for n in(7,30,90): F[f'oyn{n}']=kay(r,n,np.std)
    F['hac5']=kay(q,5,np.mean)/kay(q,20,np.mean); F['hac20']=kay(q,20,np.mean)/kay(q,60,np.mean); F['hacim']=np.log(kay(q,30,np.median)+1); F['hac1']=q/kay(q,20,np.mean)
    F['enb7']=kay(r,7,np.max); F['enk7']=kay(r,7,np.min)
    F['likid']=kay(np.abs(r)/np.maximum(q,1),30,np.mean); hl=np.where(h>l,h-l,1); F['akis']=kay((2*c-h-l)/hl*q,20,np.sum)/np.maximum(kay(q,20,np.sum),1)
    cv=kay(r*btc,60,np.mean)-kay(r,60,np.mean)*kay(btc,60,np.mean); vb=kay(btc,60,np.var); F['beta']=cv/np.where(vb>0,vb,1); F['ozoyn']=np.sqrt(np.maximum(kay(r,60,np.var)-F['beta']**2*vb,0))
    F['yas']=np.log1p(np.arange(len(c)))
    global AD; AD=list(F); return np.column_stack([np.where(np.isfinite(F[k]),F[k],np.nan) for k in F])
def panel():
    z=np.load('trend.npz',allow_pickle=True); a0=int(z['a0']); C=list(z['C']); P=z['P']; S=z['S']; T=len(P)
    D=evren.yukle(); E=evren.ilk50(D,50); ix={c:i for i,c in enumerate(C)}; b=D['BTC']; br=np.zeros(T); bl=np.log(b[:,4]); br[(b[:,0]//G).astype(int)-a0]=np.diff(bl,prepend=bl[0])
    X=None; U=np.zeros((T,len(C)),bool)
    for g,s in E.items():
        if 0<=g-1-a0<T: U[g-1-a0,[ix[x] for x in s]]=True
    for c in C:
        a=D[c]; i=(a[:,0]//G).astype(int)-a0; x=oz(a,br[i])
        if X is None: X=np.full((T,len(C),x.shape[1]),np.nan,np.float32)
        X[i,ix[c]]=x
    U&=~np.isnan(P)
    return a0,C,P,S,U,X
def sira(M,U):
    """evren icinde -0.5..0.5 sira; eksik 0"""
    o=np.zeros_like(M)
    for t in np.flatnonzero(U.any(1)):
        k=np.flatnonzero(U[t]); x=M[t,k]; 
        if x.ndim==1: x=x[:,None]; 
        e=np.isnan(x); n=(~e).sum(0); rk=np.argsort(np.argsort(np.where(e,np.inf,x),0),0); v=np.where(e|(n<5),0,(rk+.5)/np.maximum(n,1)-.5)
        if M.ndim==2: o[t,k]=v[:,0]
        else: o[t,k]=v
    return o
def tahmin(kind,a0,U,XR,YR,Y,bas,bit,H=7):
    """her 3 ayda bir, yalniz gecmisle; egitim hedefi test baslangicindan once tamamlanmis olmali"""
    O=np.full(U.shape,np.nan); t=bas
    while t<bit:
        e=min(t+91,bit); tr=np.zeros_like(U); tr[max(0,g0('2018-06-01')-a0):t-H]=True; tr&=U&np.isfinite(Y); x,y=XR[tr],YR[tr]
        if kind=='ridge':
            A=x.T@x+1000*np.eye(x.shape[1]); w=np.linalg.solve(A,x.T@y); te=U[t:e]; O[t:e][te]=XR[t:e][te]@w
        else:
            import lightgbm as lgb
            m=lgb.train(dict(objective='l2',learning_rate=.03,num_leaves=15,min_data_in_leaf=500,feature_fraction=.5,bagging_fraction=.7,bagging_freq=1,lambda_l2=10,verbose=-1,num_threads=4,seed=1,deterministic=True),lgb.Dataset(x,y),200)
            te=U[t:e]; O[t:e][te]=m.predict(XR[t:e][te])
        t=e
    return O
def portfoy(Q,U,P,maruz,i0,i1,K=5,H=7,m=.0015,dilim=None):
    """H esit dilim, her gun biri yenilenir. Q: puan (T,N). Donus: gunluk net deger, ortalama getiri serisi"""
    N=P.shape[1]; R=np.zeros(P.shape); R[1:]=np.nan_to_num(P[1:]/P[:-1]-1); vs=[]
    for d in (range(H) if dilim is None else [dilim]):
        q=np.zeros(N); nakit=1.; v=[]
        for t in range(i0,i1):
            if t>i0: q=q*(1+R[t])
            ol=~np.isnan(P[t]); kap=q[~ol].sum()
            if kap>0: nakit+=kap*(1-m); q[~ol]=0
            if (t-i0)%H==d or t==i0:
                top=nakit+q.sum(); h=np.zeros(N); k=np.flatnonzero(U[t]&np.isfinite(Q[t]))
                if len(k)>=K: h[k[np.argsort(-Q[t,k],kind='stable')[:K]]]=maruz[t]*top/K
                df=h-q; mal=np.abs(df).sum()*m; top2=nakit-df.sum()-mal
                if top2<0: h*=(nakit+q.sum()-mal)/max(h.sum(),1e-12); df=h-q; mal=np.abs(df).sum()*m
                q=h; nakit-=df.sum()+mal
            v.append(nakit+q.sum())
        vs.append(v)
    return np.array(vs)
def olc(v):
    r=np.diff(v)/v[:-1]; return v[-1]/v[0]-1, r.mean()/r.std()*365**.5 if r.std()>0 else 0, (v/np.maximum.accumulate(v)-1).min()
if __name__=='__main__':
    import time; t0=time.time(); a0,C,P,S,U,X=panel(); H=7; T=len(P)
    Y=np.full(P.shape,np.nan); Y[:-H]=np.log(P[H:]/P[:-H]); XR=sira(X,U).astype(np.float32); YR=sira(np.where(np.isfinite(Y),Y,np.nan),U).astype(np.float32); print('panel',X.shape,round(time.time()-t0),'sn',AD)
    b0=g0('2021-01-01')-a0; bit=T  # sinav tahminleri de uretilir ama BU BETIK ONLARI OLCMEZ
    Q={'A1 ridge':tahmin('ridge',a0,U,XR,YR,Y,b0,bit),'A2 lgbm':tahmin('lgbm',a0,U,XR,YR,Y,b0,bit),'A3 mom30':X[:,:,AD.index('get30')].astype(float)}
    np.savez_compressed('ogr.npz',a0=a0,C=C,P=P,S=S,U=U,Y=Y,**{k.split()[0]:v for k,v in Q.items()}); print('tahmin',round(time.time()-t0),'sn')
    i0,i1=b0,g0('2024-01-01')-a0; bt=S[:,C.index('BTC')]; bir=np.ones(T)
    for k,q in Q.items():
        ic=[np.corrcoef(np.argsort(np.argsort(q[t,z])),np.argsort(np.argsort(Y[t,z])))[0,1] for t in range(i0,i1-H) if (z:=np.flatnonzero(U[t]&np.isfinite(q[t])&np.isfinite(Y[t]))).size>20]
        for s,mz in(('s0',bir),('s1',bt)):
            v=portfoy(q,U,P,mz,i0,i1); g,sh,du=olc(v.mean(0)); print(f"SECIM 2021-2023 {k} {s} net {g:+.0%} Sharpe {sh:.2f} dusus {du:.0%} | IC {np.mean(ic):+.3f}")
    c=P[i0:i1,C.index('BTC')]; print('BTC',olc(c)); print(round(time.time()-t0),'sn')
