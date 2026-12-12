"""
Favourite FC — full website entry point.
Runs FastAPI on 0.0.0.0:PORT, serves webapp + API + optional Telegram bot.
"""
import os
import logging
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from backend.config import PORT, ALLOWED_ORIGINS, ADMIN_EMAIL, ADMIN_PASSWORD
from backend.database import init_db, SessionLocal
from backend.models import User
from backend.security import hash_password
from backend.auth_routes import router as auth_router
from backend.game_routes import router as game_router
from backend.admin_routes import router as admin_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("favourite")

BASE_DIR = Path(__file__).resolve().parent
WEBAPP_DIR = BASE_DIR / "webapp"
INDEX_FILE = WEBAPP_DIR / "index.html"
ADMIN_FILE = WEBAPP_DIR / "admin" / "index.html"
LOGIN_FILE = WEBAPP_DIR / "login.html"

app = FastAPI(title="Favourite FC", version="1.0.0")

origins = ALLOWED_ORIGINS if ALLOWED_ORIGINS != ["*"] else ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins if origins != ["*"] else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(game_router)
app.include_router(admin_router)


@app.on_event("startup")
async def on_startup():
    await init_db()
    async with SessionLocal() as db:
        result = await db.execute(select(User).where(User.email == ADMIN_EMAIL.lower()))
        admin = result.scalar_one_or_none()
        if not admin:
            admin = User(
                email=ADMIN_EMAIL.lower(),
                password_hash=hash_password(ADMIN_PASSWORD),
                display_name="Admin",
                is_admin=True,
            )
            db.add(admin)
            await db.commit()
            await db.refresh(admin)
            from backend.auth_routes import create_club_for_user
            await create_club_for_user(db, admin)
            logger.info("Admin user created: %s", ADMIN_EMAIL)
        else:
            if not admin.is_admin:
                admin.is_admin = True
                await db.commit()
            # ensure admin has a club
            from backend.models import Club
            from sqlalchemy import select as sel
            club = (await db.execute(sel(Club).where(Club.owner_id == admin.id))).scalar_one_or_none()
            if not club:
                from backend.auth_routes import create_club_for_user
                await create_club_for_user(db, admin)
                logger.info("Admin club created")




@app.get("/health")
async def health():
    return {"status": "ok", "app": "Favourite FC"}


# Static mounts
if (WEBAPP_DIR / "css").exists():
    app.mount("/css", StaticFiles(directory=WEBAPP_DIR / "css"), name="css")
if (WEBAPP_DIR / "js").exists():
    app.mount("/js", StaticFiles(directory=WEBAPP_DIR / "js"), name="js")
if (WEBAPP_DIR / "assets").exists():
    app.mount("/assets", StaticFiles(directory=WEBAPP_DIR / "assets"), name="assets")


@app.get("/login")
async def login_page():
    if LOGIN_FILE.exists():
        return FileResponse(LOGIN_FILE)
    return HTMLResponse("<h1>Login</h1>", status_code=200)


@app.get("/admin")
@app.get("/admin/")
async def admin_page():
    if ADMIN_FILE.exists():
        return FileResponse(ADMIN_FILE)
    return HTMLResponse("<h1>Admin</h1><p>admin/index.html missing</p>")


@app.get("/")
async def root():
    if INDEX_FILE.exists():
        return FileResponse(INDEX_FILE)
    return HTMLResponse("<h1>Favourite FC</h1>")


@app.get("/{full_path:path}")
async def spa_fallback(full_path: str):
    if full_path.startswith(("api/", "css/", "js/", "assets/", "health")):
        return HTMLResponse("Not Found", status_code=404)
    if full_path.startswith("admin"):
        if ADMIN_FILE.exists():
            return FileResponse(ADMIN_FILE)
    if INDEX_FILE.exists():
        return FileResponse(INDEX_FILE)
    return HTMLResponse("Not Found", status_code=404)


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=PORT, reload=False)
