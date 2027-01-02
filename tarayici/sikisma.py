"""Sıkışma botu: fiyatı dar aralıkta sıkışan coin artan hacimle yukarı kırılınca alır, yükselen stopla çıkar. Borsaya emir göndermez.

Her gün Binance'te en çok işlem gören 50 coine bakar; Bitcoin ve Ethereum almaz (kullanıcı isteği). Kural docs/fikir-defteri.md içindeki F-14'tür:
geçmiş sınavında 7 elemenin 6'sını geçti, Bitcoin alıp beklemeyi geçemedi. 2 Ocak 2027'de, canlı sonuç görülmeden sabitlendi.
"""
import json
from statistics import fmean, pstdev

from .cuzdan import BASLANGIC
from .defter import GUN, Defter
from .secici import EVREN, SECILMEZ, _ema, evren_sec
from .sinyal import MALIYET

BANT, DAR_GUN, DAR_ORAN, GECERLI = 20, 120, 0.1, 5  # bant genişliği son 120 günün en dar %10'unda; sıkışma 5 gün geçerli
HACIM_KAT, STOP_ATR, RISK, AZAMI_PAY = 1.5, 3, 0.01, 0.2  # işlem başına paranın %1'i riske atılır, en çok %20'si yatırılır
EN_AZ_GUN = 201
GEC = 2 * 3_600_000  # kapanıştan 2 saatten fazla geçtiyse o günün sinyali alınmaz


def atr_dizisi(m):
    onceki = [m[0][4]] + [x[4] for x in m[:-1]]
    return _ema([max(x[2], p) - min(x[3], p) for x, p in zip(m, onceki)], 1 / 14)


def incele(m):
    """Son günlük mumda: (kırılım mı, yarın için sıkışma sürüyor mu, üst bant, hacim katı)."""
    c, n = [x[4] for x in m], len(m)
    genislik, ust = [], 0.0
    for i in range(n - DAR_GUN - GECERLI + 1, n):
        p = c[i + 1 - BANT:i + 1]
        o, s = fmean(p), pstdev(p)
        genislik.append(4 * s / o)
        ust = o + 2 * s
    dar = []
    for i in range(GECERLI):
        p = sorted(genislik[i:i + DAR_GUN])
        yer = DAR_ORAN * (DAR_GUN - 1)
        k = int(yer)
        dar.append(genislik[i + DAR_GUN - 1] <= p[k] + (yer - k) * (p[k + 1] - p[k]))
    kat = m[-1][5] / (fmean(x[5] for x in m[-BANT:]) or 1)
    return any(dar) and c[-1] > ust and kat > HACIM_KAT, any(dar[1:]), ust, kat


def tara(veri, gun):
    """(kırılan coinler: [(coin, ATR)], sıkışan coinler: [(coin, üst banda uzaklık, hacim katı)]); veri yetmezse None."""
    evren = evren_sec(veri, gun)
    if not evren:
        return None
    kirilan, sikisan = [], []
    for c in sorted(evren):
        m = veri[c]
        if c in SECILMEZ or len(m) < EN_AZ_GUN:
            continue
        kirildi, suruyor, ust, kat = incele(m)
        if kirildi:
            kirilan.append((c, atr_dizisi(m)[-1]))
        elif suruyor:
            sikisan.append((c, ust / m[-1][4] - 1, kat))
    return kirilan, sorted(sikisan, key=lambda x: x[1])


class Sikisma(Defter):
    AD, EK = "sikisma", ("stop REAL", "zirve REAL", "giris INTEGER", "islenen INTEGER")  # islenen: günlük mumu henüz işlenmemiş ilk gün

    def __init__(self, db):
        super().__init__(db)
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS sikisma_karar(gun INTEGER PRIMARY KEY, karar TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS sikisma_yaris(id INTEGER PRIMARY KEY CHECK(id=1), trend REAL NOT NULL, secici REAL NOT NULL, btc REAL NOT NULL)")

    def _sat(self, k, f, simdi):
        gelir = k["adet"] * f * (1 - MALIYET)
        self.db.execute("INSERT INTO sikisma_islem(ts,coin,tutar,fiyat,kar) VALUES(?,?,?,?,?)", [simdi, k["coin"], -gelir, f, gelir - k["maliyet"]])
        self.db.execute("DELETE FROM sikisma_coin WHERE coin=?", [k["coin"]])
        self.db.execute("UPDATE sikisma SET nakit = nakit + ?", [gelir])

    def _al(self, coin, atr, fiyat, simdi):
        f, uzaklik, nakit = fiyat[coin], STOP_ATR * atr, self.hesap()["nakit"]
        if not 0 < uzaklik < f:
            return False
        toplam = nakit + sum(k["adet"] * fiyat[k["coin"]] for k in self.coinler().values())
        adet = min(RISK * toplam / uzaklik, AZAMI_PAY * toplam / f, nakit / (f * (1 + MALIYET)))
        if adet * f < 0.01 * toplam:
            return False  # nakit kalmadı
        tutar = adet * f * (1 + MALIYET)
        self.db.execute("INSERT INTO sikisma_coin VALUES(?,?,?,?,?,?,?)", [coin, adet, tutar, f - uzaklik, f, simdi, simdi // GUN])
        self.db.execute("INSERT INTO sikisma_islem(ts,coin,tutar,fiyat,kar) VALUES(?,?,?,?,NULL)", [simdi, coin, tutar, f])
        self.db.execute("UPDATE sikisma SET nakit = nakit - ?", [tutar])
        return True

    def _tasi(self, k, m, f, simdi):
        """Biten günlerin mumlarıyla stopu yükseltir. Canlı denetimin kaçırdığı stop burada yakalanır."""
        gun, stop, zirve = simdi // GUN, k["stop"], k["zirve"]
        for x, atr in zip(m, atr_dizisi(m) if m else ()):
            g = x[0] // GUN
            if g < k["islenen"]:
                continue
            if x[3] <= stop:
                return self._sat(k, min(x[1], stop) if g > k["giris"] // GUN else stop, simdi)
            zirve = max(zirve, x[4])
            stop = max(stop, zirve - STOP_ATR * atr)
        if not m or m[-1][0] != (gun - 1) * GUN:
            return self._sat(k, f, simdi)  # coin artık işlem görmüyor
        self.db.execute("UPDATE sikisma_coin SET stop=?, zirve=?, islenen=? WHERE coin=?", [stop, zirve, gun, k["coin"]])

    def stop_bak(self, fiyat, simdi):
        for k in self.coinler().values():
            if (f := fiyat.get(k["coin"])) and f <= k["stop"]:
                with self.db:
                    self._sat(k, f, simdi)

    def guncelle(self, tarama, veri, fiyat, simdi, trend_toplam, secici_toplam):
        gun, (kirilan, sikisan) = simdi // GUN, tarama
        if not self.bekliyor(gun):
            return
        gec = simdi % GUN > GEC
        with self.db:  # yarım kalırsa hepsi geri alınır, aynı gün yeniden denenir
            self.db.execute("INSERT OR IGNORE INTO sikisma VALUES(1,?,?,?,?)", [BASLANGIC, fiyat["BTC"], simdi, gun])
            self.db.execute("INSERT OR IGNORE INTO sikisma_yaris VALUES(1,?,?,?)", [trend_toplam, secici_toplam, fiyat["BTC"]])
            for k in self.coinler().values():
                self._tasi(k, veri.get(k["coin"]), fiyat[k["coin"]], simdi)
            alinan = [c for c, atr in kirilan if not gec and c not in self.coinler() and self._al(c, atr, fiyat, simdi)]
            karar = dict(evren=EVREN, kirilan=[c for c, _ in kirilan], alinan=alinan, gec=gec, sikisan=[[c, round(u, 4), round(h, 2)] for c, u, h in sikisan])
            self.db.execute("INSERT OR REPLACE INTO sikisma_karar VALUES(?,?)", [gun, json.dumps(karar)])
            self.db.execute("UPDATE sikisma SET gun=?", [gun])

    def rapor(self, fiyat):
        k = self.db.execute("SELECT karar FROM sikisma_karar ORDER BY gun DESC LIMIT 1").fetchone()
        r = super().rapor(fiyat) | dict(karar=json.loads(k["karar"]) if k else None)
        r["coinler"].sort(key=lambda c: c["giris"])
        return r

    def yaris(self, fiyat, trend_toplam, secici_toplam, toplam):
        """Bütün yarışmacılar bu botun başladığı andan ölçülür: o anki 1.000 USDT'nin bugünkü karşılığı."""
        y = self.db.execute("SELECT * FROM sikisma_yaris").fetchone()
        return y and dict(sikisma=toplam, trend=trend_toplam and BASLANGIC * trend_toplam / y["trend"], secici=secici_toplam and BASLANGIC * secici_toplam / y["secici"],
                          btc=fiyat.get("BTC") and BASLANGIC * fiyat["BTC"] * (1 - MALIYET) / (y["btc"] * (1 + MALIYET)))
