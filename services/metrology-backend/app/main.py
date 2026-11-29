from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1.router import router as v1_router
from app.core.config import settings
from app.core.database import Base, gauge_engine, metro_engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with gauge_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with metro_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "system": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "compliance": ["ISO/IEC 17025", "USP <1058>", "USP <621>", "USP <857>", "21 CFR Part 11"],
    }


app.include_router(v1_router, prefix="/api/v1", tags=["Calibration & AIQ"])
