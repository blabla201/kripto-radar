"""Sanal botların ortak defteri: 1.000 sanal USDT'yi günde bir kez istenen paylara böler. Borsaya emir göndermez."""
from .cuzdan import BASLANGIC, EN_AZ
from .sinyal import MALIYET, TF

ESIK = 0.2  # pay, hedeften bundan az saptıysa işlem yapılmaz
GUN = TF["1d"]


class Defter:
    AD = ""   # tablo adlarının başı
    EK = ()   # coin tablosunun bota özel sütunları

    def __init__(self, db):
        self.db = db
        with db:
            db.execute(f"CREATE TABLE IF NOT EXISTS {self.AD}(id INTEGER PRIMARY KEY CHECK(id=1), nakit REAL NOT NULL, btc REAL NOT NULL, acilis INTEGER NOT NULL, gun INTEGER NOT NULL)")
            db.execute(f"CREATE TABLE IF NOT EXISTS {self.AD}_coin(coin TEXT PRIMARY KEY, adet REAL NOT NULL, maliyet REAL NOT NULL{''.join(', ' + e for e in self.EK)})")
            db.execute(f"CREATE TABLE IF NOT EXISTS {self.AD}_islem(id INTEGER PRIMARY KEY, ts INTEGER, coin TEXT, tutar REAL, fiyat REAL, kar REAL)")
            db.execute(f"CREATE TABLE IF NOT EXISTS {self.AD}_gun(gun TEXT PRIMARY KEY, toplam REAL NOT NULL, btc REAL NOT NULL)")

    def hesap(self):
        return self.db.execute(f"SELECT * FROM {self.AD}").fetchone()

    def coinler(self):
        return {k["coin"]: dict(k) for k in self.db.execute(f"SELECT * FROM {self.AD}_coin")}

    def bekliyor(self, gun):
        """Bu günün (UTC) kararı henüz verilmedi mi?"""
        h = self.hesap()
        return not h or h["gun"] < gun

    def uygula(self, pay, ek, fiyat, simdi):
        """pay: coin -> toplam paradaki hedef oran; ek: coin -> bota özel sütunlar. Önce satar, sonra alır; payı olmayan coin satılır.

        Çağıran işlemi `with self.db` içine alır: yarım kalırsa hepsi geri alınır ve aynı gün yeniden denenir.
        """
        gun = simdi // GUN
        self.db.execute(f"INSERT OR IGNORE INTO {self.AD} VALUES(1,?,?,?,?)", [BASLANGIC, fiyat["BTC"], simdi, gun])
        nakit, eldeki = self.hesap()["nakit"], self.coinler()
        hepsi = sorted({*pay, *eldeki})
        deger = {c: eldeki[c]["adet"] * fiyat[c] if c in eldeki and eldeki[c]["adet"] else 0.0 for c in hepsi}
        toplam, fark, kat = nakit + sum(deger.values()), {}, None
        for c in hepsi:
            hedef = toplam * pay.get(c, 0.0)
            f = hedef - deger[c]
            fark[c] = f if abs(f) > ESIK * hedef and (abs(f) >= EN_AZ or not hedef and deger[c]) else 0.0
        for c in sorted(hepsi, key=fark.get):
            adet, maliyet = (eldeki[c]["adet"], eldeki[c]["maliyet"]) if c in eldeki else (0.0, 0.0)
            tutar, kar = fark[c], None
            if tutar < 0:
                oran = min(1.0, -tutar / deger[c])
                gelir = adet * oran * fiyat[c] * (1 - MALIYET)
                kar = gelir - maliyet * oran
                adet, maliyet, nakit, tutar = adet * (1 - oran), maliyet * (1 - oran), nakit + gelir, -gelir
            elif tutar > 0:
                if kat is None:  # satışlar bitti: nakit yetmiyorsa bütün alımlar aynı oranda küçülür
                    kat = min(1.0, nakit / (sum(x for x in fark.values() if x > 0) * (1 + MALIYET)))
                tutar = min(tutar * kat * (1 + MALIYET), nakit)
                adet, maliyet, nakit = adet + tutar / (fiyat[c] * (1 + MALIYET)), maliyet + tutar, nakit - tutar
            if tutar:
                self.db.execute(f"INSERT INTO {self.AD}_islem(ts,coin,tutar,fiyat,kar) VALUES(?,?,?,?,?)", [simdi, c, tutar, fiyat[c], kar])
            if c in pay:
                self.db.execute(f"INSERT OR REPLACE INTO {self.AD}_coin VALUES({','.join('?' * (3 + len(self.EK)))})", [c, adet, maliyet, *ek[c]])
            else:
                self.db.execute(f"DELETE FROM {self.AD}_coin WHERE coin=?", [c])
        self.db.execute(f"UPDATE {self.AD} SET nakit=?, gun=?", [nakit, gun])

    def degerler(self, fiyat):
        """(toplam, aynı gün Bitcoin alıp beklemenin değeri); eldeki coinin fiyatı yoksa None."""
        h = self.hesap()
        k = [x for x in self.coinler().values() if x["adet"]]
        if not h or not fiyat.get("BTC") or any(not fiyat.get(x["coin"]) for x in k):
            return None
        btc = BASLANGIC * fiyat["BTC"] * (1 - MALIYET) / (h["btc"] * (1 + MALIYET))
        return h["nakit"] + sum(x["adet"] * fiyat[x["coin"]] * (1 - MALIYET) for x in k), btc

    def gun_yaz(self, fiyat, simdi):
        """Günün (Türkiye saati) son değeri. Fiyat eksikse yazılmaz, grafik yanıltmasın."""
        if d := self.degerler(fiyat):
            with self.db:
                self.db.execute(f"INSERT OR REPLACE INTO {self.AD}_gun VALUES(date(? / 1000 + 10800, 'unixepoch'),?,?)", [simdi, *d])

    def rapor(self, fiyat):
        h, d, coinler = self.hesap(), self.degerler(fiyat), []
        for c, k in sorted(self.coinler().items()):
            deger = k["adet"] * fiyat[c] * (1 - MALIYET) if fiyat.get(c) else None
            coinler.append(k | dict(fiyat=fiyat.get(c), ortalama=k["maliyet"] / k["adet"] if k["adet"] else None, deger=deger,
                                    kar=None if deger is None else deger - k["maliyet"]))
        b = self.db.execute(f"SELECT COUNT(*) n, COUNT(kar) biten, COALESCE(SUM(kar > 0), 0) karli FROM {self.AD}_islem").fetchone()
        return dict(baslangic=BASLANGIC, nakit=h["nakit"] if h else BASLANGIC, toplam=d and d[0], btc=d and d[1], acilis=h and h["acilis"],
                    coinler=coinler, islem=b["n"], biten=b["biten"], karli=b["karli"], sonraki=(h["gun"] + 1) * GUN if h else None,
                    gunler=[dict(g) for g in self.db.execute(f"SELECT * FROM {self.AD}_gun ORDER BY gun DESC LIMIT 400")][::-1],
                    son=[dict(k) for k in self.db.execute(f"SELECT * FROM {self.AD}_islem ORDER BY id DESC LIMIT 30")])
