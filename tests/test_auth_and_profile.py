def test_register_login_and_get_me(client):
    payload = {
        "email": "hai.test@example.com",
        "password": "StrongPassword123!",
        "full_name": "Le Hoang Hai",
    }
    res_register = client.post("/api/v1/auth/register", json=payload)
    assert res_register.status_code in (200, 201)

    res_login = client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert res_login.status_code == 200
    token = res_login.json()["access_token"]
    assert token

    res_me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res_me.status_code == 200
    assert res_me.json()["email"] == payload["email"]