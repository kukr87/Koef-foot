from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.database import get_db
from backend.deps import require_user
from backend.models import User, Club, Player, StaffMember

router = APIRouter(prefix="/api", tags=["game"])


async def get_user_club(db: AsyncSession, user: User) -> Club:
    result = await db.execute(
        select(Club).where(Club.owner_id == user.id).options(
            selectinload(Club.players),
            selectinload(Club.staff),
        )
    )
    club = result.scalar_one_or_none()
    if not club:
        raise HTTPException(404, "Клуб не найден")
    return club


@router.get("/club")
async def api_club(user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    club = await get_user_club(db, user)
    return {
        "id": club.id,
        "name": club.name,
        "balance": club.balance,
        "division": club.division,
        "season": club.season,
        "stadium": club.stadium_data,
        "settings": club.settings,
    }


@router.get("/squad")
async def api_squad(user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    club = await get_user_club(db, user)
    return [
        {
            "id": p.id,
            "pos": p.position,
            "name": p.name,
            "nameEn": p.name_en,
            "age": p.age,
            "rating": p.rating,
            "form": p.form,
            "skills": p.skills or {},
            "listed": p.listed,
            "photoSeed": p.photo_seed or str(p.id),
        }
        for p in sorted(club.players, key=lambda x: x.id)
    ]


@router.get("/staff")
async def api_staff(user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    club = await get_user_club(db, user)
    return [
        {
            "id": s.id,
            "key": s.role_key,
            "name": s.name,
            "nameEn": s.name_en,
            "skill": s.skill,
            "salary": s.salary,
            "hired": s.hired,
            "cost": s.hire_cost,
        }
        for s in club.staff
    ]


class ListPlayerBody(BaseModel):
    listed: bool


@router.post("/players/{player_id}/list")
async def list_player(player_id: int, body: ListPlayerBody, user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    club = await get_user_club(db, user)
    player = next((p for p in club.players if p.id == player_id), None)
    if not player:
        raise HTTPException(404, "Игрок не найден")
    player.listed = body.listed
    await db.commit()
    return {"ok": True, "listed": player.listed}


class ExpandBody(BaseModel):
    type: str  # standard | comfort | vip


@router.post("/stadium/expand")
async def expand_stand(body: ExpandBody, user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    costs = {"standard": 350000, "comfort": 550000, "vip": 900000}
    add = {"standard": 1500, "comfort": 800, "vip": 400}
    if body.type not in costs:
        raise HTTPException(400, "Неверный тип трибуны")
    club = await get_user_club(db, user)
    cost = costs[body.type]
    if club.balance < cost:
        raise HTTPException(400, "Недостаточно средств")
    club.balance -= cost
    data = dict(club.stadium_data or {})
    data[body.type] = int(data.get(body.type, 0)) + add[body.type]
    club.stadium_data = data
    await db.commit()
    return {"ok": True, "balance": club.balance, "stadium": club.stadium_data}


class InfraBody(BaseModel):
    key: str


@router.post("/stadium/upgrade")
async def upgrade_infra(body: InfraBody, user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    if body.key not in ("parking", "shop", "training"):
        raise HTTPException(400, "Неверный ключ")
    club = await get_user_club(db, user)
    data = dict(club.stadium_data or {})
    lv = int(data.get(body.key, 1))
    if lv >= 3:
        raise HTTPException(400, "Максимальный уровень")
    cost = 400000 * lv
    if club.balance < cost:
        raise HTTPException(400, "Недостаточно средств")
    club.balance -= cost
    data[body.key] = lv + 1
    club.stadium_data = data
    await db.commit()
    return {"ok": True, "balance": club.balance, "stadium": club.stadium_data}


@router.post("/staff/{staff_id}/hire")
async def hire_staff(staff_id: int, user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    club = await get_user_club(db, user)
    member = next((s for s in club.staff if s.id == staff_id), None)
    if not member:
        raise HTTPException(404, "Сотрудник не найден")
    if member.hired:
        return {"ok": True, "hired": True}
    if club.balance < member.hire_cost:
        raise HTTPException(400, "Недостаточно средств")
    club.balance -= member.hire_cost
    member.hired = True
    await db.commit()
    return {"ok": True, "balance": club.balance}


class SettingsBody(BaseModel):
    lang: str | None = None
    theme: str | None = None


@router.post("/settings")
async def save_settings(body: SettingsBody, user: User = Depends(require_user), db: AsyncSession = Depends(get_db)):
    club = await get_user_club(db, user)
    settings = dict(club.settings or {})
    if body.lang in ("ru", "en"):
        settings["lang"] = body.lang
    if body.theme in ("gold", "mono"):
        settings["theme"] = body.theme
    club.settings = settings
    await db.commit()
    return {"ok": True, "settings": settings}
