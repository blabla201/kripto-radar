import asyncio
import pytest
from aiohttp.test_utils import TestClient, TestServer
from pathlib import Path
from tarayici.__main__ import kayit_yeri, tarama_bitti, uygulama
from tarayici.karne import Karne, dilim_sec
from tarayici.motor import ms
from tarayici.sinyal import TF, net_oran
from tests.test_motor import dolu_motor

DK = TF["1m"]
T0 = 1_000_000 * DK


def ac(k, ts=T0, sinyal=1, sembol="ABC/USDT", dilim="1h"):
    return k.ekle(coin="ABC", borsa="okx", sembol=sembol, profil="gunici", dilim=dilim,
                  sinyal_ts=sinyal, acilis_ts=ts, alim=100.0, stop=98.0, hedef=104.0, puan=90)


def mum(i, h=101, l=99, c=100, o=100): return [T0 + i * DK, o, h, l, c, 1]


def tek(k): return k.son(1)[0]


def test_hedef_stop_ve_ayni_mumda_ikisi(tmp_path):
    for son, sonuc, cikis in ((mum(3, h=105), "hedef", 104), (mum(3, l=97), "stop", 98),
                              (mum(3, h=105, l=97), "stop", 98), (mum(3, o=95, l=94, h=96), "stop", 95)):
        k = Karne(":memory:"); ac(k)
        k.isle(k.acik()[0], [mum(0), mum(1), mum(2), son], "1m", T0 + 4 * DK)
        r = tek(k)
        assert r["sonuc"] == sonuc and r["r"] == pytest.approx(net_oran(100, 98, cikis))


def test_alimdan_once_ve_kapanmamis_mum_sayilmaz():
    k = Karne(":memory:"); ac(k, T0 + DK // 2)
    k.isle(k.acik()[0], [mum(0, l=50), mum(1), mum(2, l=50)], "1m", T0 + 2 * DK + 5)
    assert tek(k)["sonuc"] is None and k.acik()[0]["kontrol"] == T0 + 2 * DK


def test_eksik_veriyle_karar_verilmez():
    k = Karne(":memory:"); ac(k)
    k.isle(k.acik()[0], [mum(50, h=105)], "1m", T0 + 60 * DK)
    assert tek(k)["sonuc"] is None and k.acik()[0]["kontrol"] == T0


def test_sure_dolunca_kapanisla_biter():
    k = Karne(":memory:"); ac(k, dilim="1m")
    k.isle(k.acik()[0], [mum(i, c=101) for i in range(60)], "1m", T0 + 60 * DK)
    r = tek(k)
    assert r["sonuc"] == "sure" and r["kapanis_ts"] == T0 + 48 * DK and r["r"] == pytest.approx(net_oran(100, 98, 101))


def test_tekrar_kaydedilmez_ve_yeniden_baslayinca_korunur(tmp_path):
    f = tmp_path / "a" / "k.db"; k = Karne(f)
    assert ac(k) and not ac(k) and not ac(k, sinyal=2)  # açıkken aynı coin/dilim yok
    k.isle(k.acik()[0], [mum(0, h=105)], "1m", T0 + DK)
    k = Karne(f)
    assert tek(k)["sonuc"] == "hedef" and not ac(k) and ac(k, sinyal=2)


def test_kesintiden_sonra_uygun_dilim():
    assert dilim_sec(10 * DK) == "1m" and dilim_sec(10 * 60 * DK) == "5m"
    assert dilim_sec(5 * 1440 * DK) == "1h" and dilim_sec(30 * 1440 * DK) is None


def test_ozet():
    k = Karne(":memory:"); ac(k); k.isle(k.acik()[0], [mum(0, h=105)], "1m", T0 + DK)
    ac(k, sinyal=2)
    s = next(x for x in k.ozet() if x["dilim"] == "1 saat")
    assert (s["biten"], s["karli"], s["acik"]) == (1, 1, 1) and s["r"] > 1 and s["gecmis"]["islem"] > 0


def test_motor_guclu_adayi_bir_kez_canli_fiyattan_kaydeder():
    m = dolu_motor(108.7); m.karne = Karne(":memory:")
    m.sinyalleri_kaydet(); m.sinyalleri_kaydet()
    a = m.karne.acik()
    assert [x["dilim"] for x in a].count("1h") == 1 and a[0]["alim"] == 108.7
    m = dolu_motor(); m.karne = Karne(":memory:")
    m.ticker["okx"]["ABC/USDT"]["hacim"] = 1000
    m.sinyalleri_kaydet()
    assert not m.karne.acik()


def test_takip_dongusu_borsadan_sonucu_alir():
    m = dolu_motor(); m.karne = Karne(":memory:")
    bas = ms() // DK * DK - 5 * DK
    m.karne.ekle(coin="A", borsa="okx", sembol="A/USDT", profil="gunici", dilim="1h", sinyal_ts=1,
                 acilis_ts=bas, alim=100.0, stop=98.0, hedef=104.0, puan=90)
    class Ex:
        async def fetch_ohlcv(self, s, d, since=None, limit=None):
            assert (s, d) == ("A/USDT", "1m")
            return [[bas + i * DK, 100, 105, 99, 100, 1] for i in range(4)]
    m.ex["okx"] = Ex()
    asyncio.run(m.acik_sinyalleri_izle())
    assert m.karne.son(1)[0]["sonuc"] == "hedef"


def test_karne_api():
    async def f():
        m = dolu_motor(); m.karne = Karne(":memory:"); m.sinyalleri_kaydet()
        async with TestClient(TestServer(uygulama(m, tara=False))) as c:
            j = await (await c.get("/api/karne")).json()
            assert len(j["dilimler"]) == 6 and j["son"][0]["coin"] == "ABC" and j["kalici"] is False
    asyncio.run(f())


def test_kayit_yeri():
    yok, var = (lambda p: False), (lambda p: p == "/data")
    r = {"RAILWAY_PROJECT_ID": "x"}
    assert kayit_yeri(r, yok) == (Path("state"), False)
    assert kayit_yeri(r, var) == (Path("/data"), True)
    assert kayit_yeri({**r, "RAILWAY_VOLUME_MOUNT_PATH": "/disk"}, yok) == (Path("/disk"), True)
    assert kayit_yeri({}, yok) == (Path("state"), True)


def test_tarama_hatasi_yazilir_ve_cikilir(caplog):
    cikis = []
    async def boz(): raise RuntimeError("deneme hatası")
    async def f():
        g = asyncio.create_task(boz())
        await asyncio.wait([g])
        tarama_bitti(g, cikis.append)
        d = asyncio.create_task(asyncio.sleep(9)); d.cancel()
        await asyncio.wait([d])
        tarama_bitti(d, cikis.append)
    asyncio.run(f())
    assert cikis == [1] and "deneme hatası" in caplog.text


def test_tahtasi_olculmemis_ya_da_ince_coin_kaydedilmez():
    for x in (None, .05):
        m = dolu_motor(); m.karne = Karne(":memory:"); m.pazarlar[0].kayma = x
        m.sinyalleri_kaydet()
        assert not m.karne.acik()


def test_gunluk_takvim_ve_ozet():
    k = Karne(":memory:")
    assert k.durum()["toplam"] == 0 and k.gunler() == []
    gece = 1798232400000  # 25.12.2026 21:00 UTC = 26 Aralık 00:00 Türkiye
    for i, (ts, cikis) in enumerate(((gece - 1, 98), (gece, 104), (gece + 5, 98))):
        ac(k, sinyal=i, sembol=f"C{i}/USDT"); k._kapat(k.acik()[0], "x", cikis, ts)
    ac(k, sinyal=9)
    g = k.gunler()
    assert [(x["gun"], x["biten"], x["karli"]) for x in g] == [("2026-12-25", 1, 0), ("2026-12-26", 2, 1)]
    d = k.durum()
    assert (d["toplam"], d["acik"], d["biten"], d["karli"]) == (4, 1, 3, 1)
