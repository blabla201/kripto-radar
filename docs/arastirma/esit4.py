# canli Sikisma sinifi == fikir.py 'B' (BTC/ETH haric)?  2024-01..2026-11 her gun
import sys,sqlite3,time,bisect; sys.path.insert(0,'/home/user/kripto-radar')
from sik import *
from tarayici import sikisma
from tarayici.sikisma import Sikisma,GUN
D={c:a[a[:,0]<i27*G] for c,a in evren.yukle().items()}; L={c:[(int(x[0]),*map(float,x[1:5]),float(x[6])) for x in a] for c,a in D.items()}; TS={c:[x[0] for x in m] for c,m in L.items()}
def veri(g,C=None): return {c:L[c][:k] for c in(C or L) if (k:=bisect.bisect_left(TS[c],g*GUN)) and (C or TS[c][k-1]==(g-1)*GUN)}
def t_(g): return g,sikisma.tara(veri(g),g)
if __name__=='__main__':
    t0=time.time(); by,bi=(g0(sys.argv[1]),g0(sys.argv[2])) if len(sys.argv)>2 else (i24,i27)
    with ProcessPoolExecutor(4) as h: T=dict(h.map(t_,range(by,bi),chunksize=8))
    db=sqlite3.connect(':memory:'); db.row_factory=sqlite3.Row; B=Sikisma(db); AC={c:{x[0]:x[1] for x in m} for c,m in L.items()}; V=[]
    for g in range(by,bi):
        e=set(B.coinler()); ks={c for c,_ in T[g][0]}; f={c:AC[c].get(g*GUN) or L[c][-1][4] for c in e|ks|{'BTC'}}; B.guncelle(T[g],veri(g,e|ks|{'BTC'}) ,f,g*GUN+180000,1,1); V.append(B.degerler(f)[0])
    al={(r['ts']//GUN,r['coin']) for r in db.execute('select * from sikisma_islem where tutar>0')}; sat=[(r['ts']//GUN-1,r['coin'],r['fiyat']) for r in db.execute('select * from sikisma_islem where tutar<0')]
    sg=[t for t in TB if by<=t[0]<bi]; gs={(t[0],t[1]):t for t in sg}; sin={(g,c) for g,x in T.items() for c,_ in x[0]}
    print('sinyal: arastirma',len(gs),'hepsi canli taramada da var mi',len(set(gs)-sin),'eksik:',sorted(set(gs)-sin)[:5]); print('canli alim',len(al),'arastirmada olmayan',sorted(al-set(gs))[:5])
    cik={(t[1],t[4][-1][0]):t[4][-1][2] for t in gs.values() if (t[0],t[1]) in al}; es=[(c,g,p,cik.get((c,g))) for g,c,p in sat]; print('satis',len(sat),'cikis gunu ayni',sum(x[3] is not None for x in es),'en buyuk fiyat farki',max((abs(x[2]/x[3]-1) for x in es if x[3]),default=0),[x for x in es if x[3] is None][:4])
    v,n=portfoy(TB,P,C,a0,by,bi,enk=.2); print('arastirma %+.1f%% islem %d | canli kod %+.1f%% islem %d'%(100*(v[-1]-1),n,100*(V[-1]/1000-1),len(al)),round(time.time()-t0),'sn')
