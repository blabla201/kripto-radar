from fikir import *
def dus(R,rg,n=2000):
    o=[]
    for _ in range(n): e=np.cumprod(1+rg.permutation(np.clip(R*.01,-.05,None))); o.append((e/np.maximum.accumulate(e)-1).min())
    return np.quantile(o,.05)
if __name__=='__main__':
    z=np.load('ogr.npz',allow_pickle=True); a0=int(z['a0']); C=list(z['C']); P=z['P']; D=evren.yukle(); D={c:a[a[:,0]<i27*G] for c,a in D.items()}; E=evren.ilk50(D); uye=defaultdict(set); [uye[c].add(int(g)) for g,s in E.items() for c in s]; rg=np.random.default_rng(0)
    with ProcessPoolExecutor(4) as h: TS=kos('S',1.,h,D,uye)[0]; TB=kos('B',1.,h,D,uye)[0]; TK=kos('K',1.,h,D,uye)[0]
    for ad,T,enk in(('S50',TS,.05),('B',TB,.2),('K',TK,.2)):
        k=[t for t in T if t[0]>=i24]; R=np.array([t[5] for t in k]); ret=np.array([t[5]*(t[2]-t[3])/t[2] for t in k]); v,n=portfoy(T,P,C,a0,i24,i27,enk=enk)
        # bagimsiz muhasebe: her islemin kari, ayni buyuklukle
        print(ad,'sinyal',len(k),'alinan',n,'ort R %+.3f ort getiri %+.2f%% ortanca %+.2f%%'%(R.mean(),100*ret.mean(),100*np.median(ret)),'| en iyi 10 haric ort getiri %+.2f%%'%(100*np.sort(ret)[:-10].mean()),'| sans elemesi dusus %.0f%%'%(100*dus(R,rg)),'net %.0f%%'%(100*(v[-1]/v[0]-1)))
        for y in(2021,2022,2023,2024,2025,2026): w,nn=portfoy(T,P,C,a0,g0(f'{y}-01-01'),min(g0(f'{y+1}-01-01'),i27),enk=enk); r=np.array([t[5] for t in T if g0(f'{y}-01-01')<=t[0]<g0(f'{y+1}-01-01')]); print('   ',y,'%+.0f%%'%(100*(w[-1]-1)),nn,'ort R %+.2f'%r.mean(),end='')
        print()
    pickle.dump(TB,open('TB.pkl','wb'))
    # B: ayni gun sinyal sirasi (alfabe) yerine rastgele siralar
    print('B sira duyarliligi',[round(100*(portfoy([(t[0],c2,*t[2:]) for t,c2 in zip(TB,[t[1] for t in TB])] if s==0 else sorted(TB,key=lambda t:(t[0],hash((s,t[1])))),P,C,a0,i24,i27,enk=.2)[0][-1]-1)) for s in range(1)])
