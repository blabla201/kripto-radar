"""Trend botu: 1.000 sanal USDT'yi günde bir kez Bitcoin, Ethereum ve nakit arasında böler. Borsaya emir göndermez.

Kural yayımlanmış bir çalışmadan (Zarattini, Pagani, Barbon 2025) alındı ve geçmiş veride ayarları değiştirilmeden sınandı:
docs/trend-arastirmasi.md. 1 Ocak 2027'de sabitlendi; değiştirilirse sonuçlar öncekiyle karşılaştırılamaz.
"""
from .cuzdan import BASLANGIC, EN_AZ
from .sinyal import MALIYET, TF

COINLER = ("BTC", "ETH")  # her birine paranın en çok yarısı
SURELER = (5, 10, 20, 30, 60, 90, 150, 250, 360)  # gün
GECMIS_GUN = 1000  # 700 gün de aynı sonucu veriyor; pay bırakıldı
ESIK = 0.2         # pay, hedeften bundan az saptıysa işlem yapılmaz
GUN = TF["1d"]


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


class Trend:
    def __init__(self, db):
        self.db = db
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS trend(id INTEGER PRIMARY KEY CHECK(id=1), nakit REAL NOT NULL, btc REAL NOT NULL, acilis INTEGER NOT NULL, gun INTEGER NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS trend_coin(coin TEXT PRIMARY KEY, adet REAL NOT NULL, maliyet REAL NOT NULL, yukari INTEGER, azalt REAL, artir REAL)")
            db.execute("CREATE TABLE IF NOT EXISTS trend_islem(id INTEGER PRIMARY KEY, ts INTEGER, coin TEXT, tutar REAL, fiyat REAL, kar REAL)")
            db.execute("CREATE TABLE IF NOT EXISTS trend_gun(gun TEXT PRIMARY KEY, toplam REAL NOT NULL, btc REAL NOT NULL)")

    def _hesap(self):
        return self.db.execute("SELECT * FROM trend").fetchone()

    def _coinler(self):
        return {k["coin"]: dict(k) for k in self.db.execute("SELECT * FROM trend_coin")}

    def bekliyor(self, gun):
        """Bu günün (UTC) kararı henüz verilmedi mi?"""
        h = self._hesap()
        return not h or h["gun"] < gun

    def guncelle(self, kapanis, fiyat, simdi):
        """kapanis: coin -> dünkü günle biten kapanışlar; fiyat: coin -> güncel fiyat. Önce satar, sonra alır."""
        gun = simdi // GUN
        if not self.bekliyor(gun):
            return
        with self.db:  # yarım kalırsa hepsi geri alınır, aynı gün yeniden denenir
            self.db.execute("INSERT OR IGNORE INTO trend VALUES(1,?,?,?,?)", [BASLANGIC, fiyat["BTC"], simdi, gun])
            nakit, eldeki = self._hesap()["nakit"], self._coinler()
            deger = {c: eldeki[c]["adet"] * fiyat[c] if c in eldeki else 0.0 for c in COINLER}
            toplam, fark, yeni = nakit + sum(deger.values()), {}, {}
            for c in COINLER:
                yeni[c] = durum(kapanis[c])
                hedef = toplam * yeni[c]["yukari"] / len(SURELER) / len(COINLER)
                f = hedef - deger[c]
                fark[c] = f if abs(f) > ESIK * hedef and (abs(f) >= EN_AZ or not hedef and deger[c]) else 0.0
            kat = None
            for c in sorted(COINLER, key=fark.get):
                adet, maliyet = (eldeki[c]["adet"], eldeki[c]["maliyet"]) if c in eldeki else (0.0, 0.0)
                tutar, kar = fark[c], None
                if tutar < 0:
                    pay = min(1.0, -tutar / deger[c])
                    gelir = adet * pay * fiyat[c] * (1 - MALIYET)
                    kar = gelir - maliyet * pay
                    adet, maliyet, nakit, tutar = adet * (1 - pay), maliyet * (1 - pay), nakit + gelir, -gelir
                elif tutar > 0:
                    if kat is None:  # satışlar bitti: nakit yetmiyorsa bütün alımlar aynı oranda küçülür
                        kat = min(1.0, nakit / (sum(x for x in fark.values() if x > 0) * (1 + MALIYET)))
                    tutar = min(tutar * kat * (1 + MALIYET), nakit)
                    adet, maliyet, nakit = adet + tutar / (fiyat[c] * (1 + MALIYET)), maliyet + tutar, nakit - tutar
                if tutar:
                    self.db.execute("INSERT INTO trend_islem(ts,coin,tutar,fiyat,kar) VALUES(?,?,?,?,?)", [simdi, c, tutar, fiyat[c], kar])
                self.db.execute("INSERT OR REPLACE INTO trend_coin VALUES(?,?,?,?,?,?)", [c, adet, maliyet, yeni[c]["yukari"], yeni[c]["azalt"], yeni[c]["artir"]])
            self.db.execute("UPDATE trend SET nakit=?, gun=?", [nakit, gun])

    def _degerler(self, fiyat):
        """(toplam, aynı gün Bitcoin alıp beklemenin değeri); eldeki coinin fiyatı yoksa None."""
        h = self._hesap()
        k = [x for x in self._coinler().values() if x["adet"]]
        if not h or not fiyat.get("BTC") or any(not fiyat.get(x["coin"]) for x in k):
            return None
        btc = BASLANGIC * fiyat["BTC"] * (1 - MALIYET) / (h["btc"] * (1 + MALIYET))
        return h["nakit"] + sum(x["adet"] * fiyat[x["coin"]] * (1 - MALIYET) for x in k), btc

    def gun_yaz(self, fiyat, simdi):
        """Günün (Türkiye saati) son değeri. Fiyat eksikse yazılmaz, grafik yanıltmasın."""
        if d := self._degerler(fiyat):
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO trend_gun VALUES(date(? / 1000 + 10800, 'unixepoch'),?,?)", [simdi, *d])

    def rapor(self, fiyat):
        h, d = self._hesap(), self._degerler(fiyat)
        coinler, kayit = [], self._coinler()
        for c in (c for c in COINLER if c in kayit):
            k = kayit[c]
            deger = k["adet"] * fiyat[c] * (1 - MALIYET) if fiyat.get(c) else None
            coinler.append(dict(coin=c, yukari=k["yukari"], azalt=k["azalt"], artir=k["artir"], adet=k["adet"], maliyet=k["maliyet"], fiyat=fiyat.get(c),
                                ortalama=k["maliyet"] / k["adet"] if k["adet"] else None, deger=deger, kar=None if deger is None else deger - k["maliyet"]))
        b = self.db.execute("SELECT COUNT(*) n, COUNT(kar) biten, COALESCE(SUM(kar > 0), 0) karli FROM trend_islem").fetchone()
        return dict(baslangic=BASLANGIC, nakit=h["nakit"] if h else BASLANGIC, toplam=d and d[0], btc=d and d[1], acilis=h and h["acilis"],
                    olcu=len(SURELER), coinler=coinler, islem=b["n"], biten=b["biten"], karli=b["karli"], sonraki=(h["gun"] + 1) * GUN if h else None,
                    gunler=[dict(g) for g in self.db.execute("SELECT * FROM trend_gun ORDER BY gun DESC LIMIT 400")][::-1],
                    son=[dict(k) for k in self.db.execute("SELECT * FROM trend_islem ORDER BY id DESC LIMIT 30")])
