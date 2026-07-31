def test_register_and_login(client):
    register_response = client.post(
        "/auth/register", json={"email": "student@example.com", "password": "supersecret"}
    )
    assert register_response.status_code == 201
    assert "access_token" in register_response.json()

    login_response = client.post(
        "/auth/login", json={"email": "student@example.com", "password": "supersecret"}
    )
    assert login_response.status_code == 200
    assert "access_token" in login_response.json()


def test_login_with_wrong_password_fails(client):
    client.post("/auth/register", json={"email": "student@example.com", "password": "supersecret"})

    login_response = client.post(
        "/auth/login", json={"email": "student@example.com", "password": "wrong"}
    )
    assert login_response.status_code == 401


def test_duplicate_registration_fails(client):
    client.post("/auth/register", json={"email": "student@example.com", "password": "supersecret"})
    second_response = client.post(
        "/auth/register", json={"email": "student@example.com", "password": "other"}
    )
    assert second_response.status_code == 400


def test_notes_endpoint_requires_auth(client):
    response = client.get("/notes")
    assert response.status_code == 401
