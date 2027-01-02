import math
import random

import pytest

from tarayici.karne import Karne
from tarayici.sikisma import GEC, Sikisma, atr_dizisi, incele, tara
from tarayici.sinyal import MALIYET
from tarayici.trend import GUN

G0 = 20_820
T0 = G0 * GUN + 180_000
FIYAT = dict(BTC=50_000.0, A=10.0, B=20.0, C=5.0)


def seri(sikisik=True, patlama=0.0, hacim=1.0, n=300, son=G0 - 1, tohum=1):
    """Önce oynak; sikisik ise son 30 gün durgun. Son mum `patlama` kadar yükselir, hacmi `hacim` katıdır."""
    r, c, out = random.Random(tohum), 100.0, []
    for i in range(n):
        o = c
        c *= math.exp(r.gauss(0, 0.002 if sikisik and i >= n - 30 else 0.04))
        if i == n - 1:
            c = o * (1 + patlama)
        out.append(((son - n + 1 + i) * GUN, o, max(o, c) * 1.001, min(o, c) * 0.999, c, 1e6 * (hacim if i == n - 1 else 1)))
    return out


def bot():
    return Sikisma(Karne(":memory:").db)


def mumlar(*son, n=250, gun=G0):
    """ATR'si 1 olan düz seri, sonunda verilen (açılış, yüksek, düşük, kapanış) mumları; son mum gun - 1 günündedir."""
    hepsi = [(10.0, 10.5, 9.5, 10.0)] * n + list(son)
    return [((gun - len(hepsi) + i) * GUN, *m, 1e6) for i, m in enumerate(hepsi)]


def test_yalniz_sikisma_hacim_ve_kirilim_birlikteyse_sinyal():
    assert incele(seri(patlama=0.05, hacim=3))[0]
    assert not incele(seri(patlama=0.05))[0]                     # hacim yok
    assert not incele(seri(patlama=-0.05, hacim=3))[0]           # aşağı kırılım
    assert not incele(seri(sikisik=False, patlama=0.3, hacim=3))[0]  # sıkışma yok
    kirildi, suruyor, ust, kat = incele(seri(patlama=0.0))
    assert not kirildi and suruyor and ust > seri()[-1][4] and kat == pytest.approx(1)


def test_tarama_btc_eth_ve_yeni_coini_almaz():
    patlayan = seri(patlama=0.05, hacim=3)
    veri = {c: patlayan for c in ("BTC", "ETH", "A")} | {"YENI": patlayan[-150:]} | {f"X{i}": seri(sikisik=False, tohum=i + 5) for i in range(46)}
    kirilan, sikisan = tara(veri, G0)
    assert kirilan == [("A", pytest.approx(atr_dizisi(patlayan)[-1]))] and not {"BTC", "ETH", "YENI"} & {c for c, *_ in sikisan}
    assert tara({c: veri[c] for c in list(veri)[:30]}, G0) is None


def test_yuzde_bir_risk_yuzde_yirmi_sinir_ve_nakit():
    b = bot()
    b.guncelle(([("A", 1.0), ("B", 0.1)], []), {}, FIYAT, T0, 985.0, 999.0)
    k = b.coinler()
    assert k["A"]["stop"] == 7 and k["A"]["adet"] * 3 == pytest.approx(10)          # stop olursa paranın %1'i gider
    assert k["B"]["adet"] * 20 == pytest.approx(200, rel=1e-3)                      # stop yakın: en çok %20
    b.guncelle(([("C", 1.0)], []), {}, FIYAT, T0 + 5, 985.0, 999.0)
    assert "C" not in b.coinler()                                                   # aynı gün ikinci karar yok
    r = b.rapor(FIYAT)
    assert r["nakit"] == pytest.approx(1000 - sum(c["maliyet"] for c in r["coinler"])) and r["karar"]["alinan"] == ["A", "B"]
    y = b.yaris(FIYAT, 1083.5, 999.0, r["toplam"])
    assert y["trend"] == pytest.approx(1100) and y["secici"] == pytest.approx(1000) and y["sikisma"] == r["toplam"]
    cok = bot()
    cok.guncelle(([(f"S{i}", 0.01) for i in range(9)], []), {}, FIYAT | {f"S{i}": 10.0 for i in range(9)}, T0, 1.0, 1.0)
    assert len(cok.coinler()) == 5 and cok.hesap()["nakit"] >= 0


def test_canli_stop_gercek_fiyattan_satar():
    b = bot()
    b.guncelle(([("A", 1.0)], []), {}, FIYAT, T0, 985.0, 999.0)
    once = b.coinler()["A"]
    b.stop_bak({"A": 7.01}, T0 + 1); b.stop_bak({"A": None}, T0 + 2); b.stop_bak({}, T0 + 3)
    assert "A" in b.coinler()
    b.stop_bak({"A": 6.9}, T0 + 4)
    r = b.rapor(FIYAT)
    assert not r["coinler"] and r["biten"] == 1 and r["karli"] == 0 and r["son"][0]["fiyat"] == 6.9
    assert r["nakit"] == pytest.approx(1000 - once["maliyet"] + once["adet"] * 6.9 * (1 - MALIYET))


def test_stop_yukselir_ama_dusmez():
    b = bot()
    b.guncelle(([("A", 1.0)], []), {}, FIYAT, T0, 985.0, 999.0)
    m = mumlar((10, 15, 9.9, 15), gun=G0 + 1)
    b.guncelle(([], []), {"A": m}, FIYAT, T0 + GUN, 985.0, 999.0)
    s1 = b.coinler()["A"]["stop"]
    assert s1 == pytest.approx(15 - 3 * atr_dizisi(m)[-1]) and s1 > 7
    b.guncelle(([], []), {"A": mumlar((10, 15, 9.9, 15), (15, 22, 14, 14.5), gun=G0 + 2)}, FIYAT, T0 + 2 * GUN, 985.0, 999.0)
    assert b.coinler()["A"]["stop"] == s1  # oynaklık arttı, zirve aynı: stop geri inmez


def test_kacan_stop_gunluk_mumdan_yakalanir_ve_kalkan_coin_satilir():
    b = bot()
    b.guncelle(([("A", 1.0), ("C", 1.0)], []), {}, FIYAT, T0, 985.0, 999.0)
    # İki gün kapalı kaldı: A ikinci gün stopun altında açılmış, C artık işlem görmüyor.
    veri = {"A": mumlar((10, 10.5, 9.5, 10), (6, 11, 5, 11), gun=G0 + 2), "C": mumlar(gun=G0 + 1)}
    b.guncelle(([], []), veri, FIYAT | {"C": 18.0}, T0 + 2 * GUN, 985.0, 999.0)
    assert {k["coin"]: k["fiyat"] for k in b.rapor(FIYAT)["son"] if k["kar"] is not None} == {"A": 6, "C": 18.0} and not b.coinler()


def test_gec_kalan_sinyal_alinmaz():
    b = bot()
    b.guncelle(([("A", 1.0)], [("C", 0.02, 1.1)]), {}, FIYAT, G0 * GUN + GEC + 1, 985.0, 999.0)
    r = b.rapor(FIYAT)
    assert not r["coinler"] and r["karar"]["gec"] and r["karar"]["kirilan"] == ["A"] and r["karar"]["sikisan"] == [["C", 0.02, 1.1]] and not b.bekliyor(G0)
