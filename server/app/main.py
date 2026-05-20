import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from redis import Redis

from app.api.dependencies import set_redis_client
from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import RequestLoggingMiddleware, configure_logging
from app.core.security import hash_password
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import UserRole
from app.services.user_service import create_user, get_user_by_email

configure_logging()
settings = get_settings()
logger = logging.getLogger("primetrade")


def bootstrap_admin() -> None:
    if not settings.bootstrap_admin_email or not settings.bootstrap_admin_password:
        return

    db = SessionLocal()
    try:
        existing_admin = get_user_by_email(db, settings.bootstrap_admin_email)
        if existing_admin is None:
            create_user(
                db,
                name=settings.bootstrap_admin_name,
                email=settings.bootstrap_admin_email,
                hashed_password=hash_password(settings.bootstrap_admin_password),
                role=UserRole.ADMIN,
            )
            logger.info("bootstrap_admin_created", extra={"extra_data": {"email": settings.bootstrap_admin_email}})
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    logger.info(
        "database_connected",
        extra={"extra_data": {"database_backend": str(engine.url).split("://", 1)[0]}},
    )

    redis_client = None
    try:
        redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
        redis_client.ping()
        logger.info("redis_connected")
    except Exception as exc:
        logger.warning("redis_unavailable", extra={"extra_data": {"error": str(exc)}})

    set_redis_client(redis_client)
    bootstrap_admin()
    logger.info("application_started", extra={"extra_data": {"environment": settings.environment}})
    yield
    if redis_client is not None:
        redis_client.close()


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RequestLoggingMiddleware)

register_exception_handlers(app)
app.include_router(api_router, prefix=settings.api_v1_prefix)
