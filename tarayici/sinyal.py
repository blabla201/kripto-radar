"""Mumlardan alım, stop ve hedef seviyeleri. Ağ ve saat bilmez."""
from dataclasses import dataclass
from typing import NamedTuple

MIN = 60_000
TF = {"1m": MIN, "5m": 5 * MIN, "15m": 15 * MIN, "1h": 60 * MIN, "4h": 240 * MIN, "1d": 1440 * MIN}
TF_AD = {"1m": "1 dk", "5m": "5 dk", "15m": "15 dk", "1h": "1 saat", "4h": "4 saat", "1d": "günlük"}
# profil: (sinyal aranan dilimler, trend süzgeci dilimi)
PROFIL = {"scalp": (("1m", "5m"), "15m"), "gunici": (("15m", "1h"), "4h"), "swing": (("4h", "1d"), "1d")}
GEREKLI = 55        # EMA50 için en az mum
MALIYET = 0.0015    # her yönde: %0,1 komisyon + %0,05 kayma
HEDEF1, HEDEF2, MIN_ORAN = 2.0, 3.0, 1.2
AZAMI_STOP = 0.15   # stop alımdan bundan uzaksa plan gösterilmez


class Mum(NamedTuple):
    ts: int
    o: float
    h: float
    l: float
    c: float
    v: float


@dataclass(frozen=True)
class Seviye:
    alim: float
    stop: float
    hedef1: float
    hedef2: float
    oran: float  # hedef 1'de, maliyetlerden sonra kazanç/risk
    neden: str


def duzenle(ham, dilim, simdi):
    """Kapanmamış mumu atar; işlem olmadığı için borsanın atladığı mumları düz doldurur."""
    adim, out = TF[dilim], []
    for r in sorted({r[0]: r for r in ham}.values()):
        if r[0] + adim > simdi or None in r[:5]:
            continue
        while out and out[-1].ts + adim < r[0]:
            c = out[-1].c
            out.append(Mum(out[-1].ts + adim, c, c, c, c, 0.0))
        out.append(Mum(r[0], *map(float, r[1:5]), float(r[5] or 0)))
    return out


def birlestir(mumlar, dilim, kaynak):
    """Küçük mumlardan büyük mum; eksik parçalı grup kullanılmaz."""
    adim, n, grup = TF[dilim], TF[dilim] // TF[kaynak], {}
    for m in mumlar:
        grup.setdefault(m.ts // adim * adim, []).append(m)
    return [Mum(ts, g[0].o, max(x.h for x in g), min(x.l for x in g), g[-1].c, sum(x.v for x in g))
            for ts, g in sorted(grup.items()) if len(g) == n]


class Gosterge:
    def __init__(self, m):
        self.m = m
        c = [x.c for x in m]
        self.e20, self.e50 = self._ema(c, 20), self._ema(c, 50)
        tr = [m[0].h - m[0].l] + [max(b.h, a.c) - min(b.l, a.c) for a, b in zip(m, m[1:])]
        self.atr = self._wilder(tr, 14)
        fark = [0.0] + [b - a for a, b in zip(c, c[1:])]
        art, az = self._wilder([max(f, 0) for f in fark], 14), self._wilder([max(-f, 0) for f in fark], 14)
        self.rsi = [100 * a / (a + z) if a + z else 50.0 for a, z in zip(art, az)]

    @staticmethod
    def _yumusat(x, n, k):
        out, t = [], 0.0
        for i, v in enumerate(x):
            t += v
            out.append(t / (i + 1) if i < n else out[-1] + k * (v - out[-1]))
        return out

    def _ema(self, x, n):
        return self._yumusat(x, n, 2 / (n + 1))

    def _wilder(self, x, n):
        return self._yumusat(x, n, 1 / n)

    def kisalt(self):
        """Trend süzgecine yeten son mumlar; binlerce coinde bellek için."""
        k = object.__new__(Gosterge)
        for ad, x in vars(self).items():
            setattr(k, ad, x[-GEREKLI:])
        return k

    def yukselis(self, i=-1):
        return len(self.m) >= GEREKLI and self.e20[i] > self.e50[i] and self.m[i].c > self.e50[i]


def seviye(g, i):
    """i. mumun kapanışında oluşan alım fırsatı ya da None."""
    if i < GEREKLI - 1:
        return None
    m, a, son = g.m, g.atr[i], g.m[i]
    if a <= 0 or g.e20[i] <= g.e50[i] or son.c <= son.o:
        return None
    onceki = m[i - 20:i]
    zirve, hacim = max(x.h for x in onceki), sum(x.v for x in onceki) / 20
    if sum(x.v == 0 for x in onceki) > 4:
        return None  # işlem görmeyen piyasa
    if not (m[i - 1].c <= zirve < son.c and son.v >= 1.5 * hacim and son.c - g.e20[i] <= 3 * a):
        return None
    neden = f"önceki 20 mumun zirvesi aşıldı, hacim ortalamanın {son.v / hacim:.1f}".replace(".", ",") + " katı"
    s = _plan(son.c, g, i, neden)
    return s if s and s.oran >= MIN_ORAN else None


def _plan(alim, g, i, neden):
    a = g.atr[i]
    dip = min(x.l for x in g.m[i - 9:i + 1]) - 0.2 * a
    risk = min(max(alim - dip, a), 3 * a)
    if risk > AZAMI_STOP * alim:
        return None
    h1 = alim + HEDEF1 * risk
    return Seviye(alim, alim - risk, h1, alim + HEDEF2 * risk, net_oran(alim, alim - risk, h1), neden)


def net_oran(alim, stop, hedef):
    giris = alim * (1 + MALIYET)
    return (hedef * (1 - MALIYET) - giris) / (giris - stop * (1 - MALIYET))


# Kasım 2026'ya kadar (işlem sayısı, ortalama net R). 1 dk - 1 saat: `python -m tarayici test`, 12 büyük coin.
# 4 saat ve günlük: 2024'ten beri, her gün en hacimli 50 coin, kaldırılanlar dahil (docs/kural-arastirmasi.md).
GECMIS = {"1m": (55, -0.30), "5m": (1055, -0.23), "15m": (482, -0.16), "1h": (2385, -0.04), "4h": (2074, -0.10), "1d": (75, 0.32)}


@dataclass(frozen=True)
class Aday:
    puan: int
    durum: str          # "guclu", "kirilim", "takip", "uygun_degil"
    puanlar: tuple      # (ad, alınan, en fazla)
    seviye: Seviye | None
    tetik: bool         # True: alım koşulu oluştu; False: seviye koşullu plan


def _oranla(x, alt, ust):
    return min(1.0, max(0.0, (x - alt) / (ust - alt)))


def degerlendir(g, tg, i=-1):
    """Puan, sayılan koşulların toplamıdır; kazanma olasılığı DEĞİLDİR."""
    i = i % len(g.m) if g.m else -1
    if i < GEREKLI - 1 or len(tg.m) < GEREKLI or g.atr[i] <= 0:
        return None
    m, a, son = g.m, g.atr[i], g.m[i]
    onceki = m[i - 20:i]
    if sum(x.v == 0 for x in onceki) > 4:
        return None
    zirve, hacim = max(x.h for x in onceki), sum(x.v for x in onceki) / 20
    ust_trend = tg.yukselis()
    s = seviye(g, i) if ust_trend else None
    tetik = s is not None
    if not tetik:
        s = _plan(max(zirve, son.c), g, i, "bu seviyenin üstünde, hacimli bir kapanış gerekiyor")
    uzaklik = (zirve - son.c) / a
    rsi = g.rsi[i]
    p = (("Büyük resim trendi", 15 * (tg.e20[-1] > tg.e50[-1]) + 10 * (tg.m[-1].c > tg.e50[-1]), 25),
         ("Kısa vadeli trend", 8 * (g.e20[i] > g.e50[i]) + 7 * (son.c > g.e20[i]), 15),
         ("Zirveye yakınlık", round(15 * (1 - _oranla(uzaklik, 0, 3))), 15),
         ("Hacim", round(15 * _oranla(sum(x.v for x in m[i - 2:i + 1]) / 3 / hacim, 0.5, 1.5)), 15),
         ("RSI dengesi", 10 if 50 <= rsi <= 65 else 5 if 45 <= rsi <= 70 else 0, 10),
         ("Kazanç/risk", round(10 * _oranla(s.oran if s else 0, 0.6, 1.4)), 10),
         ("Alım koşulu oluştu", 10 * tetik, 10))
    puan = sum(x[1] for x in p)
    uygun = ust_trend and s is not None and s.oran >= MIN_ORAN
    if tetik and puan >= 70:
        durum = "guclu"
    elif uygun and not tetik and 0 <= uzaklik <= 1 and puan >= 65:
        durum = "kirilim"
    elif uygun and puan >= 50:
        durum = "takip"
    else:
        durum, s = "uygun_degil", None
    return Aday(puan, durum, p, s, tetik)
