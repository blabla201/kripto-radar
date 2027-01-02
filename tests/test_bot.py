import asyncio

import pytest
from aiohttp.test_utils import TestClient, TestServer

from tarayici.__main__ import uygulama
from tarayici.bot import NO, Bot
from tarayici.cuzdan import Cuzdan, Red
from tarayici.karne import Karne
from tarayici.secici import Secici
from tarayici.sikisma import Sikisma
from tarayici.sinyal import MALIYET, Mum
from tarayici.trend import GUN, SURELER, Trend, durum, kapanislar, olcu
from tests.test_motor import dolu_motor

T0 = 20_820 * GUN + 120_000
YUKARI, ASAGI = [100.0 + i for i in range(800)], [900.0 - i for i in range(800)]
F = dict(BTC=50_000.0, ETH=1_600.0)


def yeni():
    return Trend(Karne(":memory:").db)


def test_olcu_acilir_izler_kapanir():
    assert olcu([1, 2, 3, 4, 5], 5) == (True, 3.0)
    assert olcu([1, 2, 3, 4, 5, 9], 5) == (True, 5.5)          # stop kanal ortasıyla yükselir
    assert olcu([1, 2, 3, 4, 5, 9, 5.5], 5) == (True, 6.0)     # stopun altında değil, açık kalır
    assert olcu([1, 2, 3, 4, 5, 9, 5.4], 5)[0] is False


def test_durum_sonraki_seviyeleri_dogru_soyler():
    c = YUKARI[:700] + [790.0, 780.0, 785.0]
    d = durum(c)
    assert 0 < d["yukari"] < len(SURELER)
    assert durum(c + [d["azalt"] - .01])["yukari"] < d["yukari"] <= durum(c + [d["azalt"]])["yukari"]
    assert durum(c + [d["artir"]])["yukari"] > d["yukari"]
    assert durum(YUKARI)["yukari"] == 9 and durum(YUKARI)["artir"] is None
    assert durum(ASAGI)["yukari"] == 0 and durum(ASAGI)["azalt"] is None


def test_trend_yukariysa_alir_dusunce_nakde_gecer():
    t = yeni(); t.guncelle(dict(BTC=YUKARI, ETH=ASAGI), F, T0); r = t.rapor(F)
    btc, eth = r["coinler"]
    assert btc["maliyet"] == pytest.approx(500 * (1 + MALIYET)) and eth["adet"] == 0 and r["nakit"] == pytest.approx(500 - 500 * MALIYET)
    assert r["toplam"] == pytest.approx(1000 - 1000 * MALIYET, abs=.01) and r["btc"] == pytest.approx(1000 * .9985 / 1.0015)
    t.guncelle(dict(BTC=ASAGI, ETH=ASAGI), F, T0 + 1000); assert t.rapor(F)["islem"] == 1  # aynı gün ikinci karar yok
    f = F | dict(BTC=55_000.0); t.guncelle(dict(BTC=ASAGI, ETH=ASAGI), f, T0 + GUN); r = t.rapor(f)
    assert r["coinler"][0]["adet"] == 0 and r["nakit"] == pytest.approx(r["toplam"]) and r["biten"] == r["karli"] == 1
    assert r["son"][0]["kar"] == pytest.approx(r["toplam"] - 1000)


def test_nakit_eksiye_dusmez_ve_kucuk_sapmada_islem_yok():
    t = yeni(); t.guncelle(dict(BTC=YUKARI, ETH=YUKARI), F, T0); r = t.rapor(F)
    assert r["nakit"] == pytest.approx(0, abs=1e-6) and r["nakit"] >= 0 and r["islem"] == 2
    assert r["coinler"][0]["maliyet"] == pytest.approx(r["coinler"][1]["maliyet"])
    t.guncelle(dict(BTC=YUKARI, ETH=YUKARI), F | dict(BTC=55_000.0), T0 + GUN); assert t.rapor(F)["islem"] == 2


def test_eksik_veri_reddedilir():
    m = [Mum(i * GUN, 1, 1, 1, 1, 5) for i in range(800)]
    assert len(kapanislar(m, 800)) == 800
    assert kapanislar(m, 801) is None and kapanislar(m[200:], 800) is None
    assert kapanislar(m[:400] + [m[400]._replace(v=0)] + m[401:], 800) is None


def test_gunluk_deger_fiyat_eksikse_yazilmaz():
    t = yeni(); t.gun_yaz(F, T0); assert not t.rapor(F)["gunler"]  # henüz başlamadı
    t.guncelle(dict(BTC=YUKARI, ETH=YUKARI), F, T0); t.gun_yaz(F, T0); t.gun_yaz(F, T0 + 5)
    t.gun_yaz(F | dict(ETH=None), T0 + GUN); r = t.rapor(F | dict(ETH=None))
    assert len(r["gunler"]) == 1 and r["toplam"] is None


def test_eski_botun_cuzdanina_telefondan_ulasilamaz():
    with pytest.raises(Red):
        Cuzdan(Karne(":memory:").db).sifirla(NO)


def test_motor_gunde_bir_kez_ve_api(monkeypatch):
    simdi = [T0 - 90_000]
    monkeypatch.setattr("tarayici.motor.ms", lambda: simdi[0])

    class Borsa:
        istek, bozuk = 0, True

        async def fetch_ohlcv(self, sembol, dilim, since, limit):
            self.istek += 1
            if self.bozuk:
                raise OSError
            return [[t, 1, 1, 1, 100 + t / GUN, 5] for t in range(since, simdi[0], GUN)][:limit]

    async def f():
        m = dolu_motor(); m.cuzdan = Cuzdan(Karne(":memory:").db); m.trend, m.secici, m.sikisma = Trend(m.cuzdan.db), Secici(m.cuzdan.db), Sikisma(m.cuzdan.db); m.aktif = ("okx",)
        m.bot = Bot(m.cuzdan)
        b = m.ex["okx"] = Borsa(); t = m.ticker["okx"]
        await m.trend_adim(); assert b.istek == 0                      # fiyat yok
        t["BTC/USDT"], t["ETH/USDT"] = dict(fiyat=50_000, hacim=1, degisim=0), dict(fiyat=1_600, hacim=1, degisim=0)
        await m.trend_adim(); assert b.istek == 0                      # gün yeni bitti, mum henüz kesinleşmedi
        simdi[0] = T0; await m.trend_adim(); await m.trend_adim(); assert b.istek == 2 and m.trend.bekliyor(T0 // GUN)
        b.bozuk = False; simdi[0] += 300_001; await m.trend_adim(); assert not m.trend.bekliyor(T0 // GUN)
        n = b.istek; await m.trend_adim(); assert b.istek == n
        m.cuzdan.ac(NO, 200, T0, "ZEC", "okx", "ZEC/USDT", "15 dk", 100, 95, 110)
        async with TestClient(TestServer(uygulama(m, tara=False))) as c:
            j = await (await c.get("/api/bot")).json()
            assert j["coinler"][0]["yukari"] == 9 and j["islem"] == 2 and j["eski"]["acik"][0]["coin"] == "ZEC" and j["sonraki"] == (T0 // GUN + 1) * GUN
            assert j["secici"]["toplam"] is None and j["sikisma"]["karar"] is None and j["yaris"] is None and j["secici"]["nakit"] == 1000
            assert (await c.post("/api/bot")).status == 405
    asyncio.run(f())


def test_surum_basligi():
    async def f():
        async with TestClient(TestServer(uygulama(dolu_motor(), tara=False))) as c:
            a, b = (await c.get("/")).headers["X-Surum"], (await c.get("/api/liste")).headers["X-Surum"]
            assert a == b and len(a) == 12
    asyncio.run(f())
