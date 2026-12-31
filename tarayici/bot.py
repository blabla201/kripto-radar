"""Sanal bot: kırılımları kendi 1.000 sanal USDT'siyle alır, stop ya da Hedef 1'de satar. Borsaya emir göndermez.

Kurallar 31 Aralık 2026'da, sonuç görülmeden sabitlendi. Değiştirilirse sonuçlar öncekiyle karşılaştırılamaz.
"""
from .cuzdan import BASLANGIC, EN_AZ, EN_AZ_KAYMA, KOMISYON, Red

NO = "bot"  # telefon cüzdanları sha256 özetiyle durur; bu ada hiçbir kodla ulaşılamaz
AZAMI_ACIK = 5
HACIM, BORSA_SAYISI = 20e6, 5
PROFILLER = ("gunici", "swing")  # 1 ve 5 dakikalık sinyallerde maliyet payı fazla büyük
GIDER = KOMISYON + EN_AZ_KAYMA


class Bot:
    def __init__(self, cuzdan):
        self.c, self.db = cuzdan, cuzdan.db
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS bot(id INTEGER PRIMARY KEY CHECK(id=1), btc REAL NOT NULL)")
            self.db.execute("CREATE TABLE IF NOT EXISTS bot_gun(gun TEXT PRIMARY KEY, toplam REAL NOT NULL, btc REAL NOT NULL)")

    def basla(self, btc, simdi):
        """İlk çalışmada cüzdanı açar ve karşılaştırma için Bitcoin fiyatını saklar."""
        with self.db:
            if self.db.execute("INSERT OR IGNORE INTO bot VALUES(1,?)", [btc]).rowcount:
                self.db.execute("INSERT OR IGNORE INTO cuzdan VALUES(?,?,?)", [NO, BASLANGIC, simdi])

    def basladi(self):
        return self.db.execute("SELECT 1 FROM bot").fetchone() is not None

    def al(self, adaylar, fiyat_al, simdi):
        """adaylar: [(satır, sembol, sinyal zamanı)]. Her işleme toplam paranın beşte biri."""
        for s, sembol, sinyal_ts in sorted(adaylar, key=lambda x: (-x[0]["puan"], -x[0]["hacim"])):
            r = self.c.durum(NO, fiyat_al)
            tutar = min(r["toplam"] / AZAMI_ACIK, r["nakit"])
            if len(r["acik"]) >= AZAMI_ACIK or tutar < EN_AZ:
                return
            if any(k["coin"] == s["coin"] for k in r["acik"]):
                continue
            # Aynı sinyal, satıştan sonra yeniden alınmasın.
            if self.db.execute("SELECT 1 FROM sanal WHERE cuzdan=? AND coin=? AND acilis_ts>=?", [NO, s["coin"], sinyal_ts]).fetchone():
                continue
            v = s["seviye"]
            try:
                self.c.ac(NO, tutar, simdi, s["coin"], s["borsa"], sembol, s["dilim"], s["fiyat"], v["stop"], v["hedef1"], s["kayma"])
            except Red:
                continue

    def _btc_degeri(self, btc):
        ilk = self.db.execute("SELECT btc FROM bot").fetchone()["btc"]
        return BASLANGIC * btc * (1 - GIDER) / (ilk * (1 + GIDER))

    def gun_yaz(self, btc, fiyat_al, simdi):
        """Günün (Türkiye saati) son değeri. Fiyatı eksik işlem varsa yazılmaz, grafik yanıltmasın."""
        r = self.c.durum(NO, fiyat_al)
        if any(k["fiyat"] is None for k in r["acik"]):
            return
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO bot_gun VALUES(date(? / 1000 + 10800, 'unixepoch'),?,?)", [simdi, r["toplam"], self._btc_degeri(btc)])

    def rapor(self, btc, fiyat_al):
        basladi = self.basladi()
        w = self.db.execute("SELECT acilis_ts FROM cuzdan WHERE id=?", [NO]).fetchone()
        gunler = [dict(g) for g in self.db.execute("SELECT * FROM bot_gun ORDER BY gun DESC LIMIT 400")][::-1]
        return self.c.durum(NO, fiyat_al) | dict(acilis=w and w["acilis_ts"], gunler=gunler, azami=AZAMI_ACIK,
                                                btc=self._btc_degeri(btc) if basladi and btc else None)
