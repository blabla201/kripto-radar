from fikir import *
from sec4 import sim
def donem(Q,U,W,P,i0,i1,K,m=MAL,H=7): return sim(Q,'D',W,i0,i1,m=m,K=K,H=H,U=U)[0].mean(0)
def L_(arg):
    c,a,uye,z=arg; o,h,l,c_,q=a[:,1],a[:,2],a[:,3],a[:,4],a[:,6]; ts=a[:,0]; pc=np.r_[c_[0],c_[:-1]]; atr=ema(np.maximum(h,pc)-np.minimum(l,pc),0,1/14); hq=kay(q,42,np.mean); out=[]; hep=[]; bit=int(round(6*z)); bos=-1
    for i in range(200,len(c_)-bit-2):
        g=int((ts[i]+G//6)//G)
        if g not in uye or g<i21 or ts[i+1]-ts[i]!=G//6: continue
        s=o[i]-l[i]>=3*z*atr[i-1] and q[i]>3*hq[i-1] and c_[i]>(h[i]+l[i])/2
        if not s and (i*7+len(c))%40: continue
        gi=o[i+1]; st=l[i]
        if not 0<st<gi: continue
        for j in range(i+1,i+1+bit):
            if l[j]<=st: cik=min(o[j],st) if j>i+1 else st; break
        else: cik=o[j+1]
        t=(g,c,gi,st,[(max(g,int(ts[j]//G)),1.,cik)],(cik*(1-MAL)-gi*(1+MAL))/(gi-st),(cik*(1-MAL))/(gi*(1+MAL))-1); hep.append((g,t[6]))
        if s and i>bos: out.append(t); bos=j
    return out,hep
if __name__=='__main__':
    z=np.load('ogr.npz',allow_pickle=True); a0=int(z['a0']); C=list(z['C']); P,S,U=z['P'],z['S'],z['U']; jb=C.index('BTC'); B=P[:,jb]; bt=np.repeat(S[:,jb][:,None],P.shape[1],1); bir=np.ones_like(bt); I=(i21-a0,i24-a0,i27-a0); rg=np.random.default_rng(0); b2=olc(B[I[1]:I[2]])
    lp=np.log(P); r30=lambda n:lp-np.vstack([np.full((n,P.shape[1]),np.nan),lp[:-n]])
    F={}; [F.update(pickle.load(open(f'fon/{p}.pkl','rb'))) for p in range(4)]; FO=np.full(P.shape,np.nan); tt=defaultdict(list)
    for c,v in F.items():
        if c in C:
            d=defaultdict(float); 
            for t,x in v: d[int(t//G)-a0]+=x
            s=np.full(len(P),np.nan); 
            for t,x in d.items():
                if 0<=t<len(P): s[t]=x
            FO[:,C.index(c)]=s
    fo=lambda n:kay2(FO,n)
    def kay2(M,n): return np.column_stack([kay(M[:,j],n,np.mean) for j in range(M.shape[1])])
    UF=lambda n:U&np.isfinite(fo(n)); print('fonlamasi olan coin/gun 2024+ ort',UF(7)[I[1]:I[2]].sum(1).mean().round(1),'2021-23',UF(7)[I[0]:I[1]].sum(1).mean().round(1))
    for ad,Q,Uu,W,K,ko in(('M',r30(30),U,bir,3,[(r30(22),U),(r30(38),U)]),('F',-fo(7),UF(7),bt,5,[(-fo(5),UF(5)),(-fo(9),UF(9))])):
        v1,v2,vc=donem(Q,Uu,W,P,I[0],I[1],K),donem(Q,Uu,W,P,I[1],I[2],K),donem(Q,Uu,W,P,I[1],I[2],K,m=.003); k=[olc(donem(q,u,W,P,I[1],I[2],K))[0] for q,u in ko]
        rr=np.array([olc(sim(rg.random(P.shape),'D',W,I[1],I[2],K=K,dilim=s%7,U=Uu)[0][0])[0] for s in range(60)]); o=olc(v2); print(ad,'21-23',f(olc(v1)),'| 24-26',f(o),'| 2x %+.0f%%'%(100*olc(vc)[0]),'komsu',[f'{100*x:+.0f}%' for x in k],'rastgeleden iyi %%%.0f'%(100*(rr<o[0]).mean()),'rastgele ortanca %.0f%%'%(100*np.median(rr)),flush=True)
    D4={}; [D4.update(pickle.load(open(f'd4/{p}.pkl','rb'))) for p in range(4)]; D4={c:np.array(sorted({r[0]:r for r in v}.values())) for c,v in D4.items() if len(v)>260 and c not in evren.HARIC}; D4={c:a[a[:,0]<i27*G] for c,a in D4.items()}
    E=evren.ilk50(evren.yukle()); uye=defaultdict(set); [uye[c].add(int(g)) for g,s in E.items() for c in s]
    with ProcessPoolExecutor(4) as h:
        for zz in(1.,.75,1.25):
            o=list(h.map(L_,[(c,a,uye[c],zz) for c,a in D4.items() if c in uye and len(a)>260],chunksize=8)); T=sorted((t for a,_ in o for t in a),key=lambda t:(t[0],t[1]))
            for ad,x,y in(('21-23',i21,i24),('24-26',i24,i27)):
                k=[t for t in T if x<=t[0]<y]; r=np.array([t[6] for t in k]); hr=np.array([r_ for _,b in o for g,r_ in b if x<=g<y])
                v,n=portfoy([t[:6] for t in k],P,C,a0,x,y); print('L',zz,ad,f(olc(v)),'islem',len(k),n,'ort getiri %+.2f%% karli %%%.0f'%(100*r.mean(),100*(r>0).mean()),'rastgele ort %+.2f%%'%(100*hr.mean()),'rastgeleden iyi %%%.0f'%(100*(rg.choice(hr,(2000,len(r))).mean(1)<r.mean()).mean()),flush=True)
    # zarar siniri
    from trend import agirlik,yurut
    t2=yurut(agirlik('R2',C,P,S,z['U'],z['U']),P,I[0],I[2],.0015)[0]; r=np.diff(t2)/t2[:-1]; e=[1.]; zir=1.; bek=0; dur=0
    for x in r:
        if bek: bek-=1; e.append(e[-1]); zir=e[-1] if not bek else zir; continue
        e.append(e[-1]*(1+x)); zir=max(zir,e[-1])
        if e[-1]<zir*.9: bek=30; dur+=1; e[-1]*=1-MAL
    print('trend 2021-26',f(olc(t2)),'| %10 zarar siniri ile',f(olc(np.array(e))),'durma',dur)
