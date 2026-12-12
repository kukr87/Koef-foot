from datetime import datetime, timezone
from sqlalchemy import String, Integer, Boolean, Float, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True, index=True)
    phone: Mapped[str | None] = mapped_column(String(32), unique=True, nullable=True, index=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    display_name: Mapped[str] = mapped_column(String(120), default="Manager")
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    telegram_id: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True, index=True)
    vk_id: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True, index=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_login: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    club: Mapped["Club"] = relationship(back_populates="owner", uselist=False)


class OTPCode(Base):
    __tablename__ = "otp_codes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    target: Mapped[str] = mapped_column(String(255), index=True)  # email or phone
    code: Mapped[str] = mapped_column(String(8))
    purpose: Mapped[str] = mapped_column(String(32), default="login")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Club(Base):
    __tablename__ = "clubs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    name: Mapped[str] = mapped_column(String(120), default="Favourite FC")
    balance: Mapped[int] = mapped_column(Integer, default=12_450_000)
    division: Mapped[int] = mapped_column(Integer, default=1)
    season: Mapped[int] = mapped_column(Integer, default=1)
    stadium_data: Mapped[dict] = mapped_column(JSON, default=lambda: {
        "standard": 12000, "comfort": 4500, "vip": 2000,
        "parking": 1, "shop": 1, "training": 1
    })
    settings: Mapped[dict] = mapped_column(JSON, default=lambda: {"lang": "ru", "theme": "gold"})
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    owner: Mapped["User"] = relationship(back_populates="club")
    players: Mapped[list["Player"]] = relationship(back_populates="club", cascade="all, delete-orphan")
    staff: Mapped[list["StaffMember"]] = relationship(back_populates="club", cascade="all, delete-orphan")


class Player(Base):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    club_id: Mapped[int] = mapped_column(ForeignKey("clubs.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    name_en: Mapped[str | None] = mapped_column(String(120), nullable=True)
    position: Mapped[str] = mapped_column(String(8), default="CM")
    age: Mapped[int] = mapped_column(Integer, default=22)
    rating: Mapped[int] = mapped_column(Integer, default=65)
    form: Mapped[int] = mapped_column(Integer, default=7)
    skills: Mapped[dict] = mapped_column(JSON, default=dict)
    listed: Mapped[bool] = mapped_column(Boolean, default=False)
    photo_seed: Mapped[str | None] = mapped_column(String(64), nullable=True)

    club: Mapped["Club"] = relationship(back_populates="players")


class StaffMember(Base):
    __tablename__ = "staff"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    club_id: Mapped[int] = mapped_column(ForeignKey("clubs.id"), index=True)
    role_key: Mapped[str] = mapped_column(String(32))
    name: Mapped[str] = mapped_column(String(120))
    name_en: Mapped[str | None] = mapped_column(String(120), nullable=True)
    skill: Mapped[int] = mapped_column(Integer, default=70)
    salary: Mapped[int] = mapped_column(Integer, default=20000)
    hired: Mapped[bool] = mapped_column(Boolean, default=False)
    hire_cost: Mapped[int] = mapped_column(Integer, default=150000)

    club: Mapped["Club"] = relationship(back_populates="staff")


class SiteSetting(Base):
    __tablename__ = "site_settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text, default="")
