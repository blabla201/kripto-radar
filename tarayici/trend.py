"""Trend botu: 1.000 sanal USDT'yi günde bir kez Bitcoin, Ethereum ve nakit arasında böler. Borsaya emir göndermez.

Kural yayımlanmış bir çalışmadan (Zarattini, Pagani, Barbon 2025) alındı ve geçmiş veride ayarları değiştirilmeden sınandı:
docs/trend-arastirmasi.md. 1 Ocak 2027'de sabitlendi; değiştirilirse sonuçlar öncekiyle karşılaştırılamaz.
"""
from .defter import GUN, Defter

COINLER = ("BTC", "ETH")  # her birine paranın en çok yarısı
SURELER = (5, 10, 20, 30, 60, 90, 150, 250, 360)  # gün
GECMIS_GUN = 1000  # 700 gün de aynı sonucu veriyor; pay bırakıldı


def olcu(c, n):
    """(açık mı, izleyen stop). Kapanış son n kapanışın zirvesiyse açılır, kanal ortasını izleyen stopun altında kapanır."""
    acik, stop = False, 0.0
    for i in range(n - 1, len(c)):
        pencere = c[i + 1 - n:i + 1]
        zirve = max(pencere)
        orta = (zirve + min(pencere)) / 2
        if acik:
            if c[i] < stop:
                acik = False
            else:
                stop = max(stop, orta)
        if not acik and c[i] >= zirve:
            acik, stop = True, orta
    return acik, stop


def durum(c):
    """Son kapanışa göre kaç ölçü yukarı ve yarın hangi kapanış bunu değiştirir."""
    o = [(n, *olcu(c, n)) for n in SURELER]
    return dict(yukari=sum(a for _, a, _ in o),
                azalt=max((s for _, a, s in o if a), default=None),
                artir=min((max(c[1 - n:]) for n, a, _ in o if not a), default=None))


def kapanislar(mumlar, gun):
    """Dünkü mumla biten, kesintisiz ve yeterince uzun kapanış dizisi ya da None."""
    if len(mumlar) < 2 * max(SURELER) or mumlar[-1].ts != (gun - 1) * GUN or any(m.v <= 0 or m.c <= 0 for m in mumlar):
        return None
    return [m.c for m in mumlar]


class Trend(Defter):
    AD, EK = "trend", ("yukari INTEGER", "azalt REAL", "artir REAL")

    def guncelle(self, kapanis, fiyat, simdi):
        """kapanis: coin -> dünkü günle biten kapanışlar; fiyat: coin -> güncel fiyat."""
        if not self.bekliyor(simdi // GUN):
            return
        d = {c: durum(kapanis[c]) for c in COINLER}
        with self.db:
            self.uygula({c: x["yukari"] / len(SURELER) / len(COINLER) for c, x in d.items()},
                        {c: (x["yukari"], x["azalt"], x["artir"]) for c, x in d.items()}, fiyat, simdi)

    def rapor(self, fiyat):
        return super().rapor(fiyat) | dict(olcu=len(SURELER))
