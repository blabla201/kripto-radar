import numpy as np, pickle, ogr, evren, test as T0, time, sys, warnings; warnings.filterwarnings('ignore')
from ogr import *
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
ADIM=G//6; KR=T0.KURAL['mevcut kirilim20 2R rejim0']
def parca(a): # bosluklarda bol
    k=np.flatnonzero(np.diff(a[:,0])>ADIM)+1; return [x for x in np.split(a,k) if len(x)>=260]
def is1(arg):
    c,a0,uye,bg,bo,son=arg; out=[]
    for a in parca(a0):
        b7=a[:,:7]; X=T0.hazir(b7); gun=((X['t']+ADIM)//G).astype(int); s=T0.sinyal(X,KR); dip=-T0.rmax(-X['l'],10)
        aday=[i for i in np.flatnonzero(s) if i>=200 and gun[i] in uye and i+1<len(a)]
        if not aday: continue
        br=np.array([bg.get(int(t),0.) for t in a[:,0]]); F=oz(b7,br)[:,:-1]; q=a[:,6]; al=a[:,8]; top=lambda n:kay(al,n,np.sum)/np.maximum(kay(q,n,np.sum),1e-9)
        ek=np.column_stack([al/np.maximum(q,1e-9),top(6),top(42),np.log((kay(q,6,np.sum)+1)/(kay(a[:,7],6,np.sum)+1))-np.log((kay(q,120,np.sum)+1)/(kay(a[:,7],120,np.sum)+1))])
        for i in aday:
            t=X['atr'][i]; risk=min(max(X['c'][i]-(min(dip[i],X['l'][i])-.2*t),t),3*t); alim=X['o'][i+1]; stop=X['c'][i]-risk; hed=X['c'][i]+2*risk
            if risk>.15*X['c'][i] or not stop<alim<hed or stop<=0: continue
            cik=None; N=min(i+49,len(a))
            for j in range(i+1,N):
                if X['l'][j]<=stop: cik=min(X['o'][j],stop); break
                if X['h'][j]>=hed: cik=hed; break
            if cik is None:
                if N<i+49 and a[-1,0]>=son: continue  # veri sonu: sonuc belli degil
                cik=X['c'][j]
            out.append((a[i,0]+ADIM,c,alim,stop,hed,cik,a[j,0]+ADIM,tuple(F[i])+bo.get(int(gun[i])-1,(0,0)),tuple(ek[i]),tuple(X['c'][i+1:j+1])))
    return out
def kur():
    z=np.load('ogr.npz',allow_pickle=True); a0=int(z['a0']); C=list(z['C']); S,P,U=z['S'],z['P'],z['U']; jb=C.index('BTC')
    F={}; [F.update(pickle.load(open(f'd4/{p}.pkl','rb'))) for p in range(4)]; D={c:np.array(sorted({r[0]:r for r in v}.values())) for c,v in F.items() if len(v)>260}
    D={c:a[a[:,0]<g0('2026-12-01')*G] for c,a in D.items()}; D={c:a for c,a in D.items() if len(a)>260}
    E=evren.ilk50(evren.yukle()); uye=defaultdict(set); [uye[c].add(int(g)) for g,s in E.items() for c in s]
    b=D['BTC']; bl=np.log(b[:,4]); bg=dict(zip(b[:,0].astype(int),np.diff(bl,prepend=bl[0]))); up=P/np.vstack([np.full((50,P.shape[1]),np.nan),P[:-50]])>1; gen=(up&U).sum(1)/np.maximum(U.sum(1),1); bo={a0+t:(S[t,jb],gen[t]) for t in range(len(P))}
    son=max(a[-1,0] for a in D.values())
    with ProcessPoolExecutor(4) as h: R=[x for l in h.map(is1,[(c,a,uye[c],bg,bo,son) for c,a in D.items() if c in uye],chunksize=4) for x in l]
    R.sort(key=lambda x:(x[0],x[1])); return R,D
def netR(x,m=.0015): return (x[5]*(1-m)-x[2]*(1+m))/(x[2]*(1+m)-x[3]*(1-m))
def ogret(X,y):
    import lightgbm as lgb
    return lgb.train(dict(objective='l2',learning_rate=.02,num_leaves=7,min_data_in_leaf=100,feature_fraction=.5,bagging_fraction=.7,bagging_freq=1,lambda_l2=20,verbose=-1,num_threads=4,seed=1,deterministic=True),lgb.Dataset(X,np.clip(y,-1.2,2)),150)
def ileri(X,y,g,bas='2021-07-01'):
    q=np.full(len(y),np.nan); e50,e75=q.copy(),q.copy(); t=g0(bas)
    while t<=g.max():
        tr=g<t-9; te=(g>=t)&(g<t+91)
        if te.any(): m=ogret(X[tr],y[tr]); p=m.predict(X[tr]); q[te]=m.predict(X[te]); e50[te],e75[te]=np.quantile(p,[.5,.75])
        t+=91
    return q,e50,e75
def portfoy4(R,sec,puan,b0,b1,m=.0015,K=5):
    """4 saatlik adimlarla deger egrisi. sec: kabul edilen kirilimlar."""
    nakit=1000.; acik={}; v=[]; n=0; ix=defaultdict(list)
    for i in np.flatnonzero(sec): ix[int(R[i][0])].append(i)
    son=1000.
    for t in range(int(b0*G),int(b1*G),ADIM):
        for c in [c for c,(i,ad) in acik.items() if R[i][6]<=t]: i,ad=acik.pop(c); nakit+=ad*R[i][5]*(1-m)
        f=lambda i:R[i][9][min(int((t-R[i][0])//ADIM)-1,len(R[i][9])-1)] if t>R[i][0] else R[i][2]
        top=nakit+sum(ad*f(i) for i,ad in acik.values())
        for i in sorted(ix.get(t,()),key=lambda i:-puan[i]):
            tut=min(top/K,nakit)
            if len(acik)>=K or tut<10 or R[i][1] in acik: continue
            acik[R[i][1]]=(i,tut/(R[i][2]*(1+m))); nakit-=tut; n+=1
        v.append(nakit+sum(ad*f(i) for i,ad in acik.values()))
    return np.array(v),n
def olc4(v): w=v[5::6]; return olc(w)
f=lambda x:'net %+.0f%% Sharpe %.2f dusus %.0f%%'%(100*x[0],x[1],100*x[2])
if __name__=='__main__':
    t0=time.time(); R,D=kur(); pickle.dump(R,open('avciR.pkl','wb')); y=np.array([netR(x) for x in R]); g=np.array([int(x[0]//G) for x in R]); X1=np.array([x[7] for x in R],float); X2=np.hstack([X1,np.array([x[8] for x in R],float)]); print('kirilim',len(R),round(time.time()-t0),'sn')
    b0,b1=g0('2021-07-01'),g0('2024-01-01'); s=(g>=b0)&(g<b1); dev=g<b1; print('suzulmemis R %+.3f karli %%%.0f'%(y[s].mean(),100*(y[s]>0).mean()),f(olc4(portfoy4(R,s,np.random.default_rng(0).random(len(R)),b0,b1)[0])))
    Q={}
    for ad,X in(('eski',X1),('F',X2)):
        q,e5,e7=ileri(X,y,g); Q[ad]=(q,e5,e7)
        for ea,e in(('ortanca',e5),('ceyrek',e7)):
            k=s&(q>e); v,n=portfoy4(R,k,q,b0,b1); print(f'SECIM {ad} {ea}: n={k.sum()} ort R {y[k].mean():+.3f} karli %{100*(y[k]>0).mean():.0f} | portfoy {f(olc4(v))} islem {n}')
    np.savez('avciQ.npz',**{f'{a}{i}':x for a,v in Q.items() for i,x in enumerate(v)}); print(round(time.time()-t0),'sn')
