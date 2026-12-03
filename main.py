import secrets
from contextlib import asynccontextmanager
from urllib.parse import quote
from aiogram.types import Update
from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
import config as c, drive
from bot import bot, dp

@asynccontextmanager
async def lifespan(app):
    if c.PUBLIC_URL:
        await bot.set_webhook(f"{c.PUBLIC_URL}/telegram/webhook", secret_token=c.WEBHOOK_SECRET,
                              allowed_updates=dp.resolve_used_update_types())
    yield
    await bot.session.close()

app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(CORSMiddleware, allow_origins=c.ALLOWED_ORIGINS, allow_methods=["GET"], allow_headers=["X-Access-Key"])

def auth(x_access_key: str = Header(default="")):
    if not secrets.compare_digest(x_access_key.encode(), c.ACCESS_KEY.encode()):
        raise HTTPException(401, "Kalit noto'g'ri")

@app.get("/health")
async def health(): return {"ok": True}

@app.post("/telegram/webhook")
async def webhook(req: Request, x_telegram_bot_api_secret_token: str = Header(default="")):
    if not secrets.compare_digest(x_telegram_bot_api_secret_token.encode(), c.WEBHOOK_SECRET.encode()):
        raise HTTPException(403)
    await dp.feed_webhook_update(bot, Update.model_validate(await req.json(), context={"bot": bot}))
    return {"ok": True}

@app.get("/api/files", dependencies=[Depends(auth)])
async def files(date: str = "", date_from: str = "", date_to: str = "", q: str = "", disease: str = ""):
    out = await drive.list_files()
    if date: date_from = date_to = date
    if date_from: out = [f for f in out if f["date"] >= date_from]
    if date_to: out = [f for f in out if f["date"] <= date_to]
    if disease: out = [f for f in out if f["disease"].lower() == disease.lower()]
    if q: out = [f for f in out if q.lower() in f["patient"].lower() or q.lower() in f["name"].lower()]
    return sorted(out, key=lambda f: (f["date"], f["created"]), reverse=True)

@app.get("/api/files/{fid}", dependencies=[Depends(auth)])
async def one(fid: str):
    f = await drive.get_file(fid)
    if not f: raise HTTPException(404, "Fayl topilmadi")
    return f

@app.get("/api/files/{fid}/download", dependencies=[Depends(auth)])
async def dl(fid: str, inline: bool = False):
    f = await drive.get_file(fid)
    if not f: raise HTTPException(404, "Fayl topilmadi")
    data = await drive.download(fid)
    disp = "inline" if inline else "attachment"
    return Response(data, media_type=f["mime"] or "application/octet-stream",
                    headers={"Content-Disposition": f"{disp}; filename*=UTF-8''{quote(f['name'])}", "Cache-Control": "no-store"})
