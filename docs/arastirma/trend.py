import numpy as np, evren, datetime as dt, json
G=86400000; g0=lambda s:(dt.date.fromisoformat(s)-dt.date(1970,1,1)).days
NS=(5,10,20,30,60,90,150,250,360)
def model(c,n):
    N=len(c); p=np.zeros(N); acik=False; stop=0.
    if N<n: return p
    W=np.lib.stride_tricks.sliding_window_view(c,n); u=np.full(N,np.inf); d=np.full(N,np.nan); u[n-1:]=W.max(1); d[n-1:]=W.min(1)
    for i in range(n-1,N):
        mid=(u[i]+d[i])/2
        if acik:
            if c[i]<stop: acik=False
            else: stop=max(stop,mid)
        if not acik and c[i]>=u[i]: acik=True; stop=mid
        p[i]=acik
    return p
def hazirla():
    D=evren.yukle(); E20=evren.ilk50(D,20); g=sorted(E20); a0,a1=min(int(a[0,0]//G) for a in D.values()),max(int(a[-1,0]//G) for a in D.values())
    T=a1-a0+1; C=sorted(D); P=np.full((T,len(C)),np.nan); S=np.zeros((T,len(C))); V=np.full((T,len(C)),np.nan); U=np.zeros((T,len(C)),bool)
    for j,k in enumerate(C):
        a=D[k]; ix=(a[:,0]//G).astype(int)-a0; c=a[:,4]; P[ix,j]=c
        # bosluklarda seri bolunmez, model kapanis dizisi uzerinde calisir
        S[ix,j]=sum(model(c,n) for n in NS)/len(NS)
        r=np.r_[0,np.diff(np.log(c))]
        if len(c)>=90: V[ix[89:],j]=np.lib.stride_tricks.sliding_window_view(r,90).std(1)
    for gg,s in E20.items():
        t=gg-1-a0  # gg gunu icin, gg-1 kapanisina kadarki veriyle
        if 0<=t<T: U[t,[C.index(x) for x in s]]=True
    return a0,C,P,S,V,U
def agirlik(ad,C,P,S,V,U):
    W=np.zeros_like(P); b,e=C.index('BTC'),C.index('ETH')
    if ad=='R1': W[:,b]=S[:,b]
    elif ad=='R2': W[:,b]=S[:,b]/2; W[:,e]=S[:,e]/2
    elif ad=='R3':
        iv=np.where(U&np.isfinite(V)&(V>0),1/np.where(V>0,V,1),0); t=iv.sum(1,keepdims=True); W=np.where(t>0,iv/np.where(t>0,t,1),0)*S
    elif ad=='BTC': W[:,b]=1
    elif ad=='ESIT': W=U/np.maximum(U.sum(1,keepdims=True),1)
    return W
def yurut(W,P,i0,i1,m,esik=.2):
    """Agirlik t kapanisinda kurulur, t+1 kapanisina kadar tasinir. Fiyati kesilen coin son fiyattan satilir."""
    R=np.zeros(P.shape); R[1:]=np.nan_to_num(P[1:]/P[:-1]-1); q=np.zeros(P.shape[1]); nakit=1.; out=[]; dev=0.; islem=0
    for t in range(i0,i1):
        if t>i0: q=q*(1+R[t])
        top=nakit+q.sum(); h=W[t]*top; h[np.isnan(P[t])]=0
        d=h-q; yap=(np.abs(d)>esik*np.maximum(h,1e-12))&(np.abs(d)>1e-9) ; d=np.where(yap,d,0)
        al=d[d>0].sum(); mal=np.abs(d).sum()*m
        kul=nakit-d[d<0].sum()
        if al+mal>kul and al>0: d=np.where(d>0,d*max(0,(kul-mal)/al),d); mal=np.abs(d).sum()*m
        q=q+d; nakit-=d.sum()+mal; dev+=np.abs(d).sum()/top; islem+=int(yap.sum()); out.append(nakit+q.sum())
    return np.array(out),dev,islem
def ozet(v):
    r=np.diff(v)/v[:-1]; z=np.maximum.accumulate(v)
    return dict(getiri=v[-1]/v[0]-1,sharpe=r.mean()/r.std()*365**.5 if r.std() else 0,dusus=(v/z-1).min()),r
def alt(r,q,blok=30,n=4000):
    g=np.random.default_rng(1); k=len(r)//blok+1; i=g.integers(0,len(r)-blok,(n,k))[:,:,None]+np.arange(blok); return np.quantile(r[i.reshape(n,-1)[:,:len(r)]].mean(1),q)*365
if __name__=='__main__':
    a0,C,P,S,V,U=hazirla(); print('veri',dt.date(1970,1,1)+dt.timedelta(a0),dt.date(1970,1,1)+dt.timedelta(a0+len(P)-1),len(C))
    np.savez_compressed('trend.npz',a0=a0,C=C,P=P,S=S,V=V,U=U)
    for d,(x,y) in {'2020-2023':('2020-01-01','2024-01-01'),'SINAV 2024-01..2026-11':('2024-01-01','2026-12-01'),'yayin sonrasi 2025-05..':('2025-05-01','2026-12-01'),'2024':('2024-01-01','2025-01-01'),'2025':('2025-01-01','2026-01-01'),'2026':('2026-01-01','2026-12-01')}.items():
        print('==',d)
        for ad in('R1','R2','R3','BTC','ESIT'):
            W=agirlik(ad,C,P,S,V,U); i0,i1=g0(x)-a0,min(g0(y)-a0,len(P)); v,dev,n=yurut(W,P,i0,i1,.0015); o,r=ozet(v); v2,_,_=yurut(W,P,i0,i1,.003); o2,_=ozet(v2)
            print(f"{ad:5} net {o['getiri']:+8.1%} cift maliyet {o2['getiri']:+8.1%} Sharpe {o['sharpe']:+.2f} en buyuk dusus {o['dusus']:.1%} ort. pozisyon {W[i0:i1].sum(1).mean():.0%} islem {n} devir/yil {dev/(i1-i0)*365:.1f}"+(f" yillik ort alt sinir {alt(r,.0167):+.1%}" if 'SINAV' in d or 'yayin' in d else ''))
