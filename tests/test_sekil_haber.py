import time

from tarayici.haber import coin_haberleri, gecer, rss, sinif
from tarayici.sekil import destek_direnc, donusler, sekiller, yorumla
from tarayici.sinyal import Gosterge, Mum
from tests.test_motor import dolu_motor


def yol(*n, adim=8):
    c = [a + (b - a) * i / adim for a, b in zip(n, n[1:]) for i in range(adim)] + [n[-1]]
    return [Mum(i * 60_000, x, x + .2, x - .2, x, 10) for i, x in enumerate(c)]


def adlar(m, atr=1.0):
    return [a for a, _ in sekiller(m, atr, *donusler(m))]


def test_sekiller():
    assert adlar(yol(20, 10, 15, 10, 17)) == ["Çift dip (boyun aşıldı)"]
    assert adlar(yol(20, 10, 15, 10, 14)) == []
    assert adlar(yol(10, 20, 15, 20, 13)) == ["Çift tepe (boyun kırıldı)"]
    assert "Ters omuz baş omuz (boyun aşıldı)" in adlar(yol(20, 12, 16, 8, 16, 12, 18))
    assert "Yükselen üçgen" in adlar(yol(5, 20, 10, 20, 13, 20, 16, 18))


def test_destek_direnc():
    assert destek_direnc(12, 1, [(1, 15), (9, 15.2)], [(5, 10), (12, 10.1), (20, 3)]) == ((10.05, 2), (15.1, 2))
    assert destek_direnc(12, 1, [], []) == (None, None)


def test_yorum():
    y = yorumla(Gosterge(yol(50, 100, adim=80)), "1h")
    assert y["gosterge"][0][3] == 1 and len(y["gosterge"]) == 6
    d = yorumla(Gosterge(yol(100, 50, adim=80)), "1h")
    assert d["genel"] == "olumsuz" and yorumla(Gosterge(yol(1, 2)), "1h") is None


def test_eslesme():
    assert not gecer("PLAY", "", "Closed the Deposit Service of PLAY AI (PLAI)")
    assert gecer("SOL", "Solana", "SOL Strategies has sold 35%") and gecer("SOL", "Solana", "Why Solana fell")
    assert not gecer("O", "o1.exchange", "O what a day") and gecer("O", "", "Listing of X (O)")
    assert not gecer("SOL", "", "SOLV rises") and not gecer("ETF", "", "New ETF approved") and not gecer("NEAR", "", "Bitcoin nears top")


def test_duyurular():
    b = lambda t, ts, k="okx": dict(kaynak=k, tur="duyuru", baslik=t, url="https://x", ts=int(time.time() * 1000) - 60_000 + ts)
    h = [b("Deposits resumed for ABC", 3), b("Suspended ABC withdrawals", 2), b("OKX to delist ABC and DEF spot trading pairs", 1)]
    l, kalkan, durdu = coin_haberleri("ABC", "", {"okx"}, h)
    assert len(l) == 3 and kalkan == {"okx"} and durdu == set()
    assert coin_haberleri("ABC", "", {"okx"}, h[1:])[2] == {"okx"} and coin_haberleri("ABC", "", {"gate"}, h) == ([], set(), set())
    assert sinif("KuCoin Futures Will Delist the FLEXUSDT Perpetual Contract") is None


def test_rss():
    x = "<rss><channel><item><title><![CDATA[Bitcoin up]]></title><link>https://a</link><pubDate>Fri, 25 Dec 2026 06:45:19 +0000</pubDate></item></channel></rss>"
    assert rss("K", x)[0]["baslik"] == "Bitcoin up"


def test_kaldirilan_coin_aday_olmaz():
    m = dolu_motor(); p = m.pazarlar[0]
    assert m.satir(p, "gunici")["durum"] == "guclu" and m.satir(p, "gunici")["okuma"]
    p.kalkan = {"gate"}; assert m.satir(p, "gunici")["durum"] == "guclu"
    p.kalkan = {"okx"}; assert m.satir(p, "gunici")["durum"] == "takip"
