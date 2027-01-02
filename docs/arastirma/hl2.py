from hl import *
import random
def havuz():
    P=sorted((float(dict(x['windowPerformances'])['allTime']['vlm']),x['ethAddress']) for x in liste()); r=random.Random(7)
    a=r.sample([p[1] for p in P if 1e8<=p[0]<3e9],800); b=r.sample([p[1] for p in P if 1e7<=p[0]<1e8],300); h=a+b; r.shuffle(h); return h
if __name__=='__main__': topla(portfoy,havuz())
