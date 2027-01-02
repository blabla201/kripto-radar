from hl6 import *
T=hl3.tablo(O); ix={c:j for j,c in enumerate(C)}
Ay=sec_(T,50,G); sec=kaps(Ay,G); V,n,dl=kos(sec,G,C,A,U)
# 1) evren sepeti: gunluk yeniden dengeleme yerine aylik al-tut; ve tekil coin dagilimi
gs=sorted({g for g in range(B,S) if ayi(g)!=ayi(g-1) or g==B})+[S]; v=1.; v2=[]
for a,b in zip(gs,gs[1:]):
    r=[A[b-B,ix[c]]/A[a-B,ix[c]]-1 for c in U[a]]; r=[x for x in r if x==x]; v*=1+np.mean(r); v2.append((ayi(a),len(r),round(100*np.mean(r)),round(100*min(r)),round(100*max(r))))
print('evren aylik al-tut %+.0f%%'%(100*(v-1))); print(v2)
gr=np.array([np.nanmean([A[g+1-B,ix[c]]/A[g-B,ix[c]]-1 for c in U[g]]) for g in range(B,S)]); print('gunluk ort %.3f%% ss %.2f%% en kotu'%(100*gr.mean(),100*gr.std()),[(str(d.date(1970,1,1)+d.timedelta(int(i)+B)),round(100*gr[i],1)) for i in np.argsort(gr)[:5]])
hepsi=[c for c in C if A[0,ix[c]]==A[0,ix[c]] and c in U[B]]; print('ilk gunun 50 coini tek tek, bastan sona ortanca %+.0f%% artida %d/%d'%(100*np.nanmedian([A[S-B,ix[c]]/A[0,ix[c]]-1 for c in hepsi]),sum(A[S-B,ix[c]]>A[0,ix[c]] for c in hepsi),len(hepsi)))
# 2) rastgele, AYNI HESAP IKI KEZ SAYILMADAN; havuz = izlenebilen butun hesaplar
def rast2(arg):
    s,alt,n=arg; r=random.Random(s); Ay={a:r.sample(l,min(n[a],len(l))) for a,l in alt.items()}; V,k,q=kos(kaps(Ay,G),G,C,A,U); return V[-1]-1,k,q
if __name__=='__main__':
    say={a:int(round(np.mean([len(sec[g]) for g in sec if ayi(g)==a] or [0]))) for a in Ay}
    K=set(hl4.kontrol())
    for ad_,f_ in(('yalniz kontrol',lambda h:h in K),('indirilen herkes',lambda h:True)):
        alt={a:[q[0] for q in s if f_(q[0]) and G.get(q[0])] for a,s in T.items() if a>='2025-01-01'}
        with ProcessPoolExecutor(4) as h: r=list(h.map(rast2,[(s,alt,say) for s in range(300)],chunksize=5))
        x=np.array([q[0] for q in r]); print(ad_,'ayda',round(np.mean([len(l) for l in alt.values()])),'%%5 %+.0f ortanca %+.0f %%95 %+.0f | ana bunlarin %%%.0f inden iyi | islem %.0f yatirili %%%.0f'%(*(100*np.quantile(x,[.05,.5,.95])),100*(x<V[-1]-1).mean(),np.mean([q[1] for q in r]),100*np.mean([q[2] for q in r])))
    v,k,q=kos(kaps(sec_(T,100,G),G),G,C,A,U); print('100 hesap (kayit eksik):',olc(v),k,q,'izlenen ort %.0f'%np.mean([len(x) for x in kaps(sec_(T,100,G),G).values()]))
    # 3) nakitte durma etkisi: yalniz pozisyondayken
    for e_ in(1,2): v,k,q=kos(sec,G,C,A,U,enaz=e_); print('en az',e_,'hesap:',olc(v),k,'yatirili %.0f%%'%(100*q))
