from tarayici.kontrol import siniflandir

DK = 60_000
K = dict(alim=100.0, stop=98.0, hedef=104.0, dilim="1 dk", acilis_ts=0)


def s(*mum, simdi=10 * DK):
    return siniflandir(K, [[i * DK, 100, h, l, c, 1] for i, (h, l, c) in enumerate(mum)], simdi)[0]


def test_siniflar():
    assert s((101, 99, 100), (104, 100, 104), (104, 97, 98)) == "dogru"
    assert s((103, 99, 100), (103, 98, 99), (105, 99, 104)) == "yanlis"
    assert s((105, 97, 100)) == "yanlis"  # aynı mumda ikisi: stop sayılır
    assert s((102, 99, 101)) == "yakin"
    assert s((101, 99, 100)) == "bekliyor"
    assert s() == "veri yok"


def test_sure_dolunca():
    assert s(*[(101, 99, 100.8)] * 48, simdi=60 * DK) == "yakin"
    assert s(*[(101, 99, 99.5)] * 48, (105, 99, 104), simdi=60 * DK) == "yanlis"
