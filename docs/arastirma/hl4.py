# secilen + kontrol hesaplarinin islemleri
from hl import *
import random,hl2,hl3
def secilen():
    T=hl3.tablo(hl3.oku()); S={}
    for a,s in T.items():
        if a>='2025-01-01' and len(s)>=100:
            for q in sorted(s,key=lambda q:-q[1])[:50]: S[q[0]]=S.get(q[0],0)+1
    return S
def kontrol(n=250): return random.Random(8).sample(sorted(hl2.havuz()),n)
def cek(a,bas=1704067200000):
    y=f'{K}/f/{a}.json'
    if os.path.exists(y): return
    out,t,gor,hizli=[],bas,set(),0
    while True:
        r=iste({'type':'userFillsByTime','user':a,'startTime':t,'aggregateByTime':True},w=20); yeni=[x for x in r if x['tid'] not in gor]; gor|={x['tid'] for x in yeni}; bekle(len(r)/20)
        out+=[[x['time'],x['coin'],x['side'],float(x['px']),float(x['sz']),float(x['startPosition'])] for x in yeni if x['coin'][0]!='@' and ':' not in x['coin'] and '/' not in x['coin']]
        if len(r)<1900 or not yeni: break
        if max(x['time'] for x in r)-min(x['time'] for x in r)<30*86400000: hizli=1; break
        t=max(x['time'] for x in r)
    json.dump(dict(hizli=hizli,n=len(gor),f=out),open(y+'.t','w')); os.replace(y+'.t',y)
if __name__=='__main__':
    S=secilen(); L=sorted(S,key=lambda a:-S[a]); Q=kontrol(); print('secilen',len(L),'kontrol',len(Q),'birlesim',len(set(L)|set(Q)),flush=True)
    sira=[]; [sira.extend(x) for x in zip(L,Q)]; m=min(len(L),len(Q)); sira+=L[m:]+Q[m:]; topla(cek,list(dict.fromkeys(sira)))
