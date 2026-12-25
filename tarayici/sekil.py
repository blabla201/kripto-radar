"""Mumlardan destek/direnç ve bilinen grafik şekilleri. Yalnızca bilgi: puanı ve sinyali etkilemez."""
from .sinyal import Gosterge

K = 3  # tepe/dip sayılmak için iki yanda gereken mum


def donusler(m):
    """-> (tepeler, dipler): [(sıra, fiyat)]. Son K mumdaki dönüşler henüz kesinleşmemiştir, sayılmaz."""
    tepe, dip = [], []
    for i in range(K, len(m) - K):
        if m[i].h > max(x.h for x in m[i - K:i]) and m[i].h >= max(x.h for x in m[i + 1:i + K + 1]):
            tepe.append((i, m[i].h))
        if m[i].l < min(x.l for x in m[i - K:i]) and m[i].l <= min(x.l for x in m[i + 1:i + K + 1]):
            dip.append((i, m[i].l))
    return tepe, dip


def destek_direnc(fiyat, atr, tepe, dip):
    """En az iki kez dönülen, fiyata en yakın seviyeler: (seviye, kaç kez) ya da None."""
    grup = []
    for f in sorted(f for _, f in tepe + dip):
        if grup and f - grup[-1][0] <= 0.75 * atr:
            grup[-1].append(f)
        else:
            grup.append([f])
    sev = [(sum(g) / len(g), len(g)) for g in grup if len(g) >= 2]
    return (max((s for s in sev if s[0] < fiyat), default=None), min((s for s in sev if s[0] > fiyat), default=None))


def sekiller(m, atr, tepe, dip):
    """[(ad, yön)] yön: 'yukari', 'asagi', 'notr'."""
    n, c, out = len(m), m[-1].c, []
    t, d = [x for x in tepe if x[0] >= n - 80], [x for x in dip if x[0] >= n - 80]
    yakin = lambda a, b, k=0.6: abs(a - b) <= k * atr
    taze = lambda x: n - 1 - x[0] <= 20
    arasi_max = lambda a, b: max(x.h for x in m[a:b + 1])
    arasi_min = lambda a, b: min(x.l for x in m[a:b + 1])
    if len(d) >= 3 and taze(d[-1]):
        (a, fa), (b, fb), (e, fe) = d[-3:]
        if yakin(fa, fe, 1) and fb < min(fa, fe) - 1.5 * atr and b - a >= 5 and e - b >= 5 and c > arasi_max(b, e):
            out.append(("Ters omuz baş omuz (boyun aşıldı)", "yukari"))
    if len(t) >= 3 and taze(t[-1]):
        (a, fa), (b, fb), (e, fe) = t[-3:]
        if yakin(fa, fe, 1) and fb > max(fa, fe) + 1.5 * atr and b - a >= 5 and e - b >= 5 and c < arasi_min(b, e):
            out.append(("Omuz baş omuz (boyun kırıldı)", "asagi"))
    if not out and len(d) >= 2 and taze(d[-1]):
        (a, fa), (b, fb) = d[-2:]
        if yakin(fa, fb) and b - a >= 8 and arasi_max(a, b) > max(fa, fb) + 2 * atr and c > arasi_max(a, b):
            out.append(("Çift dip (boyun aşıldı)", "yukari"))
    if not out and len(t) >= 2 and taze(t[-1]):
        (a, fa), (b, fb) = t[-2:]
        if yakin(fa, fb) and b - a >= 8 and arasi_min(a, b) < min(fa, fb) - 2 * atr and c < arasi_min(a, b):
            out.append(("Çift tepe (boyun kırıldı)", "asagi"))
    if len(t) >= 3 and len(d) >= 3 and taze(max(t[-1], d[-1])):
        ft, fd = [x[1] for x in t[-3:]], [x[1] for x in d[-3:]]
        dusuyor, yukseliyor = ft[0] > ft[1] > ft[2] and ft[0] - ft[2] > atr, fd[0] < fd[1] < fd[2] and fd[2] - fd[0] > atr
        duz_t, duz_d = max(ft) - min(ft) <= 0.6 * atr, max(fd) - min(fd) <= 0.6 * atr
        if fd[2] < c < ft[2]:
            if duz_t and yukseliyor:
                out.append(("Yükselen üçgen", "yukari"))
            elif duz_d and dusuyor:
                out.append(("Alçalan üçgen", "asagi"))
            elif dusuyor and yukseliyor:
                out.append(("Daralan üçgen", "notr"))
    for uz in range(5, 16):  # bayrak: sert yükseliş, ardından dar ve sığ dinlenme
        if n < uz + 12:
            break
        bay, zirve = m[-uz:], max(x.h for x in m[-uz - 2:-uz])
        taban = min(x.l for x in m[-uz - 10:-uz])
        boy, dal = zirve - taban, max(x.h for x in bay) - min(x.l for x in bay)
        if boy >= 5 * atr and dal <= 0.4 * boy and min(x.l for x in bay) > taban + 0.5 * boy and max(x.h for x in bay) <= zirve + 0.3 * atr:
            out.append(("Boğa bayrağı", "yukari"))
            break
    return out


def oku(m, atr):
    if len(m) < 30 or atr <= 0:
        return None
    tepe, dip = donusler(m)
    destek, direnc = destek_direnc(m[-1].c, atr, tepe, dip)
    return dict(destek=destek, direnc=direnc, sekil=sekiller(m, atr, tepe, dip))


# Geçmişte şekilden 24 mum sonra fiyatın yükselmiş olma oranı (2020-2026, ilk 50 coin). Şekilsiz anlar: SIRADAN.
SIRADAN = {"1h": 48, "4h": 46}
GECMIS_ORAN = {
    "1h": {"Alçalan üçgen": 47, "Boğa bayrağı": 45, "Daralan üçgen": 49, "Yükselen üçgen": 45, "Omuz baş omuz (boyun kırıldı)": 47,
           "Ters omuz baş omuz (boyun aşıldı)": 46, "Çift dip (boyun aşıldı)": 45, "Çift tepe (boyun kırıldı)": 52},
    "4h": {"Alçalan üçgen": 41, "Boğa bayrağı": 47, "Daralan üçgen": 40, "Yükselen üçgen": 44, "Omuz baş omuz (boyun kırıldı)": 48,
           "Ters omuz baş omuz (boyun aşıldı)": 45, "Çift dip (boyun aşıldı)": 45, "Çift tepe (boyun kırıldı)": 46}}


def adx(m, atr, n=14):
    yum = lambda x: Gosterge._yumusat(x, n, 1 / n)
    art = [0.0] + [max(b.h - a.h, 0) if b.h - a.h > a.l - b.l else 0.0 for a, b in zip(m, m[1:])]
    az = [0.0] + [max(a.l - b.l, 0) if a.l - b.l > b.h - a.h else 0.0 for a, b in zip(m, m[1:])]
    p, e = yum(art), yum(az)
    return yum([100 * abs(x - y) / (x + y) if x + y else 0.0 for x, y in zip(p, e)])[-1]


def gostergeler(g):
    """[(ad, değer, yorum, yön)] yön: 1 olumlu, -1 olumsuz, 0 nötr."""
    m, c, e20, e50, rsi = g.m, [x.c for x in g.m], g.e20[-1], g.e50[-1], g.rsi[-1]
    out = []
    ekle = lambda ad, deger, yorum, yon: out.append((ad, deger, yorum, yon))
    if e20 > e50 and c[-1] > e50:
        ekle("Ortalamalar", "EMA 20/50", "yükseliş düzeninde", 1)
    elif e20 < e50 and c[-1] < e50:
        ekle("Ortalamalar", "EMA 20/50", "düşüş düzeninde", -1)
    else:
        ekle("Ortalamalar", "EMA 20/50", "kararsız", 0)
    if rsi >= 70:
        ekle("RSI", f"{rsi:.0f}", "aşırı alım, hızlı yükselmiş", -1)
    elif rsi <= 30:
        ekle("RSI", f"{rsi:.0f}", "aşırı satım, hızlı düşmüş", 0)
    else:
        ekle("RSI", f"{rsi:.0f}", "alıcılar önde" if rsi >= 55 else "satıcılar önde" if rsi <= 45 else "dengeli", (rsi >= 55) - (rsi <= 45))
    macd = [a - b for a, b in zip(g._ema(c, 12), g._ema(c, 26))]
    fark = [a - b for a, b in zip(macd, g._ema(macd, 9))]
    guc = "güçleniyor" if abs(fark[-1]) > abs(fark[-2]) else "zayıflıyor"
    ekle("MACD", "yukarı" if fark[-1] > 0 else "aşağı", f"{'yükseliş' if fark[-1] > 0 else 'düşüş'} ivmesi {guc}", 1 if fark[-1] > 0 else -1)

    def bant(i):
        x = c[i - 19:i + 1]
        o = sum(x) / 20
        return o, (sum((v - o) ** 2 for v in x) / 20) ** .5
    o, s = bant(len(c) - 1)
    gen = sorted(4 * z / y for y, z in (bant(i) for i in range(max(19, len(c) - 100), len(c))))
    if c[-1] > o + 2 * s:
        ekle("Bollinger", "üst bandın üstü", "olağandışı yüksek, geri çekilebilir", -1)
    elif c[-1] < o - 2 * s:
        ekle("Bollinger", "alt bandın altı", "olağandışı düşük", 0)
    elif 4 * s / o <= gen[len(gen) // 10]:
        ekle("Bollinger", "bantlar daraldı", "sert hareket gelebilir, yönü belli değil", 0)
    else:
        ekle("Bollinger", "bandın içi", "ortalamanın üstünde" if c[-1] > o else "ortalamanın altında", 1 if c[-1] > o else -1)
    son = m[-20:]
    top, al = sum(x.v for x in son), sum(x.v for x in son if x.c > x.o)
    pay = 100 * al / top if top else 50
    ekle("Hacim akışı", f"%{pay:.0f} yükselen mumlarda", "alış ağırlıklı" if pay >= 55 else "satış ağırlıklı" if pay <= 45 else "dengeli",
         (pay >= 55) - (pay <= 45))
    a = adx(m, g.atr)
    ekle("ADX", f"{a:.0f}", "belirgin trend var" if a >= 25 else "trend zayıf, yatay seyir" if a < 20 else "trend yeni oluşuyor olabilir", 0)
    return out


def yorumla(g, dilim):
    """Son kapanmış muma göre grafik okuması; yetersiz veride None."""
    if len(g.m) < 55 or g.atr[-1] <= 0:
        return None
    x, gos = oku(g.m[-120:], g.atr[-1]), gostergeler(g)
    iyi, kotu = sum(k[3] > 0 for k in gos), sum(k[3] < 0 for k in gos)
    genel = "olumlu" if iyi - kotu >= 3 else "olumsuz" if kotu - iyi >= 3 else "karışık"
    oran = GECMIS_ORAN.get(dilim, {})
    return dict(genel=genel, iyi=iyi, kotu=kotu, gosterge=[list(k) for k in gos], destek=x["destek"], direnc=x["direnc"],
                sekil=[dict(ad=ad, yon=yon, oran=oran.get(ad), siradan=SIRADAN.get(dilim)) for ad, yon in x["sekil"]])
