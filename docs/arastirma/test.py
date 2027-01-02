import sys,pickle,random,datetime as dt,numpy as np
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import evren
G=86400000; g0=lambda s:(dt.date.fromisoformat(s)-dt.date(1970,1,1)).days
SEC=(g0('2020-01-01'),g0('2024-01-01')); SIN=(g0('2024-01-01'),g0('2026-12-01'))
def ema(x,n,k=None):
    k=k or 2/(n+1); o=np.empty(len(x)); s=0.
    for i,v in enumerate(x):
        s+=v; o[i]=s/(i+1) if i<n else o[i-1]+k*(v-o[i-1])
    return o
def sma(x,n):
    c=np.cumsum(np.insert(x,0,0.)); o=np.full(len(x),np.nan); o[n-1:]=(c[n:]-c[:-n])/n; return o
def rmax(x,n): # i dahil DEGIL
    o=np.full(len(x),np.nan)
    if len(x)>n: o[n:]=np.lib.stride_tricks.sliding_window_view(x,n).max(1)[:-1]
    return o
def hazir(a):
    t,o,h,l,c,v,q=a.T; pc=np.r_[c[0],c[:-1]]; tr=np.maximum(h,pc)-np.minimum(l,pc)
    f=np.diff(c,prepend=c[0]); u,d=ema(np.maximum(f,0),2,.5),ema(np.maximum(-f,0),2,.5)
    return dict(t=t,o=o,h=h,l=l,c=c,v=v,atr=ema(tr,14,1/14),e20=ema(c,20),e50=ema(c,50),s5=sma(c,5),s100=sma(c,100),vo=np.r_[np.nan,sma(v,20)[:-1]],rsi2=100*u/np.where(u+d>0,u+d,1))
def sinyal(X,k):
    c,h,l,o=X['c'],X['h'],X['l'],X['o']; ad=k['ad']
    if ad in('kirilim','iz'):
        z=rmax(h,k['n']); s=(c>z)&(c>o)&(X['e20']>X['e50'])&(X['v']>=k.get('hv',0)*X['vo'])
        if ad=='kirilim': s&=(np.r_[c[0],c[:-1]]<=z)&(c-X['e20']<=3*X['atr'])
        return s
    if ad=='dip': return (c>X['s100'])&(X['rsi2']<k['r'])
    if ad=='kontrol': r=np.random.default_rng(7); return r.random(len(c))<.05
def yurut(X,gun,s,k,maliyet,ok):
    """[(giris gunu, net R, net %)]"""
    o,h,l,c,atr=X['o'],X['h'],X['l'],X['c'],X['atr']; out=[]; i=100; N=len(c)
    dip10=-rmax(-l,10); idx=np.flatnonzero(s)
    for i0 in idx:
        if i0<i or i0<100 or i0+1>=N or not ok(i0): continue
        a=atr[i0]; alim=o[i0+1]
        if a<=0: continue
        if k['ad']=='kirilim':
            risk=min(max(c[i0]-(min(dip10[i0],l[i0])-.2*a),a),3*a)
            if risk>.15*c[i0]: continue
            stop=c[i0]-risk; hedef=c[i0]+2*risk; azami=48
        else: stop=c[i0]-k['atr']*a; hedef=None; azami=k.get('azami',10**9)
        if not stop<alim or stop<=0 or (hedef and alim>=hedef): continue
        s0,tepe,cik=stop,c[i0],None
        for j in range(i0+1,min(i0+1+azami,N)):
            if l[j]<=stop: cik=min(o[j],stop); break
            if hedef and h[j]>=hedef: cik=hedef; break
            if k['ad'] in('iz','kontrol'): tepe=max(tepe,c[j]); stop=max(stop,tepe-k['atr']*atr[j])
            if k['ad']=='dip' and c[j]>X['s5'][j]: cik=o[j+1] if j+1<N else c[j]; j+=1; break
        cik=cik if cik is not None else c[min(j,N-1)]
        gi=alim*(1+maliyet); out.append((int(gun[i0]),(cik*(1-maliyet)-gi)/(gi-s0*(1-maliyet)),cik*(1-maliyet)/gi-1)); i=j
    return out
KURAL={}
for rej in(0,1):
    for hv in(1.5,): KURAL[f'mevcut kirilim20 2R rejim{rej}']=dict(ad='kirilim',n=20,hv=hv,rej=rej)
    KURAL[f'kirilim55 2R rejim{rej}']=dict(ad='kirilim',n=55,hv=1.5,rej=rej)
    for n in(20,55,100):
        for a in(2.5,3.5,5): KURAL[f'iz n{n} atr{a} rejim{rej}']=dict(ad='iz',n=n,atr=a,rej=rej)
    for r in(5,10,20): KURAL[f'dip rsi{r} rejim{rej}']=dict(ad='dip',r=r,atr=3,azami=10,rej=rej)
    KURAL[f'KONTROL rastgele atr3.5 rejim{rej}']=dict(ad='kontrol',atr=3.5,rej=rej)
def isle(arg):
    c,a,tf,uye,btc,donem,ks,mal=arg
    X=hazir(a); adim=G if tf=='1d' else G//6; gun=((X['t']+adim)//G).astype(int); R={}
    for ad in ks:
        k=KURAL[ad]; s=sinyal(X,k)
        ok=lambda i:donem[0]<=gun[i]<donem[1] and gun[i] in uye and (not k['rej'] or btc.get(gun[i],False))
        R[ad]=yurut(X,gun,s,k,mal,ok)
    return R
def calis(tf,donem,ks,mal=.0015):
    D=evren.yukle(); E=evren.ilk50(D); uye=defaultdict(set)
    for g,s in E.items():
        for c in s: uye[c].add(int(g))
    b=D['BTC']; m=sma(b[:,4],100); btc={int(t//G)+1:bool(x>y) for t,x,y in zip(b[:,0],b[:,4],m)}
    if tf=='4h':
        F={}; [F.update(pickle.load(open(f'dort{p}.pkl','rb'))) for p in range(4)]
        D={c:np.array(sorted({r[0]:r for r in v}.values())) for c,v in F.items()}
    son=donem[1]*G  # donem sonrasi mumlar HIC yuklenmez
    is_=[(c,a[a[:,0]<son],tf,uye[c],btc,donem,ks,mal) for c,a in D.items() if c in uye and (a[:,0]<son).sum()>150]
    T=defaultdict(list)
    with ProcessPoolExecutor(4) as h:
        for r in h.map(isle,is_,chunksize=8):
            for ad,l in r.items(): T[ad]+=l
    return T
def boot(l,q,n=4000):
    ay=defaultdict(list)
    for g,r,_ in l: ay[(dt.date(1970,1,1)+dt.timedelta(g)).strftime('%Y%m')].append(r)
    S=np.array([[sum(v),len(v)] for v in ay.values()]); r=np.random.default_rng(1); i=r.integers(0,len(S),(n,len(S))); x=S[i].sum(1); return np.quantile(x[:,0]/x[:,1],q)
def ozet(l,q=.05):
    r=np.array([x[1] for x in l]); p=np.array([x[2] for x in l])
    return f"{len(r):6d} karli%{(r>0).mean()*100:3.0f} ortR {r.mean():+.3f} medyan {np.median(r):+.2f} alt {boot(l,q):+.3f} ort% {p.mean()*100:+.2f} en iyi %5 haric {np.sort(r)[:-max(1,len(r)//20)].mean():+.3f}"
if __name__=='__main__':
    for tf in('1d','4h'):
        T=calis(tf,SEC,list(KURAL)); print('=== SECIM 2020-2023',tf)
        for ad in KURAL:
            if len(T[ad])>20: print(f'{ad:34s}',ozet(T[ad]))
