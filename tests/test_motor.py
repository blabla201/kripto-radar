import asyncio
from aiohttp.test_utils import TestClient, TestServer
from tarayici.__main__ import uygulama
from tarayici.motor import CEKILEN, Motor, Pazar, analiz, esle, hisse_mi, kayma_olc, ms, sonraki_isler
from tarayici.sinyal import TF
from tests.test_sinyal import kirilim


def t(f, h): return dict(fiyat=f, hacim=h, degisim=1.0)


def test_en_hacimli_borsa_secilir_ayni_adli_farkli_coin_ayrilir():
    r = esle({"okx": {"A/USDT": t(100, 5), "USDC/USDT": t(1, 9), "BTC3L/USDT": t(1, 9)},
              "gate": {"A/USDT": t(100.5, 50), "B/USDT": t(1, 0)}, "mexc": {"A/USDT": t(3, 1)}})
    assert [(p.coin, p.borsa, p.diger) for p in r] == [("A", "gate", ["okx"]), ("A", "mexc", [])]


def test_is_sirasi():
    a, b = Pazar("A", "x", "A/USDT", 9), Pazar("B", "x", "B/USDT", 1)
    assert sonraki_isler([b, a], 0, 9) == [(a, "1d"), (b, "1d")]
    simdi = 10**9
    a.sira = {d: simdi + 1 for d in CEKILEN}
    b.sira = {**a.sira, "1m": simdi - 60_000}
    assert sonraki_isler([a, b], simdi, 9) == [(b, "1m")]


def dolu_motor(fiyat=108.6):
    """Son saatlik mumda kırılım olan tek coinlik piyasa."""
    m = Motor(("okx",)); p = Pazar("ABC", "okx", "ABC/USDT", 5e6)
    simdi = ms(); mum = kirilim()
    def ham(d):
        son = simdi // TF[d] * TF[d] - TF[d]
        return [[son - (len(mum) - 1 - i) * TF[d], x.o, x.h, x.l, x.c, x.v] for i, x in enumerate(mum)]
    analiz(p, "1d", ham("1d"), simdi)
    # 4 saatlik trend için uzun yükseliş, sonunda kırılım
    uzun, son = [], simdi // TF["1h"] * TF["1h"] - TF["1h"]
    for i in range(300):
        uzun.append([son - (380 - i) * TF["1h"], 70 + i * .1 - .05, 70 + i * .1 + .2, 70 + i * .1 - .2, 70 + i * .1, 10])
    analiz(p, "1h", uzun + ham("1h"), simdi)
    p.kayma = 0.0005
    m.pazarlar, m.aktif = [p], ("okx",)
    m.ticker = {"okx": {"ABC/USDT": dict(fiyat=fiyat, hacim=5e6, degisim=2.5)}}
    return m


def test_satirda_alim_stop_hedef_var():
    s = dolu_motor().liste("gunici", [], "", 0)["satirlar"][0]
    v = s["seviye"]
    assert s["durum"] == "guclu" and s["dilim"] == "1 saat"
    assert v["stop"] < v["alim"] == 108.5 < v["hedef1"] < v["hedef2"]


def test_canli_fiyat_plani_gecersiz_kilar():
    v = dolu_motor().liste("gunici", [], "", 0)["satirlar"][0]["seviye"]
    for f in (v["stop"], v["hedef1"]):
        s = dolu_motor(f).liste("gunici", [], "", 0)["satirlar"][0]
        assert s["seviye"] is None and s["durum"] == "uygun_degil"
    s = dolu_motor(v["alim"] + .5 * (v["alim"] - v["stop"])).liste("gunici", [], "", 0)["satirlar"][0]
    assert s["durum"] == "takip" and "kovala" in s["uyari"]


def test_kirilimdan_geri_donen_fiyat_guclu_sayilmaz():
    v = dolu_motor().liste("gunici", [], "", 0)["satirlar"][0]["seviye"]
    s = dolu_motor(v["alim"] - .7 * (v["alim"] - v["stop"])).liste("gunici", [], "", 0)["satirlar"][0]
    assert s["durum"] == "takip" and "geri döndü" in s["uyari"]


def test_eski_mumla_sinyal_uretilmez():
    p = Pazar("A", "x", "A/USDT", 1); simdi = ms(); mum = kirilim()
    analiz(p, "1d", [[simdi // TF["1d"] * TF["1d"] - (len(mum) + 5 - i) * TF["1d"], x.o, x.h, x.l, x.c, x.v] for i, x in enumerate(mum)], simdi)
    assert not p.sonuc


def test_web_sayfasi_ve_api():
    async def f():
        async with TestClient(TestServer(uygulama(dolu_motor(), tara=False))) as c:
            assert "Kripto Radar" in await (await c.get("/")).text()
            j = await (await c.get("/api/liste?profil=gunici&hacim=1000000")).json()
            assert j["satirlar"][0]["coin"] == "ABC" and j["coin"] == 1
            assert (await c.get("/api/liste?profil=x")).status == 400
            assert (await c.post("/api/liste")).status == 405
    asyncio.run(f())


def test_emir_gonderen_kod_yok():
    from pathlib import Path
    kod = "".join(f.read_text() for f in Path("tarayici").glob("*.py"))
    assert not any(x in kod for x in ("create_order", "createOrder", "apiKey", "secret"))


def test_hisse_ve_kopyalar_ayiklanir():
    assert hisse_mi("okx", {"instCategory": "3"}) and not hisse_mi("okx", {"instCategory": "1"})
    assert not hisse_mi("okx", {"instCategory": "4"})
    assert hisse_mi("kucoin", {"market": "Stocks"}) and not hisse_mi("kucoin", {"market": "USDS"})
    assert hisse_mi("mexc", {"conceptPlates": ["Tokenized Stocks"]}) and not hisse_mi("mexc", {"conceptPlates": None})
    assert hisse_mi("gate", {}, ["gstocks", "stocks"]) and not hisse_mi("gate", {}, [])
    t = lambda f: dict(fiyat=f, hacim=9, degisim=0)
    r = esle({"okx": {"ETH/USDT": t(1573), "BETH/USDT": t(1571), "XAUT/USDT": t(4000)}, "mexc": {"GOLD(XAUT)/USDT": t(4001)}})
    assert sorted(p.coin for p in r) == ["ETH", "XAUT"]


def test_tam_ad_yalniz_fiyati_eslesen_borsadan():
    m = Motor(("okx",)); m.adlar = {"gate": {"VVV": "Venice Token"}, "mexc": {"VVV": "Baska"}}
    assert m.tam_ad(Pazar("VVV", "okx", "VVV/USDT", 1, ["gate"])) == "Venice Token"
    assert m.tam_ad(Pazar("VVV", "okx", "VVV/USDT", 1)) == ""


def test_kayma():
    assert abs(kayma_olc({"asks": [[101, 100]], "bids": [[99, 1]]}) - .01) < 1e-9
    assert kayma_olc({"asks": [[100, 5], [110, 100]], "bids": [[100, 1]]}) > .04
    assert kayma_olc({"asks": [[100, 1]], "bids": [[99, 1]]}) == float("inf")
    assert kayma_olc({"asks": [], "bids": []}) == float("inf")


def test_ince_tahta_adayi_dusurur():
    m = dolu_motor(); m.pazarlar[0].kayma = float("inf")
    s = m.liste("gunici", [], "", 0)["satirlar"][0]
    assert s["durum"] == "takip" and s["ince"] and s["kayma"] is None


def test_binance_hisseleri():
    from tarayici.motor import binance_hissesi, hisse_kodlari
    k = hisse_kodlari({"okx": {"XGOOGL", "XCOIN"}, "gate": {"AAPLG", "QQQX"}, "mexc": {"CRCLON"}})
    assert k == {"GOOGL", "COIN", "AAPL", "QQQ", "CRCL"}
    assert binance_hissesi("GOOGLB", k, set()) and binance_hissesi("CRCLB", k, set())
    assert not binance_hissesi("BNB", k, set()) and not binance_hissesi("COINB", k, {"COINB"})


def test_liste_karne_sonucunu_tasir():
    m = dolu_motor()
    m.karne = type("K", (), {"ozet": lambda s: [dict(profil="scalp", dilim="5 dk", biten=349, karli=98, r=-.29, acik=5, gecmis={})], "durum": lambda s: {}})()
    assert m.liste("gunici", [], "", 0)["karne"] == {"5 dk": dict(biten=349, karli=98, r=-.29)}


def test_siralama_ve_favoriler():
    m = Motor(("okx",))
    r = {c: dict(coin=c, hacim=h, degisim=d, durum="takip", puan=1) for c, h, d in (("A", 5e6, 3), ("B", 9e6, -4), ("C", 2e6, 20), ("D", 10, 90), ("E", 3e6, None))}
    m.pazarlar = [Pazar(c, "okx", c + "/USDT", x["hacim"]) for c, x in r.items()]
    m.satir = lambda p, profil: r[p.coin]
    al = lambda **k: [s["coin"] for s in m.liste("gunici", [], "", 1e6, **k)["satirlar"]]
    assert al(sirala="hacim") == ["B", "A", "E", "C"]
    assert al(sirala="yukselen") == ["C", "A"] and al(sirala="dusen") == ["B"]
    assert al(coinler={"D", "A"}) == ["A", "D"] and al(coinler=set()) == []


def test_kacak_hisse():
    from tarayici.motor import kacak_hisse
    k, i = {"SPCX", "TER", "WMT", "TTWO", "MO"}, {"SPCXX", "XTER"}
    assert kacak_hisse("SPCXX", k, i) and kacak_hisse("TTWOON", k, i) and kacak_hisse("TERON", k, i)
    assert not any(kacak_hisse(c, k, i) for c in ("XTER", "WMTX", "MOON", "TON", "SPCX", "BTC"))
