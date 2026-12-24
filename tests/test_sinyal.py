import pytest
from tarayici.sinyal import *


def seri(kapanislar, v=10.0, dilim="1h"):
    out, once = [], kapanislar[0]
    for i, c in enumerate(kapanislar):
        out.append(Mum(i * TF[dilim], once, max(once, c) + .5, min(once, c) - .5, c, v)); once = c
    return out


YATAY = [100 + i * .1 for i in range(60)] + [106 + (i % 2) * .3 for i in range(20)]


def kirilim(v=30.0):
    m = seri(YATAY)
    return m + [Mum(m[-1].ts + TF["1h"], m[-1].c, 109, 105.8, 108.5, v)]


def test_kirilim_seviyeleri():
    m = kirilim(); s = seviye(Gosterge(m), len(m) - 1)
    assert s.alim == 108.5
    r = s.alim - s.stop
    assert s.stop < s.alim < s.hedef1 < s.hedef2
    assert s.hedef1 == pytest.approx(s.alim + 2 * r) and s.hedef2 == pytest.approx(s.alim + 3 * r)
    assert 1.2 <= s.oran < 2


def test_hacimsiz_kirilim_yok():
    m = kirilim(10.0)
    assert seviye(Gosterge(m), len(m) - 1) is None


def test_dusus_trendinde_alim_yok():
    m = seri([200 - i for i in range(80)]) 
    m.append(Mum(m[-1].ts + TF["1h"], 121, 135, 120, 134, 99))
    assert seviye(Gosterge(m), len(m) - 1) is None and not Gosterge(m).yukselis()


def test_gelecek_gecmis_sinyali_degistirmez():
    m = kirilim(); i = len(m) - 1
    ek = m + seri([1.0] * 5)
    assert seviye(Gosterge(m), i) == seviye(Gosterge(ek), i)


def test_maliyet_kucuk_stopu_eler():
    assert net_oran(100, 99, 102) < 1.35
    assert net_oran(100, 99.8, 100.4) < 0.3


def test_duzenle_acik_mumu_atar_boslugu_doldurur():
    d = TF["1m"]
    m = duzenle([[0, 1, 2, 1, 2, 5], [3 * d, 3, 3, 3, 3, 1], [4 * d, 9, 9, 9, 9, 9]], "1m", 4 * d + 1)
    assert [x.ts // d for x in m] == [0, 1, 2, 3] and m[1].c == 2 and m[1].v == 0


def test_birlestir_eksik_grubu_kullanmaz():
    m = birlestir(seri([1, 2, 3, 4, 5, 6, 7], dilim="5m"), "15m", "5m")
    assert len(m) == 2 and m[0].c == 3 and m[1].o == 3 and m[1].v == 30


def test_cok_uzak_stop_elenir():
    m = [Mum(x.ts, *(x[1:5]), x.v) for x in kirilim()]
    m[-3] = m[-3]._replace(l=60.0); m[-2] = m[-2]._replace(l=60.0)
    assert seviye(Gosterge(m), len(m) - 1) is None


def test_kisa_gecmis():
    m = seri([1.0] * 10)
    assert seviye(Gosterge(m), 9) is None and not Gosterge(m).yukselis()


def test_degerlendir_guclu_ve_puan_toplami():
    g = Gosterge(kirilim()); a = degerlendir(g, g)
    assert a.durum == "guclu" and a.tetik and a.seviye.alim == 108.5
    assert a.puan == sum(x[1] for x in a.puanlar) <= 100 == sum(x[2] for x in a.puanlar)


def test_kirilim_izlenirken_alim_mevcut_fiyatin_ustunde():
    m = kirilim()[:-2]; g = Gosterge(m); a = degerlendir(g, g)
    assert a.durum in ("kirilim", "takip") and not a.tetik
    assert a.seviye.alim == max(x.h for x in m[-21:-1]) > m[-1].c


def test_dususte_seviye_gosterilmez():
    g = Gosterge(seri([200 - i for i in range(80)])); a = degerlendir(g, g)
    assert a.durum == "uygun_degil" and a.seviye is None and a.puan < 50
