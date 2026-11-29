from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from app.core.config import settings


class Base(DeclarativeBase):
    pass


gauge_engine = create_async_engine(settings.GAUGE_DATABASE_URL, echo=False, future=True)
metro_engine = create_async_engine(settings.METRO_DATABASE_URL, echo=False, future=True)

GaugeSessionLocal = async_sessionmaker(gauge_engine, class_=AsyncSession, expire_on_commit=False)
MetroSessionLocal = async_sessionmaker(metro_engine, class_=AsyncSession, expire_on_commit=False)


async def get_gauge_db() -> AsyncGenerator[AsyncSession, None]:
    async with GaugeSessionLocal() as session:
        yield session


async def get_metro_db() -> AsyncGenerator[AsyncSession, None]:
    async with MetroSessionLocal() as session:
        yield session
