import argparse
import asyncio
import hashlib
import logging
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from aiohttp import web

from .cuzdan import Cuzdan, Red
from .karne import Karne
from .kontrol import denetle
from .motor import SIRA, Motor
from .sinyal import PROFIL

WEB = Path(__file__).parent / "web"


def uygulama(motor, tara=True):
    async def liste(istek):
        q = istek.query
        profil, durum = q.get("profil", "gunici"), [d for d in q.get("durum", "").split(",") if d]
        try:
            hacim = float(q.get("hacim", 0))
        except ValueError:
            raise web.HTTPBadRequest(text="hacim sayı olmalı")
        sirala, coinler = q.get("sirala", ""), q.get("coinler")
        if profil not in PROFIL or not set(durum) <= set(SIRA) or sirala not in ("", "hacim", "yukselen", "dusen"):
            raise web.HTTPBadRequest(text="bilinmeyen profil, durum ya da sıralama")
        return web.json_response(motor.liste(profil, durum, q.get("ara", "").strip().upper(), hacim,
                                              sirala=sirala, coinler=None if coinler is None else set(coinler.split(",")[:60])),
                                 headers={"Cache-Control": "no-store"})

    async def sayfa(istek):
        return web.FileResponse(WEB / "index.html", headers={"Cache-Control": "no-cache"})

    async def karne(istek):
        n = 100_000 if istek.query.get("hepsi") else 50
        return web.json_response(motor.karne.rapor(n), headers={"Cache-Control": "no-store"})

    kilit, son_denetim = asyncio.Lock(), {}

    async def denetim(istek):
        """Karnenin 1 dakikalık mumlarla bağımsız denetimi; en çok 10 dakikada bir yeniden hesaplanır."""
        async with kilit:
            if time.time() - son_denetim.get("t", 0) > 600:
                simdi = int(time.time() * 1000)
                son_denetim.update(sonuc=await denetle(motor.karne.rapor(100_000)["son"], simdi), simdi=simdi, t=time.time())
        return web.json_response({k: son_denetim[k] for k in ("simdi", "sonuc")}, headers={"Cache-Control": "no-store"})

    async def sanal(istek):
        kod, islem = istek.headers.get("X-Cuzdan", ""), istek.match_info.get("islem")
        try:
            if islem:
                try:
                    v = await istek.json()
                except ValueError:
                    v = None
                if not isinstance(v, dict):
                    raise Red("İstek okunamadı.")
                if islem == "al":
                    if v.get("profil") not in PROFIL:
                        raise Red("Bilinmeyen profil.")
                    motor.sanal_al(kod, v.get("coin"), v["profil"], v.get("tutar"))
                elif islem == "sat":
                    if type(v.get("id")) is not int or not 0 < v["id"] < 2**63:
                        raise Red("Bu işlem açık değil.")
                    motor.sanal_sat(kod, v["id"])
                else:
                    motor.cuzdan.sifirla(kod)
            return web.json_response(motor.cuzdan.rapor(kod, motor.fiyat), headers={"Cache-Control": "no-store"})
        except Red as e:
            return web.json_response({"hata": str(e)}, status=400)

    async def bot(istek):
        r, f = motor.trend.rapor(motor.trend_fiyat()), motor.gunluk_fiyat()
        sec, sik = motor.secici.rapor(f), motor.sikisma.rapor(f)
        return web.json_response(r | dict(eski=motor.bot.rapor(motor.fiyat), secici=sec, sikisma=sik, yaris=motor.sikisma.yaris(f, r["toplam"], sec["toplam"], sik["toplam"])), headers={"Cache-Control": "no-store"})

    async def tarama(app):
        gorev = asyncio.create_task(motor.calis())
        gorev.add_done_callback(tarama_bitti)
        yield
        gorev.cancel()
        await asyncio.gather(gorev, return_exceptions=True)

    surum = hashlib.sha256((WEB / "index.html").read_bytes()).hexdigest()[:12]

    async def surum_ekle(istek, yanit):
        yanit.headers["X-Surum"] = surum  # açık kalan eski sayfa bununla yenilenir

    app = web.Application()
    app.on_response_prepare.append(surum_ekle)
    app.router.add_get("/", sayfa)
    app.router.add_get("/api/liste", liste)
    app.router.add_get("/api/karne", karne)
    app.router.add_get("/api/denetim", denetim)
    if motor.trend:
        app.router.add_get("/api/bot", bot)
    if motor.cuzdan:
        app.router.add_get("/api/sanal", sanal)
        app.router.add_post("/api/sanal/{islem:al|sat|sifirla}", sanal)
    app.router.add_static("/", WEB)
    if tara:
        app.cleanup_ctx.append(tarama)
    return app


def tarama_bitti(gorev, cik=os._exit):
    """Tarama hatayla durursa nedeni yaz ve çık; sunucu programı yeniden başlatır."""
    if not gorev.cancelled() and gorev.exception():
        logging.critical("tarama durdu, program kapanıyor", exc_info=gorev.exception())
        cik(1)


def kayit_yeri(env, bagli_mi):
    """(klasör, kalıcı mı). Railway disk yolunu değişkenle bildirir; bildirmezse /data'ya bakılır."""
    disk = env.get("KAYIT_KLASORU") or env.get("RAILWAY_VOLUME_MOUNT_PATH") or ("/data" if bagli_mi("/data") else None)
    railway = any(k.startswith("RAILWAY_") for k in env)
    return Path(disk or "state"), bool(disk) or not railway


def main():
    ap = argparse.ArgumentParser(prog="python -m tarayici")
    alt = ap.add_subparsers(dest="komut")
    alt.add_parser("test", help="seviyelerin geçmiş sonuçlarını ölç")
    a = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    logging.getLogger("aiohttp.access").setLevel(logging.WARNING)
    if a.komut == "test":
        from .gecmis import calistir
        calistir((datetime.now(timezone.utc).replace(day=1) - timedelta(days=1)).strftime("%Y-%m"))
        return
    klasor, kalici = kayit_yeri(os.environ, os.path.ismount)
    logging.info("karne: %s (%s)", klasor / "karne.db", "kalıcı" if kalici else "GEÇİCİ, disk bulunamadı")
    kayit = Karne(klasor / "karne.db", kalici)
    web.run_app(uygulama(Motor(karne=kayit, cuzdan=Cuzdan(kayit.db))), host=os.environ.get("ADRES", "0.0.0.0"), port=int(os.environ.get("PORT", 8080)))


if __name__ == "__main__":
    main()
