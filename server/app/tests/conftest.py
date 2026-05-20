import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["REDIS_URL"] = "redis://localhost:6379/15"
os.environ["JWT_SECRET"] = "test-secret-key-with-at-least-32-bytes"
os.environ["BOOTSTRAP_ADMIN_EMAIL"] = ""
os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = ""

from app.api.dependencies import get_cache_service
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.services.cache import CacheService

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class DummyCacheService(CacheService):
    def __init__(self):
        super().__init__(None)
        self.task_cache = {}

    def get_task_list(self, user_id: int, is_admin: bool):
        return self.task_cache.get((user_id, is_admin))

    def set_task_list(self, user_id: int, is_admin: bool, tasks):
        self.task_cache[(user_id, is_admin)] = [task.model_dump(mode="json") for task in tasks]

    def invalidate_task_lists(self, owner_id: int) -> None:
        self.task_cache.pop((owner_id, False), None)
        admin_keys = [key for key in self.task_cache if isinstance(key, tuple) and key[1] is True]
        for key in admin_keys:
            self.task_cache.pop(key, None)


dummy_cache = DummyCacheService()


def override_get_db() -> Generator:
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


def override_cache():
    return dummy_cache


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    dummy_cache.task_cache.clear()
    yield


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_cache_service] = override_cache
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
