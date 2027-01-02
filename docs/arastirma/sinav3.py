import numpy as np, time
from ogr import *
from trend import agirlik, yurut
from concurrent.futures import ProcessPoolExecutor
z=np.load('ogr.npz',allow_pickle=True); a0=int(z['a0']); C=list(z['C']); P,S,U,Q=z['P'],z['S'],z['U'],z['A2']; jb=C.index('BTC'); bt=S[:,jb]; i0,i1=g0('2024-01-01')-a0,g0('2026-12-01')-a0
def rast(s):
    q=np.random.default_rng(s).random(P.shape); return olc(portfoy(q,U,P,bt,i0,i1,dilim=s%7)[0])[:2]+olc(portfoy(q,U,P,bt,i0,i1,dilim=s%7,m=0)[0])[:1]
if __name__=='__main__':
    t0=time.time(); V=portfoy(Q,U,P,bt,i0,i1); V2=portfoy(Q,U,P,bt,i0,i1,m=.003); v=V.mean(0); g=olc(v); g2=olc(V2.mean(0)); btc=olc(P[i0:i1,jb])
    t2=yurut(agirlik('R2',C,P,S,z['U'],U),P,i0,i1,.0015)[0]; tr=olc(t2); f=lambda x:'net %+.1f%% Sharpe %.2f dusus %.0f%%'%(100*x[0],x[1],100*x[2])
    print('A2 s1',f(g),'| cift maliyet',f(g2),'| baslangic gunleri',[round(float(olc(x)[0]),2) for x in V]); print('BTC',f(btc)); print('trend botu',f(tr))
    with ProcessPoolExecutor(4) as h: R=np.array(list(h.map(rast,range(300),chunksize=5)))
    br=np.mean([olc(x)[0] for x in portfoy(Q,U,P,bt,i0,i1,m=0)]); print('rastgele: net ortanca %.0f%% %%95 %.0f%% | model yuzdelik (net) %.1f maliyetsiz %.1f'%(100*np.median(R[:,0]),100*np.quantile(R[:,0],.95),100*(R[:,0]<g[0]).mean(),100*(R[:,2]<br).mean()))
    k=dict(net=g[0]>0,cift=g2[0]>0,btcden_iyi=g[0]>btc[0],sharpe=g[1]>max(btc[1],tr[1]),rastgele=(R[:,0]<g[0]).mean()>=.95); print({a:bool(b) for a,b in k.items()},'GECTI' if all(k.values()) else 'KALDI')
    for y in('2024','2025','2026'):
        a,b=g0(y+'-01-01')-a0,min(g0(str(int(y)+1)+'-01-01')-a0,i1); print(y,'model %+.0f%% BTC %+.0f%% trend %+.0f%%'%tuple(100*(x[min(b-i0,len(x)-1)]/x[a-i0]-1) for x in(v,P[i0:i1,jb],t2)))
    from collections import Counter
    s=Counter(); 
    for t in range(i0,i1,7): k=np.flatnonzero(U[t]&np.isfinite(Q[t])); s.update(str(C[j]) for j in k[np.argsort(-Q[t,k])[:5]])
    print('secilenler',s.most_common(12))
    K=np.load('kir.npz'); s=(K['g']>=g0('2024-01-01'))&(K['g']<g0('2026-12-01'))&K['tek']; y=K['y']
    for ad,k in(('suzulmemis',s),('B2',s&(K['q']>K['e75']))):
        print('B',ad,'n',k.sum(),'ort R %+.3f karli %%%.0f'%(y[k].mean(),100*(y[k]>0).mean()),{yy:(int(m.sum()),round(float(y[m].mean()),3)) for yy in(2024,2025,2026) if (m:=k&(K['g']>=g0(f'{yy}-01-01'))&(K['g']<g0(f'{yy+1}-01-01'))).any()})
    print(round(time.time()-t0),'sn')
