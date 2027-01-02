import sys,pickle,time,io,csv,zipfile
from concurrent.futures import ThreadPoolExecutor
from gun import liste,al,B
def oku(b):
    z=zipfile.ZipFile(io.BytesIO(b)); R=[r for r in csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())) if r and r[0].isdigit()]
    return [(int(r[0])//(1000 if len(r[0])>14 else 1),*map(float,r[1:6]),float(r[7]),float(r[8]),float(r[10])) for r in R]  # + islem sayisi, alici hacmi (USDT)
p=int(sys.argv[1]); t=time.time(); C=sorted({c for q in range(4) for c in pickle.load(open(f'dort{q}.pkl','rb'))})[p::4]; P='data/spot/monthly/klines/'
with ThreadPoolExecutor(40) as h:
    K=[k for l in h.map(lambda c:liste(f'{P}{c}USDT/4h/'),C) for k in l if k.split('-')[-2]+'-'+k.split('-')[-1][:2]>='2018-06']; D={}
    for k,b in zip(K,h.map(lambda k:al(f'{B}/{k}'),K)): D.setdefault(k.split('/')[4][:-4],[]).extend(oku(b) if b else [])
pickle.dump(D,open(f'd4/{p}.pkl','wb')); print(p,len(C),'coin',len(K),'dosya',round(time.time()-t),'sn',max(r[-1][0] for r in D.values() if r))
