# Hyperliquid acik verisi. Kimlik/anahtar yok; yalniz okuma. Agirlik siniri dakikada 1200.
import json,os,sys,time,urllib.request,threading
from concurrent.futures import ThreadPoolExecutor
K='hl'; os.makedirs(K+'/p',exist_ok=True); os.makedirs(K+'/f',exist_ok=True); A='https://api.hyperliquid.xyz/info'
_k=threading.Lock(); _s=[0.]
def bekle(w):
    with _k: t=max(time.time(),_s[0]); _s[0]=t+w*60/1100
    time.sleep(max(0,t-time.time()))
def iste(g,w=20):
    for d in range(7):
        bekle(w)
        try: return json.load(urllib.request.urlopen(urllib.request.Request(A,json.dumps(g).encode(),{'Content-Type':'application/json'}),timeout=30))
        except Exception as e:
            h=e; time.sleep(3*2**d if getattr(e,'code',0)==429 else 2)
    raise h
def liste():
    if not os.path.exists(K+'/liste.json'):
        b=urllib.request.urlopen('https://stats-data.hyperliquid.xyz/Mainnet/leaderboard',timeout=120).read(); json.loads(b); open(K+'/liste.json','wb').write(b)
    return json.load(open(K+'/liste.json'))['leaderboardRows']
def portfoy(a):
    y=f'{K}/p/{a}.json'
    if not os.path.exists(y):
        r=iste({'type':'portfolio','user':a}); json.dump(r,open(y+'.t','w')); os.replace(y+'.t',y)
def islemler(a,bas=0):
    """Eskiden yeniye butun erisilebilir islemler: [zaman,coin,yon,fiyat,miktar,once]."""
    y=f'{K}/f/{a}.json'
    if os.path.exists(y): return
    out,t,gor=[],bas,set()
    while True:
        r=iste({'type':'userFillsByTime','user':a,'startTime':t,'aggregateByTime':True},w=120); yeni=[x for x in r if x['tid'] not in gor]; gor|={x['tid'] for x in yeni}
        out+=[[x['time'],x['coin'],x['side'],float(x['px']),float(x['sz']),float(x['startPosition'])] for x in yeni]
        if len(r)<2000 or not yeni: break
        t=max(x['time'] for x in r)
    json.dump(out,open(y+'.t','w')); os.replace(y+'.t',y)
def topla(f,L,n=8):
    hata=[]
    def g(a):
        try: f(a)
        except Exception as e: hata.append((a,repr(e)[:80]))
    with ThreadPoolExecutor(n) as h: list(h.map(g,L))
    print(f.__name__,len(L),'hata',len(hata),hata[:2])
