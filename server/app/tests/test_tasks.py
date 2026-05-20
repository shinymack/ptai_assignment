from app.tests.conftest import TestingSessionLocal


def login(client, email, password, name="User"):
    """Registers and logs in a user. TestClient stores cookies automatically,
    so subsequent requests are authenticated without manual headers."""
    client.post("/api/v1/auth/register", json={"name": name, "email": email, "password": password})
    client.post("/api/v1/auth/login", json={"email": email, "password": password})


def test_task_crud_flow(client):
    login(client, "nina@example.com", "supersecret", "Nina")

    create_response = client.post(
        "/api/v1/tasks",
        json={"title": "Review FastAPI structure", "description": "Keep it clean", "status": "pending"},
    )
    assert create_response.status_code == 201
    task_id = create_response.json()["id"]

    list_response = client.get("/api/v1/tasks")
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1

    update_response = client.put(f"/api/v1/tasks/{task_id}", json={"status": "completed"})
    assert update_response.status_code == 200
    assert update_response.json()["status"] == "completed"

    delete_response = client.delete(f"/api/v1/tasks/{task_id}")
    assert delete_response.status_code == 204


def test_user_cannot_access_another_users_task(client):
    # Use two separate TestClient instances so each has its own cookie jar.
    from app.main import app
    from app.api.dependencies import get_cache_service, get_db
    from app.tests.conftest import override_get_db, override_cache, DummyCacheService
    from fastapi.testclient import TestClient

    dummy = DummyCacheService()
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_cache_service] = lambda: dummy

    with TestClient(app) as client_one, TestClient(app) as client_two:
        login(client_one, "one@example.com", "supersecret", "One")
        login(client_two, "two@example.com", "supersecret", "Two")

        create_response = client_one.post(
            "/api/v1/tasks",
            json={"title": "Private Task", "description": "", "status": "pending"},
        )
        task_id = create_response.json()["id"]

        forbidden_response = client_two.get(f"/api/v1/tasks/{task_id}")
        assert forbidden_response.status_code == 403


def test_admin_can_list_users(client):
    from app.core.security import hash_password
    from app.models.user import UserRole
    from app.services.user_service import create_user

    db = TestingSessionLocal()
    try:
        create_user(
            db,
            name="Admin",
            email="admin@example.com",
            hashed_password=hash_password("supersecret"),
            role=UserRole.ADMIN,
        )
    finally:
        db.close()

    client.post("/api/v1/auth/login", json={"email": "admin@example.com", "password": "supersecret"})
    users_response = client.get("/api/v1/users")
    assert users_response.status_code == 200
    assert users_response.json()[0]["role"] == "admin"
