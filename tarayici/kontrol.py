"""Karnedeki bütün sinyalleri borsaların 1 dakikalık mumlarıyla bağımsız olarak denetler.

python -m tarayici.kontrol https://PANEL-ADRESI

dogru : Hedef 1, stoptan önce görüldü
yanlis: stop önce görüldü (aynı mumda ikisi birden de stop) ya da süre zararda doldu
yakin : hedef görülmedi, stop da olmadı; ama fiyat hedefe giden yolun en az yarısını aldı ya da süre kârda doldu
bekliyor: henüz hiçbiri olmadı
"""
import asyncio
import json
import sys
import time
import urllib.request
from collections import Counter

from .karne import AZAMI_MUM
from .motor import Motor
from .sinyal import TF, TF_AD, net_oran

SAYFA = {"okx": 300, "kucoin": 1500, "gate": 1000, "mexc": 500, "binance": 1000, "bybit": 1000}
DILIM = {ad: d for d, ad in TF_AD.items()}


def siniflandir(k, mumlar, simdi):
    """-> (sınıf, hedefe en çok ne kadar yaklaştığı 0-1, R ya da None)"""
    bitis, yol, son = k["acilis_ts"] + AZAMI_MUM * TF[DILIM[k["dilim"]]], 0.0, None
    for ts, _, h, l, c, *_ in mumlar:
        if ts < k["acilis_ts"] or ts + 60_000 > simdi:
            continue
        if ts >= bitis:
            break
        if l <= k["stop"]:
            return "yanlis", yol, net_oran(k["alim"], k["stop"], k["stop"])
        yol, son = max(yol, (h - k["alim"]) / (k["hedef"] - k["alim"])), c
        if h >= k["hedef"]:
            return "dogru", 1.0, net_oran(k["alim"], k["stop"], k["hedef"])
    if son is None:
        return "veri yok", 0.0, None
    r = net_oran(k["alim"], k["stop"], son)
    if simdi >= bitis:
        return ("yakin" if r > 0 or yol >= .5 else "yanlis"), yol, r
    return ("yakin" if yol >= .5 else "bekliyor"), yol, r


async def mumlar_1dk(ex, borsa, sembol, bas, son):
    out, n = {}, SAYFA[borsa]
    while bas < son:
        ham = await ex.fetch_ohlcv(sembol, "1m", since=bas, limit=n)
        out.update({r[0]: r for r in ham if None not in r[:5]})
        bas += n * 60_000
    return [out[t] for t in sorted(out)]


async def denetle(kayitlar, simdi):
    m = Motor()
    ex = {b: m.baglan(b) for b in {k["borsa"] for k in kayitlar}}

    async def tek(k):
        bitis = min(simdi, k["acilis_ts"] + AZAMI_MUM * TF[DILIM[k["dilim"]]])
        try:
            mum = await mumlar_1dk(ex[k["borsa"]], k["borsa"], k["sembol"], k["acilis_ts"] // 60_000 * 60_000, bitis)
        except Exception as e:
            return k | dict(sinif="veri yok", yol=0.0, r2=None, hata=type(e).__name__)
        s, yol, r = siniflandir(k, mum, simdi)
        return k | dict(sinif=s, yol=yol, r2=r)
    try:
        await asyncio.gather(*(e.load_markets() for e in ex.values()))
        return await asyncio.gather(*map(tek, kayitlar))
    finally:
        await asyncio.gather(*(e.close() for e in ex.values()))


def yaz(sonuc):
    ESLES = {"hedef": "dogru", "stop": "yanlis"}
    satir = lambda ad, l: print(f"{ad:12}{len(l):>5} | " + "  ".join(
        f"{s} {Counter(x['sinif'] for x in l)[s]}" for s in ("dogru", "yakin", "yanlis", "bekliyor", "veri yok"))
        + (f" | biten ort. R {sum(b) / len(b):+.2f} (n={len(b)})" if (b := [x["r2"] for x in l if x["sinif"] in ("dogru", "yanlis")]) else ""))
    satir("TOPLAM", sonuc)
    for ad in TF_AD.values():
        if l := [x for x in sonuc if x["dilim"] == ad]:
            satir(ad, l)
    print("karneyle uyuşmayan:", [(x["coin"], x["dilim"], x["sonuc"], x["sinif"]) for x in sonuc
                                  if x["sonuc"] in ESLES and x["sinif"] != "veri yok" and ESLES[x["sonuc"]] != x["sinif"]])
    print("farklı coin:", len({x["coin"] for x in sonuc}))
    for x in sorted(sonuc, key=lambda x: x["acilis_ts"]):
        print(time.strftime("%d.%m %H:%M", time.gmtime(x["acilis_ts"] / 1000 + 3 * 3600)), x["coin"], x["borsa"], x["dilim"],
              f"alım {x['alim']:g} stop {x['stop']:g} hedef {x['hedef']:g} -> {x['sinif']} (yolun %{x['yol'] * 100:.0f}'i)", x.get("hata", ""))


if __name__ == "__main__":
    with urllib.request.urlopen(sys.argv[1].rstrip("/") + "/api/karne?hepsi=1", timeout=30) as f:
        veri = json.load(f)
    print("kayıt başlangıcı (TR):", time.strftime("%d.%m %H:%M", time.gmtime((veri["baslangic"] or 0) / 1000 + 3 * 3600)),
          "| kalıcı disk:", veri["kalici"], "| kayıt:", len(veri["son"]))
    yaz(asyncio.run(denetle(veri["son"], int(time.time() * 1000))))
