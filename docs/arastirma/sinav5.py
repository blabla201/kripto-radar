import pickle, numpy as np
from avci import *
R=pickle.load(open('avciR.pkl','rb')); z=np.load('avciQ.npz'); q,e=z['F0'],z['F2']; y=np.array([netR(x) for x in R]); g=np.array([int(x[0]//G) for x in R]); b0,b1=g0('2024-01-01'),g0('2026-12-01'); s=(g>=b0)&(g<b1); k=s&(q>e)
Z=np.load('ogr.npz',allow_pickle=True); a0=int(Z['a0']); B=Z['P'][b0-a0:b1-a0,list(Z['C']).index('BTC')]
def rast(i):
    r=np.random.default_rng(i); idx=np.flatnonzero(s); m=np.zeros(len(R),bool); m[r.choice(idx,k.sum(),replace=False)]=True; return olc4(portfoy4(R,m,r.random(len(R)),b0,b1)[0])[0],y[m].mean()
if __name__=='__main__':
    v,n=portfoy4(R,k,q,b0,b1); o=olc4(v); o2=olc4(portfoy4(R,k,q,b0,b1,m=.003)[0]); b=olc(B)
    print('suzulmemis n',s.sum(),'R %+.3f'%y[s].mean(),'| secilen n',k.sum(),'R %+.3f karli %%%.0f'%(y[k].mean(),100*(y[k]>0).mean())); print('AVCI',f(o),'islem',n,'| cift maliyet',f(o2)); print('BTC',f(b))
    with ProcessPoolExecutor(4) as h: X=np.array(list(h.map(rast,range(300),chunksize=5)))
    p=(X[:,0]<o[0]).mean(); print('rastgele ortanca %.0f%% %%95 %.0f%% yuzdelik %.1f'%(100*np.median(X[:,0]),100*np.quantile(X[:,0],.95),100*p))
    ya=dict(net=o[0]>0,cift=o2[0]>0,rastgele=p>=.95); print({a:bool(c) for a,c in ya.items()},'YARISA GIRER' if all(ya.values()) else 'KALDI','| BTCden iyi',bool(o[0]>b[0] and o[2]>b[2]))
    w=v[5::6]
    for a,c in(('2024-01-01','2025-01-01'),('2025-01-01','2026-01-01'),('2026-01-01','2026-12-01')):
        i,j=g0(a)-b0,min(g0(c)-b0,len(w)-1); m=k&(g>=g0(a))&(g<g0(c)); print(a[:4],'avci %+.0f%% BTC %+.0f%% n %d R %+.3f'%(100*(w[j]/w[i]-1),100*(B[j]/B[i]-1),m.sum(),y[m].mean()))
