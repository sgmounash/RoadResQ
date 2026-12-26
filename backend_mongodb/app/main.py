from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import CORS_ORIGINS
from app.core.errors import register_error_handlers
from app.database.connection import (
    connect_to_database,
    close_database_connection,
    get_database,
)
from app.database.indexes import create_indexes

from app.routes.incidents import router as incidents_router
from app.routes.hospitals import router as hospitals_router
from app.routes.ambulances import router as ambulances_router
from app.routes.communications import router as communications_router
from app.routes.handovers import router as handovers_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    connect_to_database()
    create_indexes(get_database())
    yield
    close_database_connection()


app = FastAPI(
    title="RoadResQ API",
    description=(
        "Prototype backend for accident reporting and emergency coordination. "
        "Not connected to real emergency services or hospitals."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

if CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Content-Type", "X-API-Key"],
    )

register_error_handlers(app)

app.include_router(incidents_router)
app.include_router(hospitals_router)
app.include_router(ambulances_router)
app.include_router(communications_router)
app.include_router(handovers_router)


@app.get("/")
def root():
    return {
        "success": True,
        "message": "RoadResQ API is running.",
        "prototype": True,
    }


@app.get("/health")
def health():
    return {
        "success": True,
        "status": "healthy",
        "service": "RoadResQ API",
    }
