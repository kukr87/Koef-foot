from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.deps import require_admin
from backend.models import User, Club, Player, StaffMember
from backend.security import hash_password

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/stats")
async def admin_stats(admin: User = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    users = (await db.execute(select(func.count(User.id)))).scalar() or 0
    clubs = (await db.execute(select(func.count(Club.id)))).scalar() or 0
    players = (await db.execute(select(func.count(Player.id)))).scalar() or 0
    return {"users": users, "clubs": clubs, "players": players}


@router.get("/users")
async def list_users(admin: User = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).order_by(User.id.desc()).limit(200))
    users = result.scalars().all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "phone": u.phone,
            "display_name": u.display_name,
            "is_admin": u.is_admin,
            "is_active": u.is_active,
            "telegram_id": u.telegram_id,
            "vk_id": u.vk_id,
            "created_at": u.created_at.isoformat() if u.created_at else None,
        }
        for u in users
    ]


class UserPatch(BaseModel):
    is_admin: bool | None = None
    is_active: bool | None = None
    display_name: str | None = None
    password: str | None = None


@router.patch("/users/{user_id}")
async def patch_user(user_id: int, body: UserPatch, admin: User = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(404, "Пользователь не найден")
    if body.is_admin is not None:
        user.is_admin = body.is_admin
    if body.is_active is not None:
        user.is_active = body.is_active
    if body.display_name is not None:
        user.display_name = body.display_name
    if body.password:
        user.password_hash = hash_password(body.password)
    await db.commit()
    return {"ok": True}


@router.get("/clubs")
async def list_clubs(admin: User = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Club).order_by(Club.id.desc()).limit(200))
    clubs = result.scalars().all()
    return [
        {
            "id": c.id,
            "owner_id": c.owner_id,
            "name": c.name,
            "balance": c.balance,
            "division": c.division,
            "season": c.season,
        }
        for c in clubs
    ]


class ClubPatch(BaseModel):
    name: str | None = None
    balance: int | None = None
    division: int | None = None
    season: int | None = None


@router.patch("/clubs/{club_id}")
async def patch_club(club_id: int, body: ClubPatch, admin: User = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Club).where(Club.id == club_id))
    club = result.scalar_one_or_none()
    if not club:
        raise HTTPException(404, "Клуб не найден")
    if body.name is not None:
        club.name = body.name
    if body.balance is not None:
        club.balance = body.balance
    if body.division is not None:
        club.division = body.division
    if body.season is not None:
        club.season = body.season
    await db.commit()
    return {"ok": True}


@router.get("/players")
async def list_all_players(admin: User = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Player).order_by(Player.id.desc()).limit(500))
    players = result.scalars().all()
    return [
        {
            "id": p.id,
            "club_id": p.club_id,
            "name": p.name,
            "position": p.position,
            "age": p.age,
            "rating": p.rating,
            "listed": p.listed,
        }
        for p in players
    ]


class PlayerPatch(BaseModel):
    name: str | None = None
    position: str | None = None
    age: int | None = None
    rating: int | None = None
    form: int | None = None
    listed: bool | None = None


@router.patch("/players/{player_id}")
async def patch_player(player_id: int, body: PlayerPatch, admin: User = Depends(require_admin), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Player).where(Player.id == player_id))
    player = result.scalar_one_or_none()
    if not player:
        raise HTTPException(404, "Игрок не найден")
    for field in ("name", "position", "age", "rating", "form", "listed"):
        val = getattr(body, field)
        if val is not None:
            setattr(player, field if field != "position" else "position", val)
    if body.position is not None:
        player.position = body.position
    await db.commit()
    return {"ok": True}
