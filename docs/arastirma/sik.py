from fikir import *
def rs(s):
    rg=np.random.default_rng(s); k={c:rg.random() for c in C}; return [portfoy([(t[0],t[1],*t[2:]) for t in sorted(TB,key=lambda t:t[0])],P,C,a0,i24,i27,enk=.2)[0][-1]] if s<0 else pf2(s)
def pf2(s,b0=None,b1=None,m=MAL):
    # portfoy() ile ayni, yalniz ayni gun sirasi rastgele: coin adlarini gecici karistir
    import fikir; rg=np.random.default_rng(s); ix={c:j for j,c in enumerate(C)}; p=list(rg.permutation(len(C))); ad={c:f'{p[j]:04d}' for c,j in ix.items()}; C2=[ad[c] for c in C]
    v=portfoy([(t[0],ad[t[1]],*t[2:]) for t in TB],P,C2,a0,b0 or i24,b1 or i27,enk=.2,m=m)[0]; return v[-1]-1
z=np.load('ogr.npz',allow_pickle=True); a0=int(z['a0']); C=[str(c) for c in z['C']]; P=z['P']; TH=pickle.load(open('TB.pkl','rb')); TB=[t for t in TH if t[1] not in('BTC','ETH')]
if __name__=='__main__':
    for ad,T in(('hepsi',TH),('BTC/ETH haric',TB)):
        a,o,c=(portfoy(T,P,C,a0,x,y,enk=.2,m=m) for x,y,m in((i21,i24,MAL),(i24,i27,MAL),(i24,i27,.003))); k=np.array([t[5] for t in T if t[0]>=i24]); print(ad,'21-23',f(olc(a[0])),a[1],'| 24-26',f(olc(o[0])),o[1],'| 2x %+.0f%%'%(100*olc(c[0])[0]),'sinyal',len(k),'karli %%%.0f'%(100*(k>0).mean()),'ort R %+.3f'%k.mean())
        print('   yillar',{y:round(100*(portfoy(T,P,C,a0,g0(f'{y}-01-01'),min(g0(f'{y+1}-01-01'),i27),enk=.2)[0][-1]-1)) for y in range(2021,2027)})
    with ProcessPoolExecutor(4) as h: r=np.array(list(h.map(pf2,range(200),chunksize=10)))
    print('rastgele sira: %%5 %.0f%% ortanca %.0f%% %%95 %.0f%%, zararda %%%.0f'%(*(100*np.quantile(r,[.05,.5,.95])),100*(r<0).mean()))
    d=np.array([sum(1 for t in TB if t[0]<=g and t[4][-1][0]>g) for g in range(i24,i27)]); print('ayni anda acik sinyal: ort %.1f en cok %d; hic yok %%%.0f'%(d.mean(),d.max(),100*(d==0).mean()),'sure ortanca',np.median([t[4][-1][0]-t[0] for t in TB if t[0]>=i24]))
