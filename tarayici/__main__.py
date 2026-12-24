import argparse
import asyncio
import logging
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from aiohttp import web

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
        if profil not in PROFIL or not set(durum) <= set(SIRA):
            raise web.HTTPBadRequest(text="bilinmeyen profil ya da durum")
        return web.json_response(motor.liste(profil, durum, q.get("ara", "").strip().upper(), hacim),
                                 headers={"Cache-Control": "no-store"})

    async def sayfa(istek):
        return web.FileResponse(WEB / "index.html", headers={"Cache-Control": "no-cache"})

    async def tarama(app):
        gorev = asyncio.create_task(motor.calis())
        gorev.add_done_callback(lambda g: g.cancelled() or not g.exception() or os._exit(1))  # sunucu yeniden başlatsın
        yield
        gorev.cancel()
        await asyncio.gather(gorev, return_exceptions=True)

    app = web.Application()
    app.router.add_get("/", sayfa)
    app.router.add_get("/api/liste", liste)
    app.router.add_static("/", WEB)
    if tara:
        app.cleanup_ctx.append(tarama)
    return app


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
    web.run_app(uygulama(Motor()), host=os.environ.get("ADRES", "0.0.0.0"), port=int(os.environ.get("PORT", 8080)))


if __name__ == "__main__":
    main()
