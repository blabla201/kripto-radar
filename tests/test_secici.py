import asyncio
import math
import random

import pytest
from aiohttp.test_utils import TestClient, TestServer

from tarayici import secici
from tarayici.__main__ import uygulama
from tarayici.bot import Bot
from tarayici.cuzdan import Cuzdan
from tarayici.karne import Karne
from tarayici.secici import MODEL, Secici, ozellikler, puan, siraya_cevir, sirala
from tarayici.trend import GUN, Trend
from tests.test_motor import dolu_motor

G0 = 20_820
T0 = G0 * GUN + 180_000
COINLER = ["BTC", "ETH", "USDC"] + [f"C{i:02d}" for i in range(60)]


def seri(coin, n=800, son=G0 - 1, artis=0.0):
    r, c, out = random.Random(coin), 100.0, []
    for i in range(n):
        o, c = c, c * math.exp(r.gauss(artis, 0.03))
        out.append(((son - n + 1 + i) * GUN, o, max(o, c) * 1.01, min(o, c) * 0.99, c, 1e6 * (1 + COINLER.index(coin)) * r.uniform(0.9, 1.1)))
    return out


def sirali(*adlar):
    """Verilen coinler en önde, kalan yerler doldurma."""
    return [(c, 1.0 - i / 100, 0.1, 0.02) for i, c in enumerate([*adlar, *(f"X{i}" for i in range(20))])]


YUKARI, ASAGI = [100 + i for i in range(1000)], [2000 - i for i in range(1000)]
FIYAT = dict.fromkeys(["BTC", *"ABCDEFG", *(f"X{i}" for i in range(20))], 10.0)


def test_ozellik_adlari_modelle_ayni_ve_sira_dogru():
    m = seri("C01")
    f = ozellikler(m, {})
    assert list(f) == MODEL["ozellik"] and None not in f.values()
    assert f["get7"] == pytest.approx(math.log(m[-1][4] / m[-8][4])) and f["yas"] == pytest.approx(math.log(800))
    kisa = ozellikler(m[-40:], {})
    assert kisa["get60"] is None and kisa["ort200"] is None and kisa["get30"] == pytest.approx(f["get30"])
    x = siraya_cevir({c: {"a": v} for c, v in zip("ABCDEF", [5, 1, 3, None, 2, 4])}, ["a"])
    assert x["B"][0] == -0.4 and x["A"][0] == pytest.approx(0.4) and x["D"][0] == 0
    assert isinstance(puan([0.0] * len(MODEL["ozellik"])), float)


def test_siralama_btc_eth_sabit_ve_hacimsizi_disarida_birakir():
    veri = {c: seri(c) for c in COINLER}
    s = sirala(veri, G0)
    adlar = [x[0] for x in s]
    # En hacimli 50 coin evrene girer; BTC ve ETH'nin hacmi burada en düşük, USDC hiç sayılmaz.
    assert len(s) == 50 and not {"BTC", "ETH", "USDC"} & set(adlar) and "C00" not in adlar
    assert [x[1] for x in s] == sorted((x[1] for x in s), reverse=True)
    veri["C59"] = seri("C59", son=G0 - 2)  # dünkü mumu eksik
    assert "C59" not in [x[0] for x in sirala(veri, G0)]
    assert sirala(veri | {"BTC": seri("BTC", son=G0 - 2)}, G0) is None
    assert sirala({c: veri[c] for c in COINLER[:40]}, G0) is None


def test_bes_coin_alir_ilk_15te_tutar_dusunce_satar():
    s = Secici(Karne(":memory:").db)
    s.guncelle(sirali(*"ABCDE"), YUKARI, FIYAT, T0, 985.0)
    r = s.rapor(FIYAT, 985.0)
    assert [c["coin"] for c in r["coinler"]] == list("ABCDE") and r["islem"] == 5 and 0 <= r["nakit"] < 1e-6
    assert all(c["maliyet"] == pytest.approx(200) for c in r["coinler"]) and r["toplam"] == pytest.approx(1000 * (1 - 0.0015) / (1 + 0.0015))
    assert r["yaris"]["trend"] == pytest.approx(1000) and r["yaris"]["btc"] == pytest.approx(r["toplam"]) and len(r["sira"]) == 10
    s.guncelle(sirali(*"GFEDCBA"), YUKARI, FIYAT, T0 + 5, 985.0)  # aynı gün ikinci karar yok
    assert s.rapor(FIYAT, 985.0)["islem"] == 5
    s.guncelle(sirali(*"FGBCDEX", *[f"X{i}" for i in range(20, 28)], "A"), YUKARI, FIYAT, T0 + GUN, 1083.5)
    r = s.rapor(FIYAT, 1083.5)  # A 16. sırada: satılır, yerine listenin başındaki F gelir; diğerleri kalır
    assert {c["coin"] for c in r["coinler"]} == set("BCDEF") and r["islem"] == 7 and r["biten"] == 1 and r["nakit"] >= 0
    assert r["yaris"]["trend"] == pytest.approx(1100)


def test_bitcoin_trendi_bitince_nakde_gecer():
    s = Secici(Karne(":memory:").db)
    s.guncelle(sirali(*"ABCDE"), YUKARI, FIYAT, T0, 1000.0)
    s.guncelle(sirali(*"ABCDE"), ASAGI, FIYAT, T0 + GUN, 1000.0)
    r = s.rapor(FIYAT, 1000.0)
    assert r["yukari"] == 0 and r["toplam"] == pytest.approx(r["nakit"]) and r["biten"] == 5 and not any(c["adet"] for c in r["coinler"])


def test_fiyat_yoksa_deger_ve_gunluk_kayit_yok():
    s = Secici(Karne(":memory:").db)
    s.guncelle(sirali(*"ABCDE"), YUKARI, FIYAT, T0, 1000.0)
    eksik = FIYAT | {"C": None}
    s.gun_yaz(eksik, T0)
    r = s.rapor(eksik, None)
    assert r["toplam"] is None and r["yaris"]["secici"] is None and r["yaris"]["trend"] is None and r["gunler"] == []


def test_motor_veri_eksikse_bekler_sonra_alir(monkeypatch):
    simdi = [T0]
    monkeypatch.setattr("tarayici.motor.ms", lambda: simdi[0])
    veri = {c: seri(c, 1500 if c == "BTC" else 800, artis=0.01 if c == "BTC" else 0) for c in COINLER}

    class Binance:
        bozuk, istek = 6, 0

        async def publicGetKlines(self, q):
            self.istek += 1
            c = q["symbol"][:-4]
            if COINLER.index(c) < self.bozuk:
                raise OSError
            k = [x for x in veri[c] if x[0] <= q["endTime"]][-q["limit"]:]
            return [[x[0], *map(str, x[1:5]), "0", 0, str(x[5])] for x in k]

    async def f():
        m = dolu_motor()
        m.borsalar = m.aktif = ("okx", "binance")
        m.cuzdan = Cuzdan(Karne(":memory:").db)
        m.bot, m.trend, m.secici = Bot(m.cuzdan), Trend(m.cuzdan.db), Secici(m.cuzdan.db)
        b = m.ex["binance"] = Binance()
        m.ticker["binance"] = {c + "/USDT": dict(fiyat=veri[c][-1][4], hacim=1e6, degisim=0) for c in COINLER}
        p = m.pazarlar[0]
        m.pazarlar = [type(p)(c, "binance", c + "/USDT", 1e6) for c in COINLER]
        assert await m.secici_adim() and b.istek == 0  # önce trend botu karar verir
        kapanis = [x[4] for x in veri["BTC"]]
        m.trend.guncelle({"BTC": kapanis, "ETH": kapanis}, m.trend_fiyat(), T0)
        assert not await m.secici_adim() and m.secici.bekliyor(G0)  # 6 coinin verisi gelmedi
        b.bozuk, b.istek = 0, 0
        assert await m.secici_adim() and not m.secici.bekliyor(G0)
        assert b.istek == len(COINLER) - 1 + 1  # USDC istenmez, BTC'nin geçmişi iki sayfa
        n = b.istek
        assert await m.secici_adim() and b.istek == n
        eldeki = list(m.secici.coinler())
        assert len(eldeki) == 5 and not {"BTC", "ETH"} & set(eldeki)
        # Coin Binance'ten kalkarsa fiyat başka borsadan bulunur, bot takılmaz.
        t = m.ticker["binance"].pop(eldeki[0] + "/USDT")
        assert m.secici_fiyat()[eldeki[0]] is None
        m.ticker["okx"][eldeki[0] + "/USDT"] = t
        assert m.secici_fiyat()[eldeki[0]] == t["fiyat"]
        async with TestClient(TestServer(uygulama(m, tara=False))) as c:
            j = (await (await c.get("/api/bot")).json())["secici"]
            assert len(j["coinler"]) == 5 and j["yaris"]["trend"] == pytest.approx(1000) and j["evren"] == 50 and 0 < j["toplam"] <= 1000
    asyncio.run(f())
