"""Authentication: email, phone OTP, Telegram Login Widget, VK OAuth."""
import hashlib
import hmac
import random
import string
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import APIRouter, Depends, HTTPException, Response, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import (
    BOT_TOKEN, VK_APP_ID, VK_APP_SECRET, VK_REDIRECT_URI,
    SMSRU_API_ID, OTP_EXPIRE_MINUTES, TELEGRAM_BOT_USERNAME, WEBAPP_URL
)
from backend.database import get_db
from backend.models import User, Club, Player, StaffMember, OTPCode
from backend.security import hash_password, verify_password, create_access_token
from backend.seed import DEFAULT_SQUAD, DEFAULT_STAFF
from backend.deps import get_current_user, require_user

router = APIRouter(prefix="/api/auth", tags=["auth"])


class EmailRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    name: str = Field(default="Manager", max_length=120)


class EmailLogin(BaseModel):
    email: EmailStr
    password: str


class PhoneRequest(BaseModel):
    phone: str = Field(min_length=10, max_length=20)


class PhoneVerify(BaseModel):
    phone: str
    code: str


class TelegramLoginData(BaseModel):
    id: int
    first_name: str = ""
    last_name: str = ""
    username: str | None = None
    photo_url: str | None = None
    auth_date: int
    hash: str


def set_auth_cookie(response: Response, token: str):
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        samesite="lax",
        max_age=72 * 3600,
        secure=False,  # set True behind HTTPS
    )


async def create_club_for_user(db: AsyncSession, user: User) -> Club:
    club = Club(owner_id=user.id, name="Favourite FC")
    db.add(club)
    await db.flush()
    for i, p in enumerate(DEFAULT_SQUAD, start=1):
        db.add(Player(
            club_id=club.id,
            name=p["name"],
            name_en=p.get("name_en"),
            position=p["position"],
            age=p["age"],
            rating=p["rating"],
            form=p["form"],
            skills=p["skills"],
            photo_seed=str(i),
        ))
    for s in DEFAULT_STAFF:
        db.add(StaffMember(
            club_id=club.id,
            role_key=s["role_key"],
            name=s["name"],
            name_en=s.get("name_en"),
            skill=s["skill"],
            salary=s["salary"],
            hired=s["hired"],
            hire_cost=s["hire_cost"],
        ))
    await db.commit()
    await db.refresh(club)
    return club


def user_payload(user: User, token: str) -> dict:
    return {
        "token": token,
        "user": {
            "id": user.id,
            "email": user.email,
            "phone": user.phone,
            "display_name": user.display_name,
            "is_admin": user.is_admin,
            "telegram_id": user.telegram_id,
            "vk_id": user.vk_id,
        },
    }


@router.post("/register")
async def register_email(data: EmailRegister, response: Response, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(User).where(User.email == data.email.lower()))
    if existing.scalar_one_or_none():
        raise HTTPException(400, "Email уже зарегистрирован")
    user = User(
        email=data.email.lower(),
        password_hash=hash_password(data.password),
        display_name=data.name or data.email.split("@")[0],
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    await create_club_for_user(db, user)
    token = create_access_token(user.id, user.is_admin)
    set_auth_cookie(response, token)
    return user_payload(user, token)


@router.post("/login")
async def login_email(data: EmailLogin, response: Response, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == data.email.lower()))
    user = result.scalar_one_or_none()
    if not user or not user.password_hash or not verify_password(data.password, user.password_hash):
        raise HTTPException(401, "Неверный email или пароль")
    user.last_login = datetime.now(timezone.utc)
    await db.commit()
    token = create_access_token(user.id, user.is_admin)
    set_auth_cookie(response, token)
    return user_payload(user, token)


@router.post("/phone/request")
async def phone_request_code(data: PhoneRequest, db: AsyncSession = Depends(get_db)):
    phone = "".join(c for c in data.phone if c.isdigit() or c == "+")
    if len(phone) < 10:
        raise HTTPException(400, "Некорректный номер")
    code = "".join(random.choices(string.digits, k=6))
    expires = datetime.now(timezone.utc) + timedelta(minutes=OTP_EXPIRE_MINUTES)
    db.add(OTPCode(target=phone, code=code, purpose="login", expires_at=expires))
    await db.commit()

    sent = False
    if SMSRU_API_ID:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                r = await client.get(
                    "https://sms.ru/sms/send",
                    params={
                        "api_id": SMSRU_API_ID,
                        "to": phone.lstrip("+"),
                        "msg": f"Favourite: код {code}",
                        "json": 1,
                    },
                )
                sent = r.json().get("status") == "OK"
        except Exception:
            sent = False

    # Dev fallback: always log code
    print(f"[OTP] {phone} -> {code}")
    return {
        "ok": True,
        "sent": sent,
        "dev_code": None if SMSRU_API_ID and sent else code,
        "message": "Код отправлен" if sent else "Код в режиме разработки (смотрите ответ/логи)",
    }


@router.post("/phone/verify")
async def phone_verify(data: PhoneVerify, response: Response, db: AsyncSession = Depends(get_db)):
    phone = "".join(c for c in data.phone if c.isdigit() or c == "+")
    now = datetime.now(timezone.utc)
    result = await db.execute(
        select(OTPCode).where(
            and_(
                OTPCode.target == phone,
                OTPCode.used == False,  # noqa: E712
                OTPCode.expires_at >= now,
            )
        ).order_by(OTPCode.id.desc())
    )
    otp = result.scalars().first()
    if not otp or otp.code != data.code.strip():
        raise HTTPException(400, "Неверный или просроченный код")
    otp.used = True

    result = await db.execute(select(User).where(User.phone == phone))
    user = result.scalar_one_or_none()
    if not user:
        user = User(phone=phone, display_name=f"Manager {phone[-4:]}")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        await create_club_for_user(db, user)
    else:
        user.last_login = now
        await db.commit()

    token = create_access_token(user.id, user.is_admin)
    set_auth_cookie(response, token)
    return user_payload(user, token)


def verify_telegram_login(data: dict) -> bool:
    """Verify Telegram Login Widget hash."""
    if not BOT_TOKEN:
        return False
    check_hash = data.pop("hash", None)
    if not check_hash:
        return False
    pairs = [f"{k}={v}" for k, v in sorted(data.items()) if v is not None and v != ""]
    data_check = "\n".join(pairs)
    secret = hashlib.sha256(BOT_TOKEN.encode()).digest()
    calc = hmac.new(secret, data_check.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(calc, check_hash)


@router.post("/telegram")
async def login_telegram(data: TelegramLoginData, response: Response, db: AsyncSession = Depends(get_db)):
    payload = data.model_dump()
    if not verify_telegram_login(dict(payload)):
        # allow in dev without bot token with warning
        if BOT_TOKEN:
            raise HTTPException(401, "Неверная подпись Telegram")
        print("[auth] TELEGRAM: BOT_TOKEN empty, accepting without verify (dev)")

    tg_id = str(data.id)
    result = await db.execute(select(User).where(User.telegram_id == tg_id))
    user = result.scalar_one_or_none()
    name = (data.first_name + " " + (data.last_name or "")).strip() or data.username or "Telegram User"
    if not user:
        user = User(telegram_id=tg_id, display_name=name)
        db.add(user)
        await db.commit()
        await db.refresh(user)
        await create_club_for_user(db, user)
    else:
        user.display_name = name or user.display_name
        user.last_login = datetime.now(timezone.utc)
        await db.commit()

    token = create_access_token(user.id, user.is_admin)
    set_auth_cookie(response, token)
    return user_payload(user, token)


@router.get("/vk/url")
async def vk_auth_url():
    if not VK_APP_ID:
        raise HTTPException(400, "VK_APP_ID не настроен")
    url = (
        f"https://oauth.vk.com/authorize?client_id={VK_APP_ID}"
        f"&display=page&redirect_uri={VK_REDIRECT_URI}"
        f"&scope=email&response_type=code&v=5.131"
    )
    return {"url": url}


@router.get("/vk/callback")
async def vk_callback(code: str, response: Response, db: AsyncSession = Depends(get_db)):
    if not VK_APP_ID or not VK_APP_SECRET:
        raise HTTPException(400, "VK OAuth не настроен")
    async with httpx.AsyncClient(timeout=15) as client:
        token_r = await client.get(
            "https://oauth.vk.com/access_token",
            params={
                "client_id": VK_APP_ID,
                "client_secret": VK_APP_SECRET,
                "redirect_uri": VK_REDIRECT_URI,
                "code": code,
            },
        )
        token_data = token_r.json()
        if "access_token" not in token_data:
            raise HTTPException(400, f"VK error: {token_data}")
        access = token_data["access_token"]
        vk_id = str(token_data.get("user_id"))
        email = token_data.get("email")

        profile = await client.get(
            "https://api.vk.com/method/users.get",
            params={"access_token": access, "v": "5.131", "fields": "photo_100"},
        )
        users = profile.json().get("response") or []
        name = "VK User"
        if users:
            name = f"{users[0].get('first_name', '')} {users[0].get('last_name', '')}".strip()

    result = await db.execute(select(User).where(User.vk_id == vk_id))
    user = result.scalar_one_or_none()
    if not user and email:
        result = await db.execute(select(User).where(User.email == email.lower()))
        user = result.scalar_one_or_none()
        if user:
            user.vk_id = vk_id

    if not user:
        user = User(vk_id=vk_id, email=email.lower() if email else None, display_name=name)
        db.add(user)
        await db.commit()
        await db.refresh(user)
        await create_club_for_user(db, user)
    else:
        user.display_name = name or user.display_name
        user.last_login = datetime.now(timezone.utc)
        await db.commit()

    token = create_access_token(user.id, user.is_admin)
    set_auth_cookie(response, token)
    # redirect to frontend with token in hash for SPA
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url=f"/?auth={token}")


@router.get("/me")
async def me(user: User | None = Depends(get_current_user)):
    if not user:
        return {"user": None}
    return {
        "user": {
            "id": user.id,
            "email": user.email,
            "phone": user.phone,
            "display_name": user.display_name,
            "is_admin": user.is_admin,
            "telegram_id": user.telegram_id,
            "vk_id": user.vk_id,
        }
    }


@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie("access_token")
    return {"ok": True}


@router.get("/providers")
async def auth_providers():
    return {
        "telegram": bool(BOT_TOKEN),
        "telegram_bot": TELEGRAM_BOT_USERNAME,
        "vk": bool(VK_APP_ID),
        "email": True,
        "phone": True,
        "sms_configured": bool(SMSRU_API_ID),
    }
