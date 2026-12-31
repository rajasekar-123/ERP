from tests.conftest import PW, auth, register


async def test_register_login_me(client):
    t = await register(client, "Acme", "a@acme.example.com")
    r = await client.get("/api/v1/auth/me", headers=auth(t))
    assert r.status_code == 200
    body = r.json()
    assert body["user"]["email"] == "a@acme.example.com"
    assert "users:create" in body["permissions"]
    assert body["user"]["roles"][0]["name"] == "Company Admin"


async def test_weak_password_rejected(client):
    r = await client.post("/api/v1/auth/register-company", json={
        "company_name": "X Co", "admin_name": "Xavier", "email": "x@x.example.com", "password": "short"})
    assert r.status_code == 422


async def test_duplicate_email_conflict(client):
    await register(client, "Acme", "a@acme.example.com")
    r = await client.post("/api/v1/auth/register-company", json={
        "company_name": "Other", "admin_name": "Other Admin", "email": "A@ACME.example.com", "password": PW})
    assert r.status_code == 409


async def test_bad_login(client):
    await register(client, "Acme", "a@acme.example.com")
    for email, pw in [("a@acme.example.com", "wrong-Password1"), ("nobody@acme.example.com", PW)]:
        r = await client.post("/api/v1/auth/login", json={"email": email, "password": pw})
        assert r.status_code == 401
        assert r.json()["error"]["message"] == "Invalid credentials"  # no user enumeration


async def test_unauthenticated_and_garbage_token(client):
    assert (await client.get("/api/v1/auth/me")).status_code == 401
    r = await client.get("/api/v1/auth/me", headers={"Authorization": "Bearer abc.def.ghi"})
    assert r.status_code == 401


async def test_refresh_rotation_and_reuse_detection(client):
    t = await register(client, "Acme", "a@acme.example.com")
    r1 = await client.post("/api/v1/auth/refresh", json={"refresh_token": t["refresh_token"]})
    assert r1.status_code == 200
    t2 = r1.json()
    assert t2["refresh_token"] != t["refresh_token"]
    # replaying the old token is theft: rejected AND the new token's family is revoked
    assert (await client.post("/api/v1/auth/refresh", json={"refresh_token": t["refresh_token"]})).status_code == 401
    assert (await client.post("/api/v1/auth/refresh", json={"refresh_token": t2["refresh_token"]})).status_code == 401


async def test_access_token_cannot_be_used_as_refresh(client):
    t = await register(client, "Acme", "a@acme.example.com")
    r = await client.post("/api/v1/auth/refresh", json={"refresh_token": t["access_token"]})
    assert r.status_code == 401


async def test_logout_revokes(client):
    t = await register(client, "Acme", "a@acme.example.com")
    assert (await client.post("/api/v1/auth/logout", json={"refresh_token": t["refresh_token"]})).status_code == 204
    assert (await client.post("/api/v1/auth/refresh", json={"refresh_token": t["refresh_token"]})).status_code == 401


async def test_rate_limit(client):
    from app.core.config import get_settings
    n = get_settings().auth_rate_limit_per_minute
    codes = [(await client.post("/api/v1/auth/login", json={"email": "a@a.example.com", "password": "x"})).status_code
             for _ in range(n + 2)]
    assert codes[-1] == 429
