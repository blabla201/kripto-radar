"""Seviyelerin geçmişte nasıl sonuçlandığını ölçer (Binance'in herkese açık arşivi)."""
import csv
import io
import urllib.error
import urllib.request
import zipfile
from bisect import bisect_right
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

from .sinyal import GEREKLI, MALIYET, PROFIL, TF, Gosterge, Mum, birlestir, duzenle, seviye

ARSIV = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision/data/spot/monthly/klines"
AZAMI_MUM = 48  # bu sürede sonuçlanmayan işlem kapanıştan kapatılır


def _ay(coin, dilim, ay, klasor):
    f = Path(klasor) / f"{coin}USDT-{dilim}-{ay}.zip"
    if not f.exists():
        try:
            with urllib.request.urlopen(f"{ARSIV}/{coin}USDT/{dilim}/{f.name}", timeout=60) as r:
                f.write_bytes(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return []  # coin o ay listelenmemiş
            raise
    with zipfile.ZipFile(f) as z:
        satirlar = [r for r in csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())) if r[0].isdigit()]
    # 2025'ten beri zaman damgaları mikrosaniye
    return [[int(r[0]) // (1000 if len(r[0]) > 14 else 1), *map(float, r[1:6])] for r in satirlar]


def indir(coin, dilim, aylar, klasor="data"):
    Path(klasor).mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as h:
        return duzenle([x for l in h.map(lambda a: _ay(coin, dilim, a, klasor), aylar) for x in l], dilim, 10**15)


def islemler(mumlar, trend_mumlari, dilim, trend_dilimi):
    """Net sonuçlar (R). Sonraki açılışta alınır; aynı mumda stop hedeften önce sayılır."""
    g, tg, out, i = Gosterge(mumlar), Gosterge(trend_mumlari), [], 0
    kapanis = [m.ts + TF[trend_dilimi] for m in trend_mumlari]
    while i < len(mumlar) - 1:
        # ucuz ön eleme; asıl karar seviye() içinde
        s = seviye(g, i) if g.e20[i] > g.e50[i] and mumlar[i].c > mumlar[i].o else None
        j = bisect_right(kapanis, mumlar[i].ts + TF[dilim]) - 1 if s else -1
        if j < GEREKLI - 1 or not tg.yukselis(j):
            i += 1
            continue
        alim = mumlar[i + 1].o
        if not s.stop < alim < s.hedef1:
            i += 1
            continue
        cikis = None
        for k in range(i + 1, min(i + 1 + AZAMI_MUM, len(mumlar))):
            m = mumlar[k]
            if m.l <= s.stop:
                cikis = min(m.o, s.stop)
            elif m.h >= s.hedef1:
                cikis = s.hedef1
            if cikis:
                break
        cikis = cikis or mumlar[k].c
        giris = alim * (1 + MALIYET)
        out.append((cikis * (1 - MALIYET) - giris) / (giris - s.stop * (1 - MALIYET)))
        i = k + 1
    return out


def coin_testi(coin, donem):
    ham = {d: indir(coin, d, donem[d]) for d in ("1m", "5m", "1h", "1d")}
    mum = {**ham, "15m": birlestir(ham["5m"], "15m", "5m"), "4h": birlestir(ham["1h"], "4h", "1h")}
    return [(p, d, r) for p, (dilimler, t) in PROFIL.items() for d in dilimler
            for r in islemler(mum[d], mum[t], d, t)]


COINLER = "BTC ETH SOL XRP DOGE ADA AVAX LINK LTC TRX NEAR ATOM".split()


def calistir(son):
    y = int(son[:4])
    once = lambda ay: (f"{y - (ay > int(son[5:]))}-{(int(son[5:]) - ay - 1) % 12 + 1:02d}")
    donem = {"1m": list(aylar(once(1), son)), "5m": list(aylar(once(5), son)),
             "1h": list(aylar(f"{y - 4}-01", son)), "1d": list(aylar(f"{y - 5}-06", son))}
    with ProcessPoolExecutor() as h:
        hepsi = [x for l in h.map(coin_testi, COINLER, [donem] * len(COINLER)) for x in l]
    print(f"{'profil':8}{'dilim':6}{'işlem':>7}{'kârlı':>8}{'ort. net R':>12}")
    for p, (dilimler, _) in PROFIL.items():
        for d in dilimler:
            r = [x[2] for x in hepsi if x[:2] == (p, d)]
            if r:
                print(f"{p:8}{d:6}{len(r):>7}{'%' + format(sum(x > 0 for x in r) / len(r) * 100, '.0f'):>8}{sum(r) / len(r):>+12.2f}")
    print("R = işlem başına riske atılan tutar. Eksi ortalama: kural bu dönemde para kaybettirdi.")


def aylar(bas, son):
    y, a = map(int, bas.split("-"))
    while f"{y}-{a:02d}" <= son:
        yield f"{y}-{a:02d}"
        y, a = (y + 1, 1) if a == 12 else (y, a + 1)
