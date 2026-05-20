def test_register_and_login_flow(client):
    register_response = client.post(
        "/api/v1/auth/register",
        json={"name": "Asha", "email": "asha@example.com", "password": "supersecret"},
    )
    assert register_response.status_code == 201
    assert register_response.json()["user"]["role"] == "user"
    # Tokens are now in httpOnly cookies, not the response body.
    assert "access_token" in register_response.cookies

    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "asha@example.com", "password": "supersecret"},
    )
    assert login_response.status_code == 200
    assert "access_token" in login_response.cookies


def test_duplicate_registration_is_rejected(client):
    payload = {"name": "Asha", "email": "asha@example.com", "password": "supersecret"}
    client.post("/api/v1/auth/register", json=payload)
    second_response = client.post("/api/v1/auth/register", json=payload)
    assert second_response.status_code == 409


def test_invalid_login_is_rejected(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "missing@example.com", "password": "supersecret"},
    )
    assert response.status_code == 401
