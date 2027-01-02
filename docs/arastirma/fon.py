# fonlama orani gecmisi (Binance arsivi, halka acik)
import sys,pickle,time,io,csv,zipfile
from concurrent.futures import ThreadPoolExecutor
from gun import liste,al,B
def oku(b):
    z=zipfile.ZipFile(io.BytesIO(b)); return [(int(r[0]),float(r[-1])) for r in csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())) if r and r[0].isdigit()]
p=int(sys.argv[1]); t=time.time(); C=sorted({c for q in range(4) for c in pickle.load(open(f'd4/{q}.pkl','rb'))})[p::4]; P='data/futures/um/monthly/fundingRate/'
def l(c):
    for x in(c,'1000'+c):
        k=liste(f'{P}{x}USDT/')
        if k: return [(c,i) for i in k]
    return []
with ThreadPoolExecutor(40) as h:
    K=[k for l_ in h.map(l,C) for k in l_]; D={}
    for (c,k),b in zip(K,h.map(lambda k:al(f'{B}/{k[1]}'),K)): D.setdefault(c,[]).extend(oku(b) if b else [])
pickle.dump(D,open(f'fon/{p}.pkl','wb')); print(p,len(C),'coin',len(D),'fonlamali',len(K),'dosya',round(time.time()-t),'sn')
