import pickle,re,numpy as np
G=86400000
HARIC=set("USDC BUSD TUSD USDP PAX USDS FDUSD DAI SUSD USTC UST USDSB EUR GBP AUD TRY BRL RUB BKRW BIDR IDRT NGN UAH ZAR AEUR EURI USD1 USDE XUSD BFUSD RLUSD PAXG XAUT USDP PYUSD U WBTC WBETH BNSOL BETH STETH WSTETH CBBTC TUSDB USDQ LDUSDC FRAX MUSD".split())
def yukle():
    D={}
    for p in range(4): D.update(pickle.load(open(f'gun/{p}.pkl','rb')))
    return {k[:-4]:np.array(sorted({r[0]:r for r in v}.values())) for k,v in D.items() if k[:-4] not in HARIC and len(v)>30}
def ilk50(D,n=50):
    "{gun_no: set} -- yalnız önceki 30 günün hacmiyle"
    H={}
    for c,a in D.items():
        g=(a[:,0]//G).astype(int); q=a[:,6]
        for i in range(30,len(a)):
            if g[i-1]-g[i-30]==29: H.setdefault(g[i],[]).append((np.median(q[i-30:i]),c))
        if len(a)>30: H.setdefault(g[-1]+1,[]).append((np.median(q[-30:]),c))
    return {g:{c for _,c in sorted(l,reverse=True)[:n]} for g,l in H.items()}
