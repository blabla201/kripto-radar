import asyncio

import pytest
from aiohttp.test_utils import TestClient, TestServer

from tarayici.__main__ import uygulama
from tarayici.cuzdan import Cuzdan, Red
from tarayici.karne import Karne
from tests.test_motor import dolu_motor

A, B, DK, T0 = "a" * 32, "b" * 32, 60_000, 1_000_000 * 60_000


def yeni(): return Cuzdan(Karne(":memory:").db)


def al(c, kod=A, tutar=100, coin="ABC", kayma=None):
    c.al(kod, tutar, T0, coin, "okx", coin + "/USDT", "1 saat", 100.0, 95.0, 110.0, kayma)


def mum(i, h=101, l=99, o=100): return [T0 + i * DK, o, h, l, 100, 1]


def rapor(c, kod=A, f=100.0): return c.rapor(kod, lambda *_: f)


def test_al_sat_parasi_ve_komisyon():
    c = yeni(); al(c)
    r = rapor(c)
    assert r["nakit"] == 900 and r["acik"][0]["kar"] == pytest.approx(100 * (.9985 / 1.0015 - 1))
    c.kapat(c.bul(A, 1), "satis", 110.0, T0)
    r = rapor(c); kar = 100 * (1.1 * .9985 / 1.0015 - 1)
    assert r["toplam"] == r["nakit"] == pytest.approx(1000 + kar) and r["son"][0]["kar"] == pytest.approx(kar) and r["karli"] == 1


def test_stop_hedef_ve_cift_kapanis():
    for son, sonuc, cikis in ((mum(2, h=111), "hedef", 110), (mum(2, l=94), "stop", 95), (mum(2, h=111, l=94), "stop", 95), (mum(2, o=90, l=89), "stop", 90)):
        c = yeni(); al(c); k = c.acik()[0]
        c.isle(k, [mum(0), mum(1), son], "1m", T0 + 3 * DK)
        s = rapor(c)["son"][0]; assert (s["sonuc"], s["cikis"]) == (sonuc, cikis)
        nakit = rapor(c)["nakit"]; c.kapat(k, "satis", 200.0, T0); assert rapor(c)["nakit"] == nakit


def test_kurallar_ve_ayrilik():
    c = yeni(); al(c)
    for k in (dict(), dict(coin="X", tutar=901), dict(coin="X", tutar=5), dict(coin="X", tutar=float("nan")), dict(coin="X", tutar="50"), dict(coin="X", kod="kısa")):
        with pytest.raises(Red):
            al(c, **k)
    assert rapor(c, B)["nakit"] == 1000 and not rapor(c, B)["acik"]
    with pytest.raises(Red):
        c.bul(B, 1)
    c.sifirla(B); assert rapor(c)["acik"]
    c.sifirla(A); assert rapor(c)["nakit"] == 1000 and not rapor(c)["acik"]


def test_fiyat_yoksa_alis_tutari_sayilir():
    c = yeni(); al(c); assert rapor(c, f=None)["toplam"] == 1000


def test_api():
    async def f():
        m = dolu_motor(); m.cuzdan, m.aktif = yeni(), ("okx",)
        async with TestClient(TestServer(uygulama(m, tara=False))) as t:
            h = {"X-Cuzdan": A}
            r = await t.post("/api/sanal/al", json=dict(coin="ABC", profil="gunici", tutar=250), headers=h); j = await r.json()
            assert r.status == 200 and j["nakit"] == 750 and j["acik"][0]["stop"] < j["acik"][0]["alim"] < j["acik"][0]["hedef"]
            for yol, v in (("al", dict(coin="YOK", profil="gunici", tutar=50)), ("al", []), ("sat", dict(id="1")), ("sat", dict(id=99))):
                assert (await t.post("/api/sanal/" + yol, json=v, headers=h)).status == 400
            assert (await t.get("/api/sanal")).status == 400
            assert (await t.post("/api/sanal/sat", json=dict(id=j["acik"][0]["id"]), headers={"X-Cuzdan": B})).status == 400
            j = await (await t.post("/api/sanal/sat", json=dict(id=j["acik"][0]["id"]), headers=h)).json()
            assert not j["acik"] and j["biten"] == 1 and j["toplam"] < 1000
    asyncio.run(f())
