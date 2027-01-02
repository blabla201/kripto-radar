from esit4 import *
def kos5(T,by,bi,mal=None,stop=None):
    import tarayici.defter as de
    if mal: sikisma.MALIYET=de.MALIYET=mal
    db=sqlite3.connect(':memory:'); db.row_factory=sqlite3.Row; B=Sikisma(db); V=[1000.]
    for g in range(by,bi):
        e=set(B.coinler()); ks={c for c,_ in T[g][0]}; f={c:AC[c].get(g*GUN) or L[c][-1][4] for c in e|ks|{'BTC'}}; B.guncelle(T[g],veri(g,e|ks|{'BTC'}),f,g*GUN+180000,1,1)
        V.append(B.degerler({c:{x:y for x,y in ()} or (KP[c].get(g*GUN) or f.get(c) or L[c][-1][4]) for c in set(B.coinler())|{'BTC'}})[0])
    sikisma.MALIYET=de.MALIYET=MAL; return np.array(V),db
AC={c:{x[0]:x[1] for x in m} for c,m in L.items()}; KP={c:{x[0]:x[4] for x in m} for c,m in L.items()}
if __name__=='__main__':
    import os; t0=time.time(); TT={}
    for ad,by,bi in(('21',i21,i24),('24',i24,i27)):
        if ad not in sys.argv[1:]: continue
        if not os.path.exists(f'T{ad}.pkl'):
            with ProcessPoolExecutor(4) as h: pickle.dump(dict(h.map(t_,range(by,bi),chunksize=8)),open(f'T{ad}.pkl','wb'))
        T=pickle.load(open(f'T{ad}.pkl','rb')); V,db=kos5(T,by,bi); W,_=kos5(T,by,bi,.003); r=db.execute('select count(*) n, count(kar) b, sum(kar>0) k from sikisma_islem').fetchone()
        print(ad,f(olc(V)),'| 2x',f(olc(W)),'| alim',r['n']-r['b'],'satis',r['b'],'karli %%%.0f'%(100*r['k']/r['b']),'yil',{y:round(100*(V[min(g0(f'{y+1}-01-01')-by,len(V)-1)]/V[g0(f'{y}-01-01')-by]-1)) for y in range(2021,2027) if by<=g0(f'{y}-01-01')<bi})
        if ad=='24':
            al=[(x['ts']//GUN,x['coin']) for x in db.execute('select * from sikisma_islem where tutar>0')]; gs={(t[0],t[1]) for t in TB}
            for g,c in al:
                if (g,c) not in gs: print('  fazla',g,c,'arastirmada ayni coin acik sayiliyordu:',[(t[0],t[4][-1][0],(t[0],c) in al) for t in TB if t[1]==c and t[0]<g<=t[4][-1][0]])
            kar=[x['kar'] for x in db.execute('select kar from sikisma_islem where kar is not null')]; print('  ortanca kar %.2f, en iyi 10 toplami %.0f, hepsi %.0f'%(np.median(kar),sum(sorted(kar)[-10:]),sum(kar)),'bos gun %%%.0f'%0)
    print(round(time.time()-t0),'sn')
