from hl5 import *
import datetime as d,warnings; warnings.filterwarnings('ignore')
C,A,U=pickle.load(open('hlfiyat.pkl','rb')); O=hl3.oku()
def ayi(g): return (d.date(1970,1,1)+d.timedelta(g)).strftime('%Y-%m-01')
def gunler(Ay): return {g:Ay.get(ayi(g),[]) for g in range(B,S+1)}
def sec_(T,n,G): return {a:[q[0] for q in sorted(s,key=lambda q:-q[1])[:n]] for a,s in T.items() if a>='2025-01-01'}
def kaps(Ay,G): return {g:[h for h in l if G.get(h) and G[h][0]<=g*GU] for g,l in gunler(Ay).items()}
def rast(arg):
    s,alt,n,tut=arg; r=random.Random(s); Ay={a:[r.choice(l) for _ in range(n[a])] if l else [] for a,l in alt.items()}; V,k,_=kos(kaps(Ay,G),G,C,A,U,tut); return V[-1]-1
def olay(sec):
    "sifirdan long acis: gun basina (evrene gore) ortalama getiri"
    out={1:{},3:{},7:{}}; ix={c:j for j,c in enumerate(C)}; n=0
    for g,l in sec.items():
        ev=[ix[c] for c in U[g]]
        for h in l:
            for (x,c) in OL[h].get(g,()):
                if c in U[g] and A[g-B,ix[c]]==A[g-B,ix[c]]:
                    n+=1
                    for k in out:
                        e=np.nanmean(A[g-B+k,ev]/A[g-B,ev]-1); y=A[g-B+k,ix[c]]/A[g-B,ix[c]]-1
                        if y==y: out[k].setdefault(g,[]).append(y-e)
    r={}
    for k,v in out.items():
        m=np.array([np.mean(x) for x in v.values()]); r[k]=(m.mean(),m.mean()/m.std()*(len(m)/k)**.5 if len(m)>2 else 0)
    return n,r
with ProcessPoolExecutor(4) as h: G={a:x for a,x in h.map(gunluk,[y[:-5] for y in os.listdir('hl/f') if y.endswith('.json')],chunksize=4)}
OL={a:{} for a in G}
for a,x in G.items():
    if x:
        for (g,c) in x[2]: OL[a].setdefault(g,[]).append((g,c))
if __name__=='__main__':
    T=hl3.tablo(O); f=lambda V:'%+.1f%% Sharpe %.2f dusus %.0f%%'%(100*olc(V)[0],olc(V)[1],100*olc(V)[2])
    print('islem dosyasi',len(G),'kopyalanamaz (hizli)',sum(x is None for x in G.values()))
    Ay=sec_(T,50,G); sec=kaps(Ay,G); ham=gunler(Ay); print('secilenlerden izlenebilen ort %.1f / 50'%np.mean([len(x) for x in sec.values()]))
    V,n,dl=kos(sec,G,C,A,U); V2,_,_=kos(sec,G,C,A,U,m=.003); print('ANA',f(V),'islem',n,'yatirili %%%.0f'%(100*dl),'| cift maliyet',f(V2))
    y=g0('2026-01-01')-B; print('  2025 %+.0f%%  2026 %+.0f%%'%(100*(V[y]-1),100*(V[-1]/V[y]-1)))
    b=A[:S-B+1,-1]/A[0,-1]; print('BTC',f(b)); ix={c:j for j,c in enumerate(C)}; e=np.cumprod([1.]+[1+np.nanmean([A[g+1-B,ix[c]]/A[g-B,ix[c]]-1 for c in U[g]]) for g in range(B,S)]); print('evren esit agirlik (maliyetsiz)',f(e))
    K=set(hl4.kontrol()); alt={a:[q[0] for q in s if q[0] in K and G.get(q[0])] for a,s in T.items() if a>='2025-01-01'}; say={a:int(round(np.mean([len(sec[g]) for g in sec if ayi(g)==a] or [0]))) for a in alt}; print('kontrol ayda',round(np.mean([len(x) for x in alt.values()])))
    with ProcessPoolExecutor(4) as h: r=np.array(list(h.map(rast,[(s,alt,say,5) for s in range(200)],chunksize=5)))
    print('rastgele hesaplar: %%5 %+.0f%% ortanca %+.0f%% %%95 %+.0f%% | ana kural bunlarin %%%.0f inden iyi'%(*(100*np.quantile(r,[.05,.5,.95])),100*(r<V[-1]-1).mean()))
    for g_,n_,t_ in((90,25,5),(90,50,3),(90,50,10),(30,50,5),(180,50,5)):
        v,k,_=kos(kaps(sec_(hl3.tablo(O,g_),n_,G),G),G,C,A,U,t_); print(f'  komsu {g_} gun, {n_} hesap, {t_} coin:',f(v),k)
    for ad_,x in(('secilen',sec),('kontrol',kaps(alt,G))):
        n,r=olay(x); print('olay',ad_,n,{k:'%+.2f%% t=%.1f'%(100*a,t) for k,(a,t) in r.items()})
