"""Herkese açık borsa duyuruları ve haber başlıkları; coinlerle eşleştirme."""
import re
import time
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

RSS = {"CoinDesk": "https://www.coindesk.com/arc/outboundfeeds/rss/", "Cointelegraph": "https://cointelegraph.com/rss"}
OKX = "https://www.okx.com/api/v5/support/announcements?annType="
KUCOIN = "https://api.kucoin.com/api/v3/announcements?lang=en_US&pageSize=50"
GUN = 86_400_000
DURDU_SURE = 7 * GUN  # daha eski durdurma duyurusu uyarı sayılmaz
SAKLA = {"duyuru": 30 * GUN, "haber": 4 * GUN}
# Coin kısaltması ya da adı gibi görünen sıradan sözcükler
KISALTMA = set("ETF SEC CEO USA FED IPO NFT CPI GDP API DAO NYSE APR APY GENIUS AMA FAQ VIP KYC USD EUR THE NEW NOT ALL FOR AND CFTC DEX CEX".split())
SOZCUK = set("Midnight Story Movement Render Stacks Flow Optimism Gravity Orange Plasma Pearl Power Babylon Falcon Sonic Space Particle".split())


def okx(j):
    return [dict(kaynak="okx", tur="duyuru", baslik=d["title"], url=d["url"], ts=int(d["pTime"])) for x in j["data"] for d in x["details"]]


def kucoin(j):
    return [dict(kaynak="kucoin", tur="duyuru", baslik=d["annTitle"], url=d["annUrl"], ts=int(d["cTime"])) for d in j["data"]["items"]]


def rss(ad, metin):
    out = []
    for x in ET.fromstring(metin).iter("item"):
        baslik, url, tarih = (x.findtext(k) or "" for k in ("title", "link", "pubDate"))
        if baslik and tarih:
            out.append(dict(kaynak=ad, tur="haber", baslik=baslik.strip(), url=url.strip(), ts=int(parsedate_to_datetime(tarih).timestamp() * 1000)))
    return out


def sinif(baslik):
    b = baslik.lower()
    if re.search(r"futures|perpetual|margin|contract", b):
        return None  # yalnız spot izliyoruz
    if re.search(r"\bdelist", b):
        return "kaldirma"
    if re.search(r"deposit|withdraw", b):
        if re.search(r"resum|enabled|re-?open|restor", b):
            return "acildi"
        if re.search(r"disabl|suspend|halt|pause|clos", b):
            return "durdu"
    return "duyuru"


def gecer(coin, ad, baslik):
    """Başlık bu coinden söz ediyor mu? Kısa ya da sıradan adlarda yalnız (COIN) / $COIN kabul edilir."""
    if f"({coin})" in baslik or re.search(rf"\${re.escape(coin)}\b", baslik):
        return True
    tam = lambda x: re.search(rf"(?<![\w$.-]){re.escape(x)}(?![\w-])", baslik)
    # Başlık coinleri parantezde sayıyorsa düz geçen sözcük coin kısaltması değildir: "PLAY AI (PLAI)"
    if not re.search(r"\([A-Z0-9]{2,}\)", baslik) and len(coin) >= 3 and coin.isupper() and coin not in KISALTMA and coin in baslik and tam(coin):
        return True
    return bool(ad) and len(ad) >= 5 and ad not in SOZCUK and ad in baslik and bool(tam(ad))


def coin_haberleri(coin, ad, borsalar, haberler):
    """-> (haberler, kaldırılan borsalar, yatırma/çekmenin durduğu borsalar); haberler yeniden eskiye sıralı gelmeli."""
    liste, kalkan, durum, simdi = [], set(), {}, time.time() * 1000
    for h in haberler:
        if (h["tur"] == "duyuru" and h["kaynak"] not in borsalar) or not gecer(coin, ad, h["baslik"]):
            continue
        s = sinif(h["baslik"]) if h["tur"] == "duyuru" else "haber"
        if s is None:
            continue
        if s == "kaldirma":
            kalkan.add(h["kaynak"])
        elif s in ("durdu", "acildi") and simdi - h["ts"] < DURDU_SURE:
            durum.setdefault(h["kaynak"], s)  # en yenisi geçerli
        liste.append({k: h[k] for k in ("kaynak", "baslik", "url", "ts")} | {"sinif": s})
    return liste[:5], kalkan, {b for b, s in durum.items() if s == "durdu"}


async def topla(oturum, eski=()):
    """Bütün kaynakları çeker; ulaşılamayan kaynağın eski kayıtları korunur. -> (haberler, hatalı kaynaklar)"""
    async def json_al(url):
        async with oturum.get(url) as r:
            r.raise_for_status()
            return await r.json(content_type=None)

    async def metin_al(url):
        async with oturum.get(url) as r:
            r.raise_for_status()
            return await r.text()
    isler = {"okx": lambda: _hepsi(json_al, okx, [OKX + t for t in ("announcements-delistings", "trading-updates-us-aus")]),
             "kucoin": lambda: _hepsi(json_al, kucoin, [KUCOIN, KUCOIN + "&annType=delistings"]),
             **{ad: (lambda ad=ad, u=u: _rss(metin_al, ad, u)) for ad, u in RSS.items()}}
    out, hata = [], []
    for ad, is_ in isler.items():
        try:
            out += await is_()
        except Exception as e:
            hata.append(f"{ad} ({type(e).__name__})")
            out += [h for h in eski if h["kaynak"] == ad]
    simdi = time.time() * 1000
    tek = {h["url"]: h for h in out if h["url"].startswith("https://") and simdi - h["ts"] < SAKLA[h["tur"]]}
    return sorted(tek.values(), key=lambda h: -h["ts"]), hata


async def _hepsi(al, cevir, urller):
    return [h for u in urller for h in cevir(await al(u))]


async def _rss(al, ad, url):
    return rss(ad, await al(url))
