"""Borsalardan herkese açık veriyi toplar ve değerlendirir. Emir gönderen kod yoktur."""
import asyncio
import logging
import re
import time
from collections import Counter
from dataclasses import dataclass, field

import aiohttp
import ccxt
import ccxt.async_support as ccxta

from . import bot as sanal_bot, haber, secici, sikisma, trend
from .cuzdan import Red
from .karne import dilim_sec
from .sekil import yorumla
from .sinyal import GECMIS, PROFIL, TF, TF_AD, Gosterge, birlestir, degerlendir, duzenle

log = logging.getLogger("tarayici")
BORSALAR = ("binance", "bybit", "okx", "kucoin", "gate", "mexc")
CEKILEN = {"1d": ("1d",), "1h": ("1h", "4h"), "5m": ("5m", "15m"), "1m": ("1m",)}
SABIT = set("USDT USDC DAI FDUSD TUSD USDP USDD BUSD PYUSD USDE USD1 USDS RLUSD EURT EURC EUR GBP TRY BRL AEUR EURI EURR USDQ USDR USTC XUSD BFUSD USDG USDF USDY".split())
# ETH/BTC/SOL'ü izleyen türev tokenlar: ayrı fırsat değiller, adları da asıl coinle karışıyor.
KOPYA = set("BETH WBETH STETH WSTETH WEETH EETH CBETH RETH METH CMETH EZETH RSETH GTETH WETH WBTC CBBTC SBTC GTBTC "
            "SOLVBTC LBTC TBTC JITOSOL MSOL OKSOL BNSOL BBSOL GTSOL MXSOL JUPSOL".split())
HISSE = {"stocks", "indices", "forex", "commodities"}  # Gate'in kategori adları
KALDIRACLI = re.compile(r"\d[LS]$")
FIYAT_FARKI = 0.03
KARNE_HACIM = 1e6  # panelin varsayılan süzgeciyle aynı
ALIM_USDT = 1000      # tahta derinliği bu tutarla ölçülür
AZAMI_KAYMA = 0.003   # bundan ince tahtada coin aday sayılmaz (test her yönde %0,05 varsayar)
SIRA = {"guclu": 0, "kirilim": 1, "takip": 2, "uygun_degil": 3}
ms = lambda: int(time.time() * 1000)


@dataclass(eq=False)
class Pazar:
    coin: str
    borsa: str
    sembol: str
    hacim: float
    diger: list = field(default_factory=list)  # aynı coinin bulunduğu öteki borsalar
    son: dict = field(default_factory=dict)      # çekilen dilim -> son başarılı analiz (ms)
    sira: dict = field(default_factory=dict)     # çekilen dilim -> bir sonraki istek zamanı (ms)
    trend: dict = field(default_factory=dict)    # dilim -> Gosterge
    kayma: float | None = None                   # ALIM_USDT'lik alımın orta fiyattan sapması; inf: tahta yetmiyor
    kayma_ts: int = 0
    haber: list = field(default_factory=list)
    kalkan: set = field(default_factory=set)     # kaldırma duyurusu yapan borsalar
    durdu: set = field(default_factory=set)      # yatırma/çekmeyi durduran borsalar
    sonuc: dict = field(default_factory=dict)    # (profil, dilim) -> kayıt


def hisse_mi(borsa, info, kategori=()):
    """Borsanın kendi işaretine göre hisse, endeks ya da döviz tokenı mı?"""
    if borsa == "okx":
        return info.get("instCategory") not in (None, "", "1", "4")  # 1 kripto, 4 altın
    if borsa == "kucoin":
        return info.get("market") == "Stocks"
    if borsa == "mexc":
        return "Tokenized Stocks" in (info.get("conceptPlates") or ())
    if borsa == "bybit":
        return info.get("symbolType") == "xstocks"
    return bool(HISSE & set(kategori))


def hisse_kodlari(isaretli):
    """{borsa: işaretli hisse tokenları} -> hisse kodları: XAAPL (okx), AAPLX/AAPLON/AAPLG (diğerleri) -> AAPL"""
    out = {c[1:] for c in isaretli.get("okx", ()) if c.startswith("X")}
    for borsa, coinler in isaretli.items():
        if borsa != "okx":
            out |= {re.sub(r"(ON|X|G)$", "", c) for c in coinler if re.search(r"(ON|X|G)$", c)}
    return {k for k in out if len(k) >= 2}


def binance_hissesi(coin, kodlar, kriptolar):
    """Binance hisse tokenları kod + B biçimindedir (AAPLB); başka borsada kripto olarak bulunan coin sayılmaz."""
    return coin.endswith("B") and coin[:-1] in kodlar and coin not in kriptolar


def kacak_hisse(coin, kodlar, isaretliler):
    """Bu borsada işaretsiz kalmış hisse tokenı: kod + X başka borsada hisse işaretliyse, kod + ON her durumda."""
    x = re.fullmatch(r"(\w{2,}?)(ON|X)", coin)
    return bool(x) and x[1] in kodlar and (coin in isaretliler or x[2] == "ON" and len(x[1]) >= 3)


def esle(tickerlar):
    """{borsa: {sembol: ticker}} -> analiz edilecek pazarlar (coin başına en hacimli borsa)."""
    adaylar = {}
    for borsa, ts in tickerlar.items():
        for sembol, t in ts.items():
            coin = sembol.split("/")[0]
            if x := re.fullmatch(r"\w+\((\w+)\)", coin):  # MEXC: GOLD(XAUT)
                coin = x[1]
            if coin in SABIT or coin in KOPYA or KALDIRACLI.search(coin) or not t["fiyat"] or not t["hacim"]:
                continue
            adaylar.setdefault(coin, []).append((t["hacim"], borsa, sembol, t["fiyat"]))
    out = []
    for coin, liste in adaylar.items():
        gruplar = []  # aynı adı taşıyan farklı coinleri fiyatından ayır
        for hacim, borsa, sembol, fiyat in sorted(liste, reverse=True):
            for ref, p in gruplar:
                if abs(fiyat / ref - 1) <= FIYAT_FARKI:
                    p.diger.append(borsa)
                    break
            else:
                gruplar.append((fiyat, Pazar(coin, borsa, sembol, hacim)))
        out += [p for _, p in gruplar]
    return out


def kayma_olc(tahta, tutar=ALIM_USDT):
    """Piyasa emriyle alımın orta fiyattan ne kadar pahalıya geleceği (oran)."""
    satis, alis = tahta["asks"], tahta["bids"]
    if not satis or not alis:
        return float("inf")
    kalan, adet = tutar, 0.0
    for fiyat, miktar, *_ in satis:
        harca = min(kalan, fiyat * miktar)
        adet, kalan = adet + harca / fiyat, kalan - harca
        if kalan <= 0:
            return tutar / adet / ((satis[0][0] + alis[0][0]) / 2) - 1
    return float("inf")


def analiz(p, dilim, ham, simdi):
    """Yeni çekilen mumlarla ilgili bütün profilleri günceller."""
    temel = duzenle(ham, dilim, simdi)
    for d in reversed(CEKILEN[dilim]):  # önce büyük dilim: küçüğün trend süzgeci o
        mumlar = temel if d == dilim else birlestir(temel, d, dilim)
        # Uzun süredir işlem görmeyen piyasanın eski mumu güncel sanılmasın.
        if not mumlar or simdi - mumlar[-1].ts > 3 * TF[d]:
            mumlar = []
        g = Gosterge(mumlar) if mumlar else None
        if any(d == t for _, t in PROFIL.values()):
            p.trend[d] = g and g.kisalt()
        okuma = yorumla(g, d) if g and p.hacim >= KARNE_HACIM / 2 else None
        for profil, (dilimler, t) in PROFIL.items():
            if d in dilimler:
                p.sonuc.pop((profil, d), None)
                tg = p.trend.get(t)
                if g and tg and simdi - tg.m[-1].ts <= 3 * TF[t]:
                    k = _en_taze(g, tg)
                    if k:
                        a, yas = k
                        p.sonuc[profil, d] = dict(aday=a, yas=yas, ts=mumlar[-1].ts + TF[d],
                                                  seri=[m.c for m in mumlar[-40:]], okuma=okuma)


def _en_taze(g, tg):
    """Son 3 mumda oluşmuş ve hâlâ geçerli alım varsa onu, yoksa son mumun durumunu verir."""
    for yas in range(3):
        a = degerlendir(g, tg, -1 - yas)
        if a and a.tetik:
            s, sonra = a.seviye, g.m[len(g.m) - yas:]
            if s and not any(m.l <= s.stop or m.h >= s.hedef1 for m in sonra):
                return a, yas
            break  # sonuçlanmış sinyali yeniden gösterme
    a = degerlendir(g, tg)
    return (a, 0) if a else None


def sonraki_isler(pazarlar, simdi, n):
    """En gecikmiş istekler. Pazar başına tek iş: üst dilim (trend) alttan önce gelsin."""
    isler = []
    for p in pazarlar:
        yeni = next((d for d in CEKILEN if d not in p.sira), None)
        if yeni:
            isler.append(((1, p.hacim), p, yeni))
            continue
        oran, d = max(((simdi - p.sira[d]) / TF[d], d) for d in CEKILEN)
        if oran > 0:
            isler.append(((0, oran * (3 if p.hacim >= 1e6 else 1)), p, d))
    isler.sort(key=lambda x: x[0], reverse=True)
    return [(p, d) for _, p, d in isler[:n]]


class Motor:
    def __init__(self, borsalar=BORSALAR, karne=None, cuzdan=None):
        self.borsalar, self.karne, self.cuzdan = borsalar, karne, cuzdan
        self.bot = cuzdan and sanal_bot.Bot(cuzdan)
        self.trend, self._trend_sira = cuzdan and trend.Trend(cuzdan.db), 0
        self.secici, self.sikisma = (secici.Secici(cuzdan.db), sikisma.Sikisma(cuzdan.db)) if cuzdan else (None, None)
        self.ex, self.ticker, self.hata, self.zaman = {}, {}, {}, {}
        self.haberler, self.haber_hata = [], []
        self.adlar, self.kategori = {}, {}  # {borsa: {coin: tam ad}}, {borsa: {coin: [kategori]}}
        self.isaretli = {}  # {borsa: borsanın hisse diye işaretlediği coinler}
        self.pazarlar, self.aktif, self.eslendi = [], (), 0

    def baglan(self, ad):
        ex = getattr(ccxta, ad)({
            "enableRateLimit": True, "timeout": 15000, "aiohttp_trust_env": True,
            "options": {"defaultType": "spot", "fetchCurrencies": False, "fetchMargins": False, "fetchMarkets": {
                "types": {"spot": True} if ad == "mexc" else ["spot"], "fetchTickersFees": False}}})
        ex.has["fetchCurrencies"] = False
        return ex

    async def calis(self):
        try:
            await asyncio.gather(*(self._fiyatlar(b) for b in self.borsalar), *(self._mumlar(b) for b in self.borsalar), self._tahtalar(), self._haberler(), self._karne(), self._gunluk_botlar())
        finally:
            await asyncio.gather(*(e.close() for e in self.ex.values()), return_exceptions=True)

    async def _tanimlar(self, ad, ex):
        """Coinlerin tam adları ve Gate'in hisse işaretleri."""
        if ad == "gate":  # hata yukarı çıksın: işaretler olmadan hisseler listeye karışır
            cur = await ex.publicSpotGetCurrencies()
            self.adlar[ad] = {c["currency"]: c.get("name") for c in cur}
            self.kategori[ad] = {c["currency"]: c.get("category") or () for c in cur}
        elif ad == "mexc":
            self.adlar[ad] = {m["base"]: m["info"].get("fullName") for m in ex.markets.values()}
        elif ad == "kucoin":
            try:
                cur = (await ex.publicGetCurrencies())["data"]
                self.adlar[ad] = {c["currency"]: c.get("fullName") for c in cur}
            except Exception as e:
                log.warning("kucoin coin adları alınamadı: %s", type(e).__name__)

    def tam_ad(self, p):
        # Yalnız fiyatı eşleşen borsalara bak: aynı kısaltma başka yerde başka coin olabilir.
        for b in ("gate", "kucoin", "mexc"):
            if b == p.borsa or b in p.diger:
                ad = (self.adlar.get(b, {}).get(p.coin) or "").strip()
                if ad and ad.upper() != p.coin.upper():
                    return ad
        return ""

    async def _fiyatlar(self, ad):
        ex, yuklendi = self.ex.setdefault(ad, self.baglan(ad)), 0
        while True:
            bekle = 30
            try:
                if time.time() - yuklendi > 3600:
                    await ex.load_markets(True)
                    await self._tanimlar(ad, ex)
                    self.isaretli[ad] = {m["base"] for m in ex.markets.values() if hisse_mi(ad, m["info"], self.kategori.get(ad, {}).get(m["base"], ()))}
                    yuklendi = time.time()
                ts = await ex.fetch_tickers()
                self.ticker[ad] = {
                    s: dict(fiyat=t.get("last"), hacim=t.get("quoteVolume") or 0, degisim=t.get("percentage"))
                    for s, t in ts.items()
                    if (m := ex.markets.get(s)) and m.get("spot") and m["quote"] == "USDT" and m.get("active") is not False
                    and not hisse_mi(ad, m["info"], self.kategori.get(ad, {}).get(m["base"], ()))}
                self.zaman[ad] = time.time()
                self.hata.pop(ad, None)
            except Exception as e:
                metin = str(e)
                bolge = " 451 " in metin or "restricted location" in metin or "block access from your country" in metin
                self.hata[ad] = "sunucunun bulunduğu bölgeye kapalı" if bolge else f"bağlantı hatası ({type(e).__name__})"
                log.warning("%s: %s", ad, self.hata[ad])
                bekle = 600 if bolge else 60
            self._esle()
            await asyncio.sleep(bekle)

    def _esle(self):
        aktif = tuple(b for b in self.borsalar if time.time() - self.zaman.get(b, 0) < 180)
        if aktif == self.aktif and time.time() - self.eslendi < 3600:
            return
        eski = {(p.borsa, p.sembol): p for p in self.pazarlar}
        tick = {b: self.ticker[b] for b in aktif}
        kodlar, isaretliler = hisse_kodlari(self.isaretli), set().union(*self.isaretli.values())
        tick = {b: {s: t for s, t in ts.items() if not kacak_hisse(s.split("/")[0], kodlar, isaretliler)} for b, ts in tick.items()}
        if "binance" in tick:
            kripto = {s.split("/")[0] for b, t in tick.items() if b != "binance" for s in t}
            tick["binance"] = {s: t for s, t in tick["binance"].items() if not binance_hissesi(s.split("/")[0], kodlar, kripto)}
        yeni = esle(tick)
        for i, p in enumerate(yeni):
            if o := eski.get((p.borsa, p.sembol)):  # analizleri koru
                o.hacim, o.diger = p.hacim, p.diger
                yeni[i] = o
        self.pazarlar, self.aktif, self.eslendi = yeni, aktif, time.time()

    async def _mumlar(self, ad):
        while True:
            isler = sonraki_isler([p for p in self.pazarlar if p.borsa == ad], ms(), 30)
            if not isler:
                await asyncio.sleep(1)
                continue
            r = await asyncio.gather(*(self._cek(p, d) for p, d in isler))
            if any(r):  # hız sınırına yaklaşıldı ya da borsa yanıt vermiyor
                await asyncio.sleep(10)

    async def _cek(self, p, d):
        try:
            ham = await self.ex[p.borsa].fetch_ohlcv(p.sembol, d, limit=120 if d == "1m" else 300)
            simdi = ms()
            analiz(p, d, ham, simdi)
            p.son[d] = simdi
            p.sira[d] = (simdi // TF[d] + 1) * TF[d] + 2000
        except Exception as e:
            p.sira[d] = ms() + max(60_000, TF[d] // 4)
            for anahtar in [k for k in p.sonuc if k[1] in CEKILEN[d]]:
                p.sonuc.pop(anahtar)
            log.debug("%s %s %s: %s", p.borsa, p.sembol, d, e)
            return isinstance(e, ccxt.NetworkError)

    # --- tahta derinliği ---

    async def _tahtalar(self):
        while True:
            await asyncio.sleep(5)
            simdi = ms()
            isler = [p for p in self.pazarlar if p.borsa in self.aktif and p.hacim >= KARNE_HACIM / 2
                     and simdi - p.kayma_ts > 120_000
                     and any(k["aday"].durum in ("guclu", "kirilim") for k in list(p.sonuc.values()))]
            await asyncio.gather(*map(self._tahta, isler[:40]))

    async def _tahta(self, p):
        p.kayma_ts = ms()
        try:
            p.kayma = kayma_olc(await self.ex[p.borsa].fetch_order_book(p.sembol, 100))
        except Exception as e:
            p.kayma = None  # ölçülemeyen coin karneye yazılmaz
            log.debug("%s %s tahta: %s", p.borsa, p.sembol, e)

    # --- haber ve duyurular ---

    async def _haberler(self):
        sure = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession(trust_env=True, timeout=sure, headers={"User-Agent": "kripto-radar/1.0"}) as oturum:
            while True:
                try:
                    self.haberler, self.haber_hata = await haber.topla(oturum, self.haberler)
                    if self.haber_hata:
                        log.warning("haber alınamadı: %s", ", ".join(self.haber_hata))
                    self.haberleri_dagit()
                except Exception:  # haber arızası taramayı durdurmasın
                    log.exception("haberler işlenemedi")
                await asyncio.sleep(600 if self.pazarlar else 30)

    def haberleri_dagit(self):
        for p in self.pazarlar:
            p.haber, p.kalkan, p.durdu = haber.coin_haberleri(p.coin, self.tam_ad(p), {p.borsa, *p.diger}, self.haberler)

    # --- karne ---

    async def _karne(self):
        sayac = 0
        while self.karne:
            await asyncio.sleep(10)
            try:
                self.sinyalleri_kaydet()
                if self.trend:
                    await self.trend_adim()
                    self.sikisma.stop_bak({c: self.fiyat("binance", c + "/USDT") for c in self.sikisma.coinler()}, ms())
                sayac += 1
                if sayac % 12 == 0:
                    await self.acik_sinyalleri_izle()
                    if self.cuzdan:
                        await self.acik_sinyalleri_izle(self.cuzdan)
                    if self.trend:
                        self.trend.gun_yaz(self.trend_fiyat(), ms())
                        f = self.gunluk_fiyat()
                        self.secici.gun_yaz(f, ms())
                        self.sikisma.gun_yaz(f, ms())
            except Exception:  # karne arızası taramayı durdurmasın
                log.exception("karne güncellenemedi")

    def sinyalleri_kaydet(self):
        simdi = ms()
        for p in self.pazarlar:
            t = self.ticker.get(p.borsa, {}).get(p.sembol)
            if not t or not t["fiyat"] or t["hacim"] < KARNE_HACIM or p.borsa not in self.aktif or p.kayma is None:
                continue
            for (profil, d), k in p.sonuc.items():
                if k["aday"].tetik and simdi - k["ts"] <= 4 * TF[d] and self._canli(p, d, k, t)["durum"] == "guclu":
                    sv = k["aday"].seviye
                    self.karne.ekle(coin=p.coin, borsa=p.borsa, sembol=p.sembol, profil=profil, dilim=d,
                                    sinyal_ts=k["ts"] - k["yas"] * TF[d], acilis_ts=simdi, alim=t["fiyat"],
                                    stop=sv.stop, hedef=sv.hedef1, puan=k["aday"].puan)

    async def acik_sinyalleri_izle(self, depo=None):
        depo = depo or self.karne

        async def izle(k):
            d = dilim_sec(ms() - k["kontrol"])
            if not d and depo is self.karne:
                return depo.belirsiz(k, ms())
            d = d or "1d"  # sanal işlem süresizdir; uzun kesintiden sonra günlük mumla sürer
            ex = self.ex.get(k["borsa"])
            if ex:
                try:
                    ham = await ex.fetch_ohlcv(k["sembol"], d, limit=300)
                except Exception as e:
                    return log.debug("karne %s: %s", k["sembol"], e)
                depo.isle(k, ham, d, ms())
        acik = depo.acik()
        for i in range(0, len(acik), 20):
            await asyncio.gather(*map(izle, acik[i:i + 20]))

    # --- sanal cüzdan ---

    def fiyat(self, borsa, sembol):
        t = self.ticker.get(borsa, {}).get(sembol) if borsa in self.aktif else None
        return t and t["fiyat"] or None

    def sanal_al(self, kod, coin, profil, tutar):
        p = next((p for p in self.pazarlar if p.coin == coin), None)
        s = p and p.borsa in self.aktif and self.satir(p, profil)
        if not s or not s["seviye"]:
            raise Red("Bu coinde şu an geçerli stop ve hedef yok.")
        if p.kayma == float("inf"):
            raise Red("Bu coinde yeterli alıcı ve satıcı yok, alım gerçekçi olmaz.")
        self.cuzdan.al(kod, tutar, ms(), p.coin, p.borsa, p.sembol, s["dilim"], s["fiyat"], s["seviye"]["stop"], s["seviye"]["hedef1"], p.kayma)

    def sanal_sat(self, kod, no):
        k = self.cuzdan.bul(kod, no)
        f = self.fiyat(k["borsa"], k["sembol"])
        if not f:
            raise Red("Güncel fiyat alınamıyor, biraz sonra yeniden deneyin.")
        self.cuzdan.kapat(k, "satis", f, ms())

    # --- trend botu ---

    def trend_fiyat(self):
        return {c: next((f for b in self.borsalar if (f := self.fiyat(b, c + "/USDT"))), None) for c in trend.COINLER}

    async def trend_adim(self):
        """Günlük mum (UTC 00:00) kapandıktan sonra, günde bir kez. Veri eksikse 5 dakika sonra yeniden dener."""
        simdi = ms()
        if simdi < self._trend_sira or simdi % TF["1d"] < 60_000 or not self.trend.bekliyor(simdi // TF["1d"]) or None in self.trend_fiyat().values():
            return
        self._trend_sira = simdi + 300_000
        kapanis = {c: await self._gunluk(c, simdi) for c in trend.COINLER}
        fiyat = self.trend_fiyat()
        if all(kapanis.values()) and None not in fiyat.values():
            self.trend.guncelle(kapanis, fiyat, simdi)
        else:
            log.warning("trend botu: günlük veri eksik, yeniden denenecek")

    async def _gunluk(self, coin, simdi):
        gun = simdi // TF["1d"]
        for b in self.aktif:
            ham, bas = [], (gun - trend.GECMIS_GUN) * TF["1d"]
            try:
                while bas < gun * TF["1d"] and (r := await self.ex[b].fetch_ohlcv(coin + "/USDT", "1d", since=bas, limit=300)):
                    ham, bas = ham + r, max(bas, r[-1][0]) + TF["1d"]
            except Exception as e:
                log.warning("trend botu %s %s: %s", b, coin, type(e).__name__)
                continue
            if k := trend.kapanislar(duzenle(ham, "1d", simdi), gun):
                return k
        return None

    # --- seçici bot ve sıkışma botu ---

    def gunluk_fiyat(self, veri=None):
        """Bu botlar Binance verisiyle karar verir, fiyat da önce oradan alınır. Coin oradan kalktıysa sırayla diğer borsalar, sonra son günlük kapanış."""
        out = {c: next((f for b in ("binance", *self.borsalar) if (f := self.fiyat(b, c + "/USDT"))), None) for c in {"BTC", *self.secici.coinler(), *self.sikisma.coinler(), *(veri or ())}}
        return {c: f or (veri[c][-1][4] if veri and veri.get(c) else None) for c, f in out.items()}

    async def _gunluk_botlar(self):
        while self.secici:
            await asyncio.sleep(15)
            try:
                if not await self.gunluk_adim():
                    await asyncio.sleep(300)
            except Exception:  # bot arızası taramayı durdurmasın
                log.exception("günlük botlar güncellenemedi")
                await asyncio.sleep(300)

    async def gunluk_adim(self):
        """Günde bir kez, trend botundan sonra. Veri eksikse False döner, sonra yeniden denenir."""
        simdi = ms()
        gun = simdi // TF["1d"]
        if simdi % TF["1d"] < 120_000 or self.trend.bekliyor(gun) or "binance" not in self.aktif or not (self.secici.bekliyor(gun) or self.sikisma.bekliyor(gun)):
            return True
        hacim = {p.coin: self.ticker["binance"][p.coin + "/USDT"]["hacim"] for p in self.pazarlar
                 if "binance" in (p.borsa, *p.diger) and p.coin + "/USDT" in self.ticker["binance"]}
        adaylar = [c for c in sorted(hacim, key=hacim.get, reverse=True) if c not in secici.HARIC][:secici.ADAY]
        eldeki = {*self.secici.coinler(), *self.sikisma.coinler()}
        adaylar += sorted(eldeki - set(adaylar))
        veri = {}
        for i in range(0, len(adaylar), 10):
            veri.update(zip(adaylar[i:i + 10], await asyncio.gather(*(self._binance_gunluk(c, gun) for c in adaylar[i:i + 10]))))
        eksik = [c for c, m in veri.items() if m is None]
        veri = {c: m for c, m in veri.items() if m}
        tamam = len(eksik) <= 5 and not eldeki & set(eksik)
        sirali = tamam and await asyncio.to_thread(secici.sirala, veri, gun)
        tarama = sirali and await asyncio.to_thread(sikisma.tara, veri, gun)
        fiyat, deger = self.gunluk_fiyat(veri), self.trend.degerler(self.trend_fiyat())
        if not tarama or not deger or any(not fiyat.get(c) for c in ("BTC", *eldeki)):
            log.warning("günlük botlar: veri eksik (%d coin), yeniden denenecek", len(eksik))
            return False
        self.secici.guncelle(sirali, [m[4] for m in veri["BTC"]], fiyat, simdi)
        self.sikisma.guncelle(tarama, veri, fiyat, simdi, deger[0], self.secici.degerler(fiyat)[0])
        return True

    async def _binance_gunluk(self, coin, gun):
        """Coinin bütün günlük geçmişi: (ts, açılış, yüksek, düşük, kapanış, USDT hacmi). Alınamazsa None."""
        out, son = [], gun * TF["1d"] - 1
        try:
            while True:
                r = await self.ex["binance"].publicGetKlines({"symbol": coin + "USDT", "interval": "1d", "endTime": son, "limit": 1000})
                out = [(int(x[0]), *map(float, x[1:5]), float(x[7])) for x in r] + out
                if len(r) < 1000:
                    return out
                son = int(r[0][0]) - 1
        except Exception as e:
            log.debug("günlük botlar %s: %s", coin, e)
            return None

    # --- panel için okuma ---

    def satir(self, p, profil):
        t = self.ticker.get(p.borsa, {}).get(p.sembol)
        if not t or not t["fiyat"]:
            return None
        simdi, en_iyi = ms(), None
        for d in PROFIL[profil][0]:
            k = p.sonuc.get((profil, d))
            if not k or simdi - k["ts"] > 4 * TF[d]:
                continue  # bayat analiz gösterilmez
            s = self._canli(p, d, k, t)
            if not en_iyi or (SIRA[s["durum"]], -s["puan"]) < (SIRA[en_iyi["durum"]], -en_iyi["puan"]):
                en_iyi = s
        return en_iyi

    def _canli(self, p, d, k, t):
        a, fiyat = k["aday"], t["fiyat"]
        sv, durum, uyari = a.seviye, a.durum, None
        if sv and fiyat <= sv.stop:
            sv, durum, uyari = None, "uygun_degil", "Fiyat stop seviyesinin altına indi, plan geçersiz."
        elif sv and fiyat >= sv.hedef1:
            sv, durum, uyari = None, "uygun_degil", "Fiyat hedefe ulaştı, bu fırsat bitti."
        elif sv and a.tetik and fiyat > sv.alim + 0.25 * (sv.alim - sv.stop):
            durum, uyari = "takip", "Fiyat alım seviyesinden uzaklaştı, kovalamak riski artırır."
        elif sv and a.tetik and fiyat < sv.alim - 0.5 * (sv.alim - sv.stop):
            durum, uyari = "takip", "Fiyat kırılım seviyesinin altına geri döndü, sinyal zayıfladı."
        elif sv and not a.tetik and fiyat > sv.alim:
            uyari = "Fiyat seviyenin üstünde ama mum henüz kapanmadı."
        elif not sv:
            uyari = ("Büyük resim trendi yukarı değil." if a.puanlar[0][1] < 25 else
                     "Koşullar zayıf ya da stop fazla uzak kalıyor.")
        ince = p.kayma is not None and p.kayma > AZAMI_KAYMA
        if (ince or p.borsa in p.kalkan) and durum in ("guclu", "kirilim"):
            durum = "takip"
        n, r = GECMIS[d]
        return dict(coin=p.coin, ad=self.tam_ad(p), borsa=p.borsa, diger=p.diger, fiyat=fiyat, degisim=t["degisim"], hacim=t["hacim"],
                    puan=a.puan, durum=durum, puanlar=a.puanlar, dilim=TF_AD[d], yas=k["yas"], ts=k["ts"], seri=k["seri"],
                    tetik=a.tetik, uyari=uyari, ince=ince, okuma=k.get("okuma"), haber=p.haber, kalkan=sorted(p.kalkan), durdu=sorted(p.durdu),
                    kayma=None if p.kayma is None or p.kayma == float("inf") else p.kayma, gecmis=dict(islem=n, r=r),
                    seviye=sv and dict(alim=sv.alim, stop=sv.stop, hedef1=sv.hedef1, hedef2=sv.hedef2,
                                       oran=sv.oran, neden=sv.neden))

    def liste(self, profil, durum, ara, min_hacim, n=60, sirala="", coinler=None):
        """sirala: "" (sinyal gücü), "hacim", "yukselen", "dusen". coinler verilirse yalnız onlar, hacme bakılmadan."""
        hepsi = [s for p in self.pazarlar if (not ara or ara in p.coin.upper() or ara in self.tam_ad(p).upper()) and (s := self.satir(p, profil))]
        gorunen = [s for s in hepsi if (s["coin"] in coinler if coinler is not None else ara or s["hacim"] >= min_hacim)]
        sayi = Counter(s["durum"] for s in gorunen)
        secilen = [s for s in gorunen if not durum or s["durum"] in durum]
        if sirala == "hacim":
            secilen.sort(key=lambda s: -s["hacim"])
        elif sirala:
            yon = 1 if sirala == "yukselen" else -1
            secilen = sorted((s for s in secilen if (s["degisim"] or 0) * yon > 0), key=lambda s: -s["degisim"] * yon)
        else:
            secilen.sort(key=lambda s: (s["coin"].upper() != ara, SIRA[s["durum"]], -s["puan"], -s["hacim"]))
        return dict(satirlar=secilen[:n], toplam=len(secilen), sayi=sayi, gizli=len(hepsi) - len(gorunen),
                    karne={k["dilim"]: {a: k[a] for a in ("biten", "karli", "r")} for k in self.karne.ozet()} if self.karne else {},
                    bot=self.karne.durum() if self.karne else None, **self.ozet())

    def ozet(self):
        simdi, kapsam = ms(), {}
        for d, turev in CEKILEN.items():
            taze = sum(simdi - p.son.get(d, 0) < 3 * TF[d] for p in self.pazarlar)
            for x in turev:
                kapsam[TF_AD[x]] = taze
        return dict(coin=len(self.pazarlar), zaman=simdi, kapsam=kapsam,
                    parite=sum(len(self.ticker[b]) for b in self.aktif),
                    borsalar=[dict(ad=b, parite=len(self.ticker.get(b, {})) if b in self.aktif else 0,
                                   hata=self.hata.get(b) or (None if b in self.aktif else "bağlanıyor"))
                              for b in self.borsalar])
