import sys,re,io,csv,zipfile,time,pickle,http.client,ssl,urllib.request
from concurrent.futures import ThreadPoolExecutor
B='https://s3-ap-northeast-1.amazonaws.com/data.binance.vision'
def al(u):
    for k in range(5):
        try: return urllib.request.urlopen(urllib.request.quote(u,safe=':/?=&%'),timeout=30).read()
        except Exception as e:
            if getattr(e,'code',0)==404: return None
            time.sleep(1+k)
    raise RuntimeError(u)
def liste(prefix,delim=False):
    out,mk=[],''
    while True:
        x=al(f"{B}?prefix={prefix}&marker={mk}"+('&delimiter=/' if delim else '')).decode()
        out+=re.findall(r'<Prefix>([^<]+/)</Prefix>' if delim else r'<Key>([^<]+\.zip)</Key>',x)
        if '<IsTruncated>true' not in x: return out
        mk=(re.findall('<NextMarker>([^<]+)',x) or [out[-1]])[0]
def oku(b):
    z=zipfile.ZipFile(io.BytesIO(b)); R=[r for r in csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())) if r and r[0].isdigit()]
    return [(int(r[0])//(1000 if len(r[0])>14 else 1),*map(float,r[1:6]),float(r[7])) for r in R]
if __name__=='__main__':
    p=int(sys.argv[1]); P='data/spot/monthly/klines/'
    s=[x.split('/')[-2] for x in liste(P,True) if x.count('/')==5]
    s=sorted({x for x in s if x.endswith('USDT') and not re.search(r'(UP|DOWN|BULL|BEAR)USDT$',x)} | ({'JUPUSDT','SYRUPUSDT'}&set(s)))[p::4]
    t=time.time()
    with ThreadPoolExecutor(40) as h:
        K=[k for l in h.map(lambda x:liste(f'{P}{x}/1d/'),s) for k in l]
        D={}
        for k,b in zip(K,h.map(lambda k:al(f'{B}/{k}'),K)): D.setdefault(k.split('/')[4],[]).extend(oku(b) if b else [])
    pickle.dump(D,open(f'gun/{p}.pkl','wb')); print(p,len(s),'sembol',len(K),'dosya',round(time.time()-t),'sn')
