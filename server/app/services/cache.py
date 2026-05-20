import json
import logging
from collections.abc import Sequence

from redis import Redis
from redis.exceptions import RedisError

from app.core.config import get_settings
from app.schemas.task import TaskPublic

logger = logging.getLogger("primetrade")


class CacheService:
    def __init__(self, redis_client: Redis | None):
        self.redis_client = redis_client
        self.settings = get_settings()

    def _safe_execute(self, action):
        if self.redis_client is None:
            return None
        try:
            return action()
        except RedisError as exc:
            logger.warning("redis_operation_failed", extra={"extra_data": {"error": str(exc)}})
            return None

    def task_list_key(self, user_id: int, is_admin: bool) -> str:
        scope = "admin" if is_admin else f"user:{user_id}"
        return f"tasks:{scope}"

    def get_task_list(self, user_id: int, is_admin: bool) -> list[dict] | None:
        key = self.task_list_key(user_id, is_admin)
        data = self._safe_execute(lambda: self.redis_client.get(key))
        return json.loads(data) if data else None

    def set_task_list(self, user_id: int, is_admin: bool, tasks: Sequence[TaskPublic]) -> None:
        key = self.task_list_key(user_id, is_admin)
        payload = json.dumps([task.model_dump(mode="json") for task in tasks])
        self._safe_execute(
            lambda: self.redis_client.setex(
                key,
                self.settings.task_cache_ttl_seconds,
                payload,
            )
        )

    def invalidate_task_lists(self, owner_id: int) -> None:
        self._safe_execute(lambda: self.redis_client.delete(self.task_list_key(owner_id, False), "tasks:admin"))

