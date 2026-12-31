"""Sanal cüzdan: kullanıcının kendi seçimlerini parasız dener. Borsaya emir göndermez, hesap bağlamaz.

Her telefon kendi ürettiği gizli kodla tanınır; veritabanında kodun yalnız özeti durur.
"""
import hashlib
import re

from .sinyal import TF, duzenle

BASLANGIC = 1000.0
KOMISYON, EN_AZ_KAYMA = 0.001, 0.0005  # her yönde
EN_AZ, AZAMI_ACIK, AZAMI_ISLEM, AZAMI_CUZDAN = 10, 20, 2000, 500


class Red(Exception):
    """Kullanıcıya gösterilecek ret nedeni."""


def anahtar(kod):
    if not re.fullmatch(r"[0-9a-f]{32}", kod or ""):
        raise Red("Cüzdan kodu geçersiz.")
    return hashlib.sha256(kod.encode()).hexdigest()


class Cuzdan:
    def __init__(self, db):
        self.db = db
        with db:
            db.execute("CREATE TABLE IF NOT EXISTS cuzdan(id TEXT PRIMARY KEY, nakit REAL NOT NULL, acilis_ts INTEGER)")
            db.execute("""CREATE TABLE IF NOT EXISTS sanal(
                id INTEGER PRIMARY KEY, cuzdan TEXT NOT NULL, coin TEXT, borsa TEXT, sembol TEXT, dilim TEXT, tutar REAL, adet REAL,
                gider REAL, alim REAL, stop REAL, hedef REAL, acilis_ts INTEGER, kontrol INTEGER,
                sonuc TEXT, kapanis_ts INTEGER, cikis REAL, gelir REAL)""")
            db.execute("CREATE INDEX IF NOT EXISTS sanal_cuzdan ON sanal(cuzdan)")

    def _say(self, kosul, *a):
        return self.db.execute(f"SELECT COUNT(*) FROM sanal WHERE {kosul}", a).fetchone()[0]

    def al(self, kod, tutar, simdi, coin, borsa, sembol, dilim, fiyat, stop, hedef, kayma=None):
        c = anahtar(kod)
        if isinstance(tutar, bool) or not isinstance(tutar, (int, float)) or not EN_AZ <= tutar <= 1e9:
            raise Red(f"Tutar en az {EN_AZ} USDT olmalı.")
        w = self.db.execute("SELECT nakit FROM cuzdan WHERE id=?", [c]).fetchone()
        if not w and self.db.execute("SELECT COUNT(*) FROM cuzdan").fetchone()[0] >= AZAMI_CUZDAN:
            raise Red("Yeni cüzdan açılamıyor, sınır doldu.")
        if tutar > (w["nakit"] if w else BASLANGIC) + 1e-9:
            raise Red("Sanal nakit yetmiyor.")
        if self._say("cuzdan=? AND sonuc IS NULL", c) >= AZAMI_ACIK or self._say("cuzdan=?", c) >= AZAMI_ISLEM:
            raise Red(f"En çok {AZAMI_ACIK} açık işlem olabilir.")
        self.ac(c, tutar, simdi, coin, borsa, sembol, dilim, fiyat, stop, hedef, kayma)

    def ac(self, c, tutar, simdi, coin, borsa, sembol, dilim, fiyat, stop, hedef, kayma=None):
        """c: cüzdanın veritabanındaki kimliği. Tutar ve sayı sınırlarını çağıran denetler."""
        if not stop < fiyat < hedef:
            raise Red("Fiyat stop ile hedef arasında değil, plan geçersiz.")
        if self._say("cuzdan=? AND borsa=? AND sembol=? AND sonuc IS NULL", c, borsa, sembol):
            raise Red(f"{coin} zaten cüzdanınızda.")
        gider = KOMISYON + max(EN_AZ_KAYMA, kayma or 0)
        dk = TF["1m"]
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO cuzdan VALUES(?,?,?)", [c, BASLANGIC, simdi])
            self.db.execute("UPDATE cuzdan SET nakit=nakit-? WHERE id=?", [tutar, c])
            self.db.execute("INSERT INTO sanal(cuzdan,coin,borsa,sembol,dilim,tutar,adet,gider,alim,stop,hedef,acilis_ts,kontrol) "
                            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            [c, coin, borsa, sembol, dilim, tutar, tutar / (fiyat * (1 + gider)), gider, fiyat, stop, hedef, simdi, -(-simdi // dk) * dk])

    def bul(self, kod, no):
        k = self.db.execute("SELECT * FROM sanal WHERE id=? AND cuzdan=? AND sonuc IS NULL", [no, anahtar(kod)]).fetchone()
        if not k:
            raise Red("Bu işlem açık değil.")
        return dict(k)

    def kapat(self, k, sonuc, cikis, ts):
        gelir = k["adet"] * cikis * (1 - k["gider"])
        with self.db:
            c = self.db.execute("UPDATE sanal SET sonuc=?, cikis=?, kapanis_ts=?, kontrol=?, gelir=? WHERE id=? AND sonuc IS NULL",
                                [sonuc, cikis, ts, ts, gelir, k["id"]])
            if c.rowcount:  # araya elle satış girdiyse para iki kez eklenmesin
                self.db.execute("UPDATE cuzdan SET nakit=nakit+? WHERE id=?", [gelir, k["cuzdan"]])

    def sifirla(self, kod):
        c = anahtar(kod)
        with self.db:
            self.db.execute("DELETE FROM sanal WHERE cuzdan=?", [c])
            self.db.execute("DELETE FROM cuzdan WHERE id=?", [c])

    def acik(self):
        return [dict(r) for r in self.db.execute("SELECT * FROM sanal WHERE sonuc IS NULL ORDER BY kontrol")]

    def isle(self, k, ham, dilim, simdi):
        """Karne ile aynı kurallar, süre sınırı yok: aynı mumda ikisi de görülürse stop sayılır."""
        mumlar, adim, kontrol = duzenle(ham, dilim, simdi), TF[dilim], k["kontrol"]
        if not mumlar or mumlar[0].ts > kontrol:
            return
        for m in mumlar:
            if m.ts + adim <= kontrol or m.ts < k["acilis_ts"]:
                continue
            kontrol = m.ts + adim
            if m.l <= k["stop"]:
                return self.kapat(k, "stop", min(m.o, k["stop"]), kontrol)
            if m.h >= k["hedef"]:
                return self.kapat(k, "hedef", k["hedef"], kontrol)
        with self.db:
            self.db.execute("UPDATE sanal SET kontrol=? WHERE id=? AND sonuc IS NULL", [kontrol, k["id"]])

    def rapor(self, kod, fiyat_al, n=50):
        """fiyat_al(borsa, sembol) -> güncel fiyat ya da None"""
        return self.durum(anahtar(kod), fiyat_al, n)

    def durum(self, c, fiyat_al, n=50):
        w = self.db.execute("SELECT * FROM cuzdan WHERE id=?", [c]).fetchone()
        nakit, acik = w["nakit"] if w else BASLANGIC, []
        for k in self.db.execute("SELECT * FROM sanal WHERE cuzdan=? AND sonuc IS NULL ORDER BY id DESC", [c]):
            f = fiyat_al(k["borsa"], k["sembol"])
            deger = None if f is None else k["adet"] * f * (1 - k["gider"])
            acik.append({a: k[a] for a in ("id", "coin", "borsa", "dilim", "tutar", "alim", "stop", "hedef", "acilis_ts")}
                        | dict(fiyat=f, kar=None if deger is None else deger - k["tutar"]))
        son = [{a: k[a] for a in ("id", "coin", "borsa", "dilim", "tutar", "alim", "cikis", "sonuc", "acilis_ts", "kapanis_ts")} | {"kar": k["gelir"] - k["tutar"]}
               for k in self.db.execute("SELECT * FROM sanal WHERE cuzdan=? AND sonuc IS NOT NULL ORDER BY kapanis_ts DESC, id DESC LIMIT ?", [c, n])]
        b = self.db.execute("SELECT COUNT(*) biten, COALESCE(SUM(gelir > tutar), 0) karli FROM sanal WHERE cuzdan=? AND sonuc IS NOT NULL", [c]).fetchone()
        # Fiyatı alınamayan işlem alış tutarıyla sayılır.
        toplam = nakit + sum(k["tutar"] + (k["kar"] or 0) for k in acik)
        return dict(baslangic=BASLANGIC, nakit=nakit, toplam=toplam, acik=acik, son=son, biten=b["biten"], karli=b["karli"])
