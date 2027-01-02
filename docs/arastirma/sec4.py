import numpy as np, sys
from ogr import *
z=np.load('ogr.npz',allow_pickle=True); a0=int(z['a0']); C=list(z['C']); P,S,U,Q=z['P'],z['S'],z['U'].copy(),z['A2']; jb=C.index('BTC'); bt=S[:,jb]
for c in('BTC','ETH'): U[:,C.index(c)]=False
def pay(ad): b=np.repeat(bt[:,None],P.shape[1],1); return {'b':b,'k':S,'o':(b+S)/2}[ad]
def sim(Q,duzen,W,i0,i1,m=.0015,K=5,H=7,TUT=15,esik=.2,dilim=None,U=U):
    N=P.shape[1]; R=np.zeros(P.shape); R[1:]=np.nan_to_num(P[1:]/P[:-1]-1); vs=[]; isl=0; yat=[]
    for d in((range(H) if dilim is None else [dilim]) if duzen=='D' else [0]):
        q=np.zeros(N); nakit=1.; v=[]; sec=np.array([],int)
        for t in range(i0,i1):
            if t>i0: q=q*(1+R[t])
            ol=np.isnan(P[t]); kap=q[ol].sum()
            if kap>0: nakit+=kap*(1-m); q[ol]=0
            k=np.flatnonzero(U[t]&np.isfinite(Q[t])); yen=True
            if duzen=='D': 
                yen=(t-i0)%H==d or t==i0
                if yen: sec=k[np.argsort(-Q[t,k],kind='stable')[:K]]
            else:
                s=k[np.argsort(-Q[t,k],kind='stable')]; kal=[j for j in s[:TUT] if j in set(sec)][:K]; sec=np.array(kal+[j for j in s if j not in kal][:K-len(kal)],int)
            if yen:
                top=nakit+q.sum(); h=np.zeros(N); h[sec]=W[t,sec]*top/K; df=h-q
                if duzen=='T': df=np.where((np.abs(df)>esik*np.maximum(h,1e-12))&(np.abs(df)>1e-9),df,0)
                mal=np.abs(df).sum()*m; al=df[df>0].sum(); kul=nakit-df[df<0].sum()-mal
                if al>kul: df=np.where(df>0,df*max(0,kul/al),df); mal=np.abs(df).sum()*m
                isl+=(df!=0).sum(); q=q+df; nakit-=df.sum()+mal
            yat.append(q.sum()/(nakit+q.sum())); v.append(nakit+q.sum())
        vs.append(v)
    return np.array(vs),isl,np.mean(yat)
f=lambda x:'net %+.0f%% Sharpe %.2f dusus %.0f%%'%(100*x[0],x[1],100*x[2])
if __name__=='__main__':
    i0,i1=g0('2021-01-01')-a0,g0('2024-01-01')-a0
    for du in'DT':
        for p in'bko': v,n,y=sim(Q,du,pay(p),i0,i1); print('SECIM 2021-2023',du,p,f(olc(v.mean(0))),'islem',n,'ort yatirim %.0f%%'%(100*y))
    print('BTC',f(olc(P[i0:i1,jb])))
