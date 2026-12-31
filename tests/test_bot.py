import asyncio

import pytest
from aiohttp.test_utils import TestClient, TestServer

from tarayici.__main__ import uygulama
from tarayici.bot import NO, Bot
from tarayici.cuzdan import Cuzdan, Red
from tarayici.karne import Karne
from tests.test_motor import dolu_motor

T0 = 1_798_750_000_000
F = lambda *_: 100.0


def yeni():
    b = Bot(Cuzdan(Karne(":memory:").db)); b.basla(50_000, T0); return b


def aday(coin, puan=80, ts=T0 - 1000, stop=95.0):
    return dict(coin=coin, borsa="okx", dilim="1 saat", puan=puan, hacim=3e7, fiyat=100.0, kayma=None, seviye=dict(stop=stop, hedef1=110.0)), coin + "/USDT", ts


def test_en_iyi_bes_ve_tutar():
    b = yeni(); b.al([aday(f"C{i}", 70 + i) for i in range(8)] + [aday("C7", 60)], F, T0)
    r = b.rapor(50_000, F)
    assert {k["coin"] for k in r["acik"]} == {"C7", "C6", "C5", "C4", "C3"}
    assert all(190 < k["tutar"] <= 200 for k in r["acik"]) and r["nakit"] >= 0


def test_ayni_sinyal_yeniden_alinmaz():
    b = yeni(); b.al([aday("A")], F, T0); b.c.kapat(b.c.acik()[0], "stop", 95.0, T0 + 10)
    b.al([aday("A")], F, T0 + 20); assert not b.c.acik()
    b.al([aday("A", ts=T0 + 15)], F, T0 + 30); assert len(b.c.acik()) == 1


def test_gecersiz_plan_atlanir():
    b = yeni(); b.al([aday("A", 90, stop=101.0), aday("B")], F, T0)
    assert [k["coin"] for k in b.c.acik()] == ["B"]


def test_gunluk_ve_btc_karsilastirmasi():
    b = yeni(); b.basla(99_999, T0 + 5)  # yeniden başlatma başlangıç fiyatını değiştirmez
    b.gun_yaz(55_000, F, T0); b.gun_yaz(60_000, F, T0 + 1)
    g = b.rapor(60_000, F)["gunler"]
    assert len(g) == 1 and g[0]["toplam"] == 1000 and g[0]["btc"] == pytest.approx(1200 * .9985 / 1.0015)
    b.al([aday("A")], F, T0); b.gun_yaz(60_000, lambda *_: None, T0 + 86_400_000); assert len(b.rapor(None, F)["gunler"]) == 1


def test_telefondan_ulasilamaz():
    b = yeni()
    with pytest.raises(Red):
        b.c.sifirla(NO)


def test_motor_kurallari_ve_api():
    async def f():
        m = dolu_motor(); m.cuzdan = Cuzdan(Karne(":memory:").db); m.bot = Bot(m.cuzdan); m.aktif = ("okx",)
        t = m.ticker["okx"]; p = m.pazarlar[0]
        m.bot_al(); assert not m.bot.basladi()  # Bitcoin fiyatı yok
        t["BTC/USDT"] = dict(fiyat=50_000, hacim=1e9, degisim=0)
        p.diger = ["gate", "mexc", "kucoin", "bybit"]; m.bot_al(); assert not m.cuzdan.acik()  # hacim az
        t["ABC/USDT"]["hacim"] = 3e7; p.diger = ["gate"]; m.bot_al(); assert not m.cuzdan.acik()  # borsa az
        p.diger = ["gate", "mexc", "kucoin", "bybit"]; m.bot_al(); m.bot_al(); assert len(m.cuzdan.acik()) == 1
        async with TestClient(TestServer(uygulama(m, tara=False))) as c:
            j = await (await c.get("/api/bot")).json()
            assert j["acik"][0]["coin"] == "ABC" and j["acik"][0]["tutar"] == 200 and j["btc"] < 1000 and j["acilis"]
            assert (await c.post("/api/bot")).status == 405
    asyncio.run(f())


def test_surum_basligi():
    async def f():
        async with TestClient(TestServer(uygulama(dolu_motor(), tara=False))) as c:
            a, b = (await c.get("/")).headers["X-Surum"], (await c.get("/api/liste")).headers["X-Surum"]
            assert a == b and len(a) == 12
    asyncio.run(f())
