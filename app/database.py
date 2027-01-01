from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy import create_engine, String, Integer, Text, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

def now():
    return datetime.now(timezone.utc)

class Base(DeclarativeBase):
    pass

class Email(Base):
    __tablename__ = "emails"
    __table_args__ = (UniqueConstraint("source", "email_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(16))
    email_id: Mapped[str] = mapped_column(String(256))
    sender: Mapped[str] = mapped_column(String(512))
    subject: Mapped[str] = mapped_column(String(512))
    received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class AIResult(Base):
    __tablename__ = "classifications"
    email_pk: Mapped[int] = mapped_column(ForeignKey("emails.id"), primary_key=True)
    category: Mapped[str] = mapped_column(String(32), index=True)
    priority: Mapped[str] = mapped_column(String(16))
    actionable: Mapped[bool]
    provider: Mapped[str] = mapped_column(String(32))
    payload: Mapped[str] = mapped_column(Text)

class Task(Base):
    __tablename__ = "tasks"
    email_pk: Mapped[int] = mapped_column(ForeignKey("emails.id"), primary_key=True)
    card_id: Mapped[str] = mapped_column(String(128))
    url: Mapped[str | None] = mapped_column(Text, nullable=True)
    mode: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class Execution(Base):
    __tablename__ = "executions"
    id: Mapped[int] = mapped_column(primary_key=True)
    email_pk: Mapped[int] = mapped_column(ForeignKey("emails.id"))
    stage: Mapped[str] = mapped_column(String(32))
    outcome: Mapped[str] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

class ErrorLog(Base):
    __tablename__ = "errors"
    id: Mapped[int] = mapped_column(primary_key=True)
    email_pk: Mapped[int] = mapped_column(ForeignKey("emails.id"))
    stage: Mapped[str] = mapped_column(String(32))
    message: Mapped[str] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)

def make_database(url):
    if url.startswith("sqlite:///") and not url.endswith(":memory:"):
        Path(url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(url, connect_args={"check_same_thread":False, "timeout":30} if url.startswith("sqlite") else {})
    Base.metadata.create_all(engine)
    return sessionmaker(engine, expire_on_commit=False)
