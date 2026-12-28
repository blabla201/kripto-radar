"""Sinyal karnesi: her kırılım sinyalinin hedefe mi stopa mı gittiğini kaydeder. Emir göndermez."""
import sqlite3
from pathlib import Path

from .sinyal import GECMIS, PROFIL, TF, TF_AD, duzenle, net_oran

AZAMI_MUM = 48  # geçmiş testiyle aynı
_SUTUN = "coin borsa sembol profil dilim sinyal_ts acilis_ts alim stop hedef puan".split()


def dilim_sec(bosluk):
    """Son kontrolden beri geçen süreyi 300 mumla kapsayan en ince dilim."""
    return next((d for d in ("1m", "5m", "1h") if bosluk < 280 * TF[d]), None)


class Karne:
    def __init__(self, yol, kalici=False):
        self.kalici = kalici
        if str(yol) != ":memory:":
            Path(yol).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(yol)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""CREATE TABLE IF NOT EXISTS sinyal(
            id INTEGER PRIMARY KEY, coin TEXT, borsa TEXT, sembol TEXT, profil TEXT, dilim TEXT,
            sinyal_ts INTEGER, acilis_ts INTEGER, alim REAL, stop REAL, hedef REAL, puan INTEGER,
            kontrol INTEGER, sonuc TEXT, kapanis_ts INTEGER, cikis REAL, r REAL,
            UNIQUE(borsa, sembol, dilim, sinyal_ts))""")
        # Aynı coin ve dilimde aynı anda tek açık kayıt.
        self.db.execute("CREATE UNIQUE INDEX IF NOT EXISTS tek_acik ON sinyal(borsa, sembol, dilim) WHERE sonuc IS NULL")
        self.db.commit()

    def ekle(self, **k):
        dk = TF["1m"]
        kontrol = -(-k["acilis_ts"] // dk) * dk  # alımdan sonraki ilk tam dakika
        with self.db:
            c = self.db.execute(f"INSERT OR IGNORE INTO sinyal({','.join(_SUTUN)},kontrol) VALUES({','.join('?' * 12)})",
                                [*(k[s] for s in _SUTUN), kontrol])
        return c.rowcount == 1

    def acik(self):
        return [dict(r) for r in self.db.execute("SELECT * FROM sinyal WHERE sonuc IS NULL ORDER BY kontrol")]

    def son(self, n=50):
        return [dict(r) for r in self.db.execute(
            "SELECT * FROM sinyal WHERE sonuc IS NOT 'belirsiz' ORDER BY COALESCE(kapanis_ts, acilis_ts) DESC LIMIT ?", [n])]

    def isle(self, k, ham, dilim, simdi):
        """Kapanmış yeni mumlarla kaydı ilerletir. Aynı mumda ikisi de görülürse stop sayılır."""
        mumlar, adim = duzenle(ham, dilim, simdi), TF[dilim]
        if not mumlar or mumlar[0].ts > k["kontrol"]:
            return  # arada görmediğimiz mumlar var
        bitis, kontrol = k["acilis_ts"] + AZAMI_MUM * TF[k["dilim"]], k["kontrol"]
        for m in mumlar:
            if m.ts + adim <= kontrol or m.ts < k["acilis_ts"]:
                continue
            kontrol = m.ts + adim
            if m.l <= k["stop"]:
                return self._kapat(k, "stop", min(m.o, k["stop"]), kontrol)
            if m.h >= k["hedef"]:
                return self._kapat(k, "hedef", k["hedef"], kontrol)
            if kontrol >= bitis:
                return self._kapat(k, "sure", m.c, kontrol)
        with self.db:
            self.db.execute("UPDATE sinyal SET kontrol=? WHERE id=?", [kontrol, k["id"]])

    def belirsiz(self, k, simdi):
        self._kapat(k, "belirsiz", None, simdi)

    def _kapat(self, k, sonuc, cikis, ts):
        r = None if cikis is None else net_oran(k["alim"], k["stop"], cikis)
        with self.db:
            self.db.execute("UPDATE sinyal SET sonuc=?, cikis=?, kapanis_ts=?, kontrol=?, r=? WHERE id=?",
                            [sonuc, cikis, ts, ts, r, k["id"]])

    def ozet(self):
        s = {r["dilim"]: r for r in self.db.execute(
            "SELECT dilim, COUNT(r) biten, SUM(r > 0) karli, AVG(r) r, SUM(sonuc IS NULL) acik FROM sinyal GROUP BY dilim")}
        out = []
        for profil, (dilimler, _) in PROFIL.items():
            for d in dilimler:
                x, (n, r) = s.get(d), GECMIS[d]
                out.append(dict(profil=profil, dilim=TF_AD[d], biten=x["biten"] if x else 0, karli=(x["karli"] or 0) if x else 0,
                                r=x["r"] if x else None, acik=x["acik"] if x else 0, gecmis=dict(islem=n, r=r)))
        return out

    def durum(self):
        """Bütün kayıtların tek satırlık özeti."""
        x = self.db.execute("SELECT MIN(acilis_ts) baslangic, COUNT(*) toplam, COALESCE(SUM(sonuc IS NULL), 0) acik, COUNT(r) biten, "
                            "COALESCE(SUM(r > 0), 0) karli, AVG(r) r FROM sinyal").fetchone()
        return {a: x[a] for a in ("baslangic", "toplam", "acik", "biten", "karli", "r")}

    def gunler(self):
        """Biten işlemler, kapandıkları güne göre (Türkiye saati)."""
        return [dict(gun=x["gun"], biten=x["biten"], karli=x["karli"], r=x["r"]) for x in self.db.execute(
            "SELECT date(kapanis_ts / 1000 + 10800, 'unixepoch') gun, COUNT(*) biten, SUM(r > 0) karli, AVG(r) r "
            "FROM sinyal WHERE r IS NOT NULL GROUP BY gun ORDER BY gun")]

    def rapor(self, n=50):
        bot = self.durum()
        son = [{a: k[a] for a in ("coin", "borsa", "sembol", "profil", "alim", "stop", "hedef", "cikis", "sonuc", "r", "acilis_ts", "kapanis_ts")}
               | {"dilim": TF_AD[k["dilim"]]} for k in self.son(n)]
        return dict(dilimler=self.ozet(), son=son, baslangic=bot["baslangic"], kalici=self.kalici, bot=bot, gunler=self.gunler())
