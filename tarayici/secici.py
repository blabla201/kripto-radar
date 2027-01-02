"""Seçici bot: her gün Binance'te en çok işlem gören 50 coini öğrenilmiş bir modelle sıralar, 5'ini tutar. Borsaya emir göndermez.

Bitcoin ve Ethereum'u seçemez (kullanıcı isteği). Geçmiş sınavını GEÇEMEDİ (2024-2026: +%3); trend botuyla canlı yarışsın diye eklendi:
docs/ogrenen-model-arastirmasi.md. Kurallar ve model 2 Ocak 2027'de, canlı sonuç görülmeden sabitlendi.
Model LightGBM ile eğitildi (docs/arastirma/son.py), secici_model.json içindeki ağaçlar burada kitaplıksız hesaplanır.
"""
import json
import math
from pathlib import Path
from statistics import fmean, median, pstdev, pvariance

from .cuzdan import BASLANGIC
from .defter import GUN, Defter
from .sinyal import MALIYET
from .trend import GECMIS_GUN, SURELER, durum

EVREN, TUTULAN, KALMA_SIRASI = 50, 5, 15  # eldeki coin ilk 15'te kaldıkça satılmaz
ADAY = 120        # günlük geçmişi çekilen coin sayısı; evren bunlardan 30 günlük hacme göre seçilir
SECILMEZ = ("BTC", "ETH")
# Eğitim evreninde olmayanlar: sabit, altına bağlı, kopya tokenlar
HARIC = set("USDC BUSD TUSD USDP PAX USDS FDUSD DAI SUSD USTC UST USDSB EUR GBP AUD TRY BRL RUB BKRW BIDR IDRT NGN UAH ZAR AEUR EURI USD1 USDE XUSD BFUSD "
            "RLUSD PAXG XAUT PYUSD U WBTC WBETH BNSOL BETH STETH WSTETH CBBTC TUSDB USDQ LDUSDC FRAX MUSD".split())
MODEL = json.loads((Path(__file__).parent / "secici_model.json").read_text())


def _ema(x, k):
    out, s = [], x[0]
    for v in x:
        s += k * (v - s)
        out.append(s)
    return out


def ozellikler(m, btc):
    """m: [(ts, açılış, yüksek, düşük, kapanış, USDT hacmi)]; btc: ts -> Bitcoin'in günlük log getirisi. Son mum için değerler, yetersizse None."""
    o, h, l, c, q = (list(x) for x in list(zip(*m))[1:])
    n, s = len(c), c[-1]
    lc = [math.log(x) for x in c]
    r = [0.0] + [b - a for a, b in zip(lc, lc[1:])]
    son = lambda x, k: x[-k:] if n >= k else None
    f = {}
    for k in (1, 3, 7, 14, 30, 60, 90):
        f[f"get{k}"] = lc[-1] - lc[-1 - k] if n > k else None
    for k in (20, 55, 100):
        f[f"zirve{k}"] = s / max(h[-k:]) - 1 if n >= k else None
        f[f"dip{k}"] = s / min(l[-k:]) - 1 if n >= k else None
    for k in (5, 10, 20, 50, 100, 200):
        f[f"ort{k}"] = s / fmean(c[-k:]) - 1 if n >= k else None
    d = [0.0] + [b - a for a, b in zip(c, c[1:])]
    art, az = _ema([max(x, 0) for x in d], 1 / 14)[-1], _ema([max(-x, 0) for x in d], 1 / 14)[-1]
    f["rsi14"] = art / (art + az) if art + az > 0 else 0.0
    macd = [a - b for a, b in zip(_ema(c, 2 / 13), _ema(c, 2 / 27))]
    f["macd"], f["macdh"] = macd[-1] / s, (macd[-1] - _ema(macd, 2 / 10)[-1]) / s
    sapma = pstdev(c[-20:]) if n >= 20 else 0
    f["boll"] = (s - fmean(c[-20:])) / sapma if sapma else None
    onceki = [c[0]] + c[:-1]
    f["atr"] = _ema([max(a, p) - min(b, p) for a, b, p in zip(h, l, onceki)], 1 / 14)[-1] / s
    for k in (7, 30, 90):
        f[f"oyn{k}"] = pstdev(r[-k:]) if n >= k else None
    bol = lambda a, b: a / b if b else None
    f["hac5"] = bol(fmean(q[-5:]), fmean(q[-20:])) if n >= 20 else None
    f["hac20"] = bol(fmean(q[-20:]), fmean(q[-60:])) if n >= 60 else None
    f["hacim"] = math.log(median(q[-30:]) + 1) if n >= 30 else None
    f["hac1"] = bol(q[-1], fmean(q[-20:])) if n >= 20 else None
    f["enb7"], f["enk7"] = (max(r[-7:]), min(r[-7:])) if n >= 7 else (None, None)
    f["likid"] = fmean(abs(a) / max(b, 1) for a, b in zip(r[-30:], q[-30:])) if n >= 30 else None
    f["akis"] = sum((2 * a - b - e) / (b - e if b > e else 1) * v for a, b, e, v in zip(c[-20:], h[-20:], l[-20:], q[-20:])) / max(sum(q[-20:]), 1) if n >= 20 else None
    f["beta"] = f["ozoyn"] = None
    if n >= 60:
        x, y = r[-60:], [btc.get(t[0], 0.0) for t in m[-60:]]
        ox, oy = fmean(x), fmean(y)
        vy = pvariance(y)
        f["beta"] = (fmean(a * b for a, b in zip(x, y)) - ox * oy) / (vy if vy > 0 else 1)
        f["ozoyn"] = math.sqrt(max(pvariance(x) - f["beta"] ** 2 * vy, 0))
    f["yas"] = math.log1p(n - 1)
    return f


def siraya_cevir(tablo, adlar):
    """Her özelliği evren içindeki sırasına (-0,5 .. 0,5) çevirir; eksik değer 0."""
    out = {c: [0.0] * len(adlar) for c in tablo}
    for j, ad in enumerate(adlar):
        var = sorted((c for c in tablo if tablo[c][ad] is not None), key=lambda c: tablo[c][ad])
        if len(var) >= 5:
            for i, c in enumerate(var):
                out[c][j] = (i + 0.5) / len(var) - 0.5
    return out


def puan(x):
    toplam = 0.0
    for agac in MODEL["agac"]:
        d = agac[0]
        while len(d) > 1:
            d = agac[d[2] if x[d[0]] <= d[1] else d[3]]
        toplam += d[0]
    return toplam


def sirala(veri, gun):
    """veri: coin -> dünkü günle biten günlük mumlar. Puana göre [(coin, puan, 30 günlük getiri, günlük oynaklık)]; veri yetmezse None."""
    uygun = {c: m for c, m in veri.items() if c not in HARIC and len(m) > 30 and m[-1][0] == (gun - 1) * GUN and m[-30][0] == (gun - 30) * GUN}
    if "BTC" not in uygun or len(uygun) < EVREN:
        return None
    evren = sorted(uygun, key=lambda c: (median(m[5] for m in uygun[c][-30:]), c), reverse=True)[:EVREN]
    b = uygun["BTC"]
    btc = {y[0]: math.log(y[4] / x[4]) for x, y in zip(b, b[1:])}
    tablo = {c: ozellikler(uygun[c], btc) for c in evren}
    x = siraya_cevir(tablo, MODEL["ozellik"])
    return sorted(((c, puan(x[c]), math.exp(tablo[c]["get30"]) - 1, tablo[c]["oyn30"]) for c in evren if c not in SECILMEZ), key=lambda s: (-s[1], s[0]))


class Secici(Defter):
    AD, EK = "secici", ("sira INTEGER",)

    def __init__(self, db):
        super().__init__(db)
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS secici_karar(gun INTEGER PRIMARY KEY, yukari INTEGER NOT NULL, sira TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS secici_yaris(id INTEGER PRIMARY KEY CHECK(id=1), trend REAL NOT NULL, btc REAL NOT NULL)")

    def guncelle(self, sirali, btc_kapanis, fiyat, simdi, trend_toplam):
        """Yatırılan oran, Bitcoin'in trend ölçüsüdür: piyasa zayıfsa paranın çoğu nakitte kalır."""
        if not self.bekliyor(simdi // GUN):
            return
        yukari, sira = durum(btc_kapanis[-GECMIS_GUN:])["yukari"], [s[0] for s in sirali]
        eldeki = self.coinler()
        kalan = [c for c in sira[:KALMA_SIRASI] if c in eldeki][:TUTULAN]
        secilen = kalan + [c for c in sira if c not in kalan][:TUTULAN - len(kalan)]
        with self.db:
            self.uygula({c: yukari / len(SURELER) / TUTULAN for c in secilen}, {c: (sira.index(c) + 1,) for c in secilen}, fiyat, simdi)
            self.db.execute("INSERT OR REPLACE INTO secici_karar VALUES(?,?,?)", [simdi // GUN, yukari, json.dumps([[s[0], *(round(x, 4) for x in s[1:])] for s in sirali])])
            self.db.execute("INSERT OR IGNORE INTO secici_yaris VALUES(1,?,?)", [trend_toplam, fiyat["BTC"]])

    def rapor(self, fiyat, trend_toplam):
        r, k, y = super().rapor(fiyat), self.db.execute("SELECT * FROM secici_karar ORDER BY gun DESC LIMIT 1").fetchone(), self.db.execute("SELECT * FROM secici_yaris").fetchone()
        r["coinler"].sort(key=lambda c: c["sira"])
        # Üçü de seçicinin başladığı andan ölçülür; sonuç, o anki 1.000 USDT'nin bugünkü karşılığıdır.
        yaris = y and dict(secici=r["toplam"], trend=trend_toplam and BASLANGIC * trend_toplam / y["trend"],
                           btc=fiyat.get("BTC") and BASLANGIC * fiyat["BTC"] * (1 - MALIYET) / (y["btc"] * (1 + MALIYET)))
        return r | dict(olcu=len(SURELER), yukari=k and k["yukari"], evren=EVREN, yaris=yaris,
                        sira=[dict(coin=c, getiri=g, oynaklik=o) for c, _, g, o in json.loads(k["sira"])[:10]] if k else [])
