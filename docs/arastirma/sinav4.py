import numpy as np
from sec4 import *
from trend import agirlik, yurut
from concurrent.futures import ProcessPoolExecutor
from collections import Counter
i0,i1=g0('2024-01-01')-a0,g0('2026-12-01')-a0; W=pay('b')
def rast(s):
    r=np.random.default_rng(s); q=np.cumsum(r.normal(size=P.shape)*.25,0)+r.normal(size=P.shape[1])*3  # yavas degisen rastgele puan: devir modele yakin
    v,n,_=sim(q,'T',W,i0,i1); return olc(v[0])[0],n
def gor(Q,i0,i1,K=5,TUT=15):
    s=Counter(); sec=[]; 
    for t in range(i0,i1):
        k=np.flatnonzero(U[t]&np.isfinite(Q[t])); o=k[np.argsort(-Q[t,k],kind='stable')]; kal=[j for j in o[:TUT] if j in sec][:K]; sec=kal+[j for j in o if j not in kal][:K-len(kal)]; s.update(str(C[j]) for j in sec)
    return s
if __name__=='__main__':
    V,n,y=sim(Q,'T',W,i0,i1); v=V[0]; g=olc(v); g2=olc(sim(Q,'T',W,i0,i1,m=.003)[0][0]); btc=olc(P[i0:i1,jb]); t2=yurut(agirlik('R2',C,P,S,z['U'],z['U']),P,i0,i1,.0015)[0]; tr=olc(t2)
    print('secici',f(g),'| cift maliyet',f(g2),'islem',n,'yatirim %.0f%%'%(100*y)); print('BTC',f(btc),'| trend',f(tr))
    with ProcessPoolExecutor(4) as h: R=np.array(list(h.map(rast,range(300),chunksize=5)))
    o=(R[:,0]<g[0]).mean(); print('rastgele ortanca %.0f%% %%95 %.0f%% islem %.0f, model yuzdelik %.1f'%(100*np.median(R[:,0]),100*np.quantile(R[:,0],.95),R[:,1].mean(),100*o))
    k=dict(net=g[0]>0,cift=g2[0]>0,btcden_iyi=g[0]>btc[0],sharpe=g[1]>max(btc[1],tr[1]),rastgele=o>=.95); print({a:bool(b) for a,b in k.items()},'GECTI' if all(k.values()) else 'KALDI')
    B=P[i0:i1,jb]
    for a,b in(('2024-01-01','2025-01-01'),('2025-01-01','2026-01-01'),('2026-01-01','2026-12-01')):
        a,b=g0(a)-a0-i0,min(g0(b)-a0-i0,len(v)-1); print(a,'secici %+.0f%% BTC %+.0f%% trend %+.0f%%'%tuple(100*(x[b]/x[a]-1) for x in(v,B,t2)))
    print('en cok tutulan',gor(Q,i0,i1).most_common(14))
    v1=sim(np.roll(Q,1,0),'T',W,i0,i1)[0][0]; print('1 gun gec',f(olc(v1)))
    r=np.diff(v)/v[:-1]; rb=np.diff(B)/B[:-1]; G=np.random.default_rng(1); L=30; kk=len(r)//L+1; ix=(G.integers(0,len(r)-L,(4000,kk))[:,:,None]+np.arange(L)).reshape(4000,-1)[:,:len(r)]
    print('yillik ort alt sinir %%95 %.0f%%; BTC farki alt sinir %.0f%%; en iyi 10 gun haric %.0f%%'%(36500*np.quantile(r[ix].mean(1),.05),36500*np.quantile((r-rb)[ix].mean(1),.05),100*(np.prod(1+np.sort(r)[:-10])-1)))
    w=[v[s+364]/v[s]-1 for s in range(0,len(v)-365,15)]; wb=[B[s+364]/B[s]-1 for s in range(0,len(v)-365,15)]; print('1 yillik pencereler karli %%%.0f BTCden iyi %%%.0f en kotu %.0f%%'%(100*np.mean(np.array(w)>0),100*np.mean(np.array(w)>np.array(wb)),100*min(w)))
