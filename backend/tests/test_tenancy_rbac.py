from tests.conftest import PW, auth, register


async def _create_user(client, tok, email, role_names, status=201):
    roles = (await client.get("/api/v1/roles", headers=auth(tok))).json()
    ids = [r["id"] for r in roles if r["name"] in role_names]
    r = await client.post("/api/v1/users", headers=auth(tok), json={
        "email": email, "full_name": "Some Person", "password": PW, "role_ids": ids})
    assert r.status_code == status, r.text
    return r.json()


async def _login(client, email):
    r = await client.post("/api/v1/auth/login", json={"email": email, "password": PW})
    assert r.status_code == 200
    return r.json()


async def test_tenants_cannot_see_each_other(client, two_tenants):
    a, b = two_tenants
    await _create_user(client, a, "sales@acme.example.com", ["Sales Executive"])
    ua = (await client.get("/api/v1/users", headers=auth(a))).json()
    ub = (await client.get("/api/v1/users", headers=auth(b))).json()
    assert ua["total"] == 2 and ub["total"] == 1
    assert {u["email"] for u in ub["items"]} == {"admin@globex.example.com"}
    # roles are per-tenant too
    ra = {r["id"] for r in (await client.get("/api/v1/roles", headers=auth(a))).json()}
    rb = {r["id"] for r in (await client.get("/api/v1/roles", headers=auth(b))).json()}
    assert ra.isdisjoint(rb)


async def test_cross_tenant_object_access_is_404(client, two_tenants):
    a, b = two_tenants
    victim = await _create_user(client, a, "v@acme.example.com", ["Employee"])
    # tenant B tries to edit/deactivate tenant A's user by id
    r = await client.patch(f"/api/v1/users/{victim['id']}", headers=auth(b), json={"is_active": False})
    assert r.status_code == 404
    arole = (await client.get("/api/v1/roles", headers=auth(a))).json()[0]["id"]
    r = await client.put(f"/api/v1/roles/{arole}", headers=auth(b),
                         json={"name": "Pwned", "permissions": ["users:view"]})
    assert r.status_code == 404
    # B cannot assign A's role to its own user
    me_b = (await client.get("/api/v1/auth/me", headers=auth(b))).json()["user"]["id"]
    r = await client.patch(f"/api/v1/users/{me_b}", headers=auth(b), json={"role_ids": [arole]})
    assert r.status_code == 404
    # A's data intact
    assert (await client.get("/api/v1/users", headers=auth(a))).json()["total"] == 2


async def test_audit_logs_isolated(client, two_tenants):
    a, b = two_tenants
    await _create_user(client, a, "x@acme.example.com", ["Employee"])
    la = (await client.get("/api/v1/audit-logs", headers=auth(a))).json()
    lb = (await client.get("/api/v1/audit-logs", headers=auth(b))).json()
    assert any(i["action"] == "user.create" for i in la["items"])
    assert not any(i["action"] == "user.create" for i in lb["items"])


async def test_permission_denied_for_low_role(client, two_tenants):
    a, _ = two_tenants
    await _create_user(client, a, "emp@acme.example.com", ["Employee"])
    emp = await _login(client, "emp@acme.example.com")
    assert (await client.get("/api/v1/dashboard/summary", headers=auth(emp))).status_code == 200
    for method, path in [("get", "/api/v1/users"), ("get", "/api/v1/roles"), ("get", "/api/v1/audit-logs"),
                         ("get", "/api/v1/company")]:
        assert (await getattr(client, method)(path, headers=auth(emp))).status_code == 403, path
    r = await client.post("/api/v1/users", headers=auth(emp), json={
        "email": "z@acme.example.com", "full_name": "Zed Zed", "password": PW})
    assert r.status_code == 403


async def test_dashboard_recent_activity_requires_audit_permission(client, two_tenants):
    a, _ = two_tenants
    await _create_user(client, a, "emp@acme.example.com", ["Employee"])
    emp = await _login(client, "emp@acme.example.com")
    assert (await client.get("/api/v1/dashboard/summary", headers=auth(emp))).json()["recent_activity"] == []
    adm = (await client.get("/api/v1/dashboard/summary", headers=auth(a))).json()
    assert adm["recent_activity"] and adm["users"]["total"] == 2


async def test_no_privilege_escalation(client, two_tenants):
    a, _ = two_tenants
    # HR Manager holds users:view only -> grant a delegated user-admin role with users:create/edit + roles:*
    r = await client.post("/api/v1/roles", headers=auth(a), json={
        "name": "Delegated", "permissions": ["users:view", "users:create", "users:edit", "roles:view"]})
    assert r.status_code == 201
    await _create_user(client, a, "del@acme.example.com", ["Delegated"])
    d = await _login(client, "del@acme.example.com")
    roles = {x["name"]: x["id"] for x in (await client.get("/api/v1/roles", headers=auth(d))).json()}
    # cannot hand out Company Admin (has perms the delegate lacks)
    r = await client.post("/api/v1/users", headers=auth(d), json={
        "email": "evil@acme.example.com", "full_name": "Evil Twin", "password": PW, "role_ids": [roles["Company Admin"]]})
    assert r.status_code == 403
    # cannot self-promote
    me = (await client.get("/api/v1/auth/me", headers=auth(d))).json()["user"]["id"]
    r = await client.patch(f"/api/v1/users/{me}", headers=auth(d), json={"role_ids": [roles["Company Admin"]]})
    assert r.status_code == 403


async def test_role_rules(client, two_tenants):
    a, _ = two_tenants
    roles = {x["name"]: x for x in (await client.get("/api/v1/roles", headers=auth(a))).json()}
    assert (await client.delete(f"/api/v1/roles/{roles['Employee']['id']}", headers=auth(a))).status_code == 409
    assert (await client.put(f"/api/v1/roles/{roles['Company Admin']['id']}", headers=auth(a),
                             json={"name": "Company Admin", "permissions": ["users:view"]})).status_code == 409
    bad = await client.post("/api/v1/roles", headers=auth(a), json={"name": "Bogus", "permissions": ["nope:fly"]})
    assert bad.status_code == 409
    c = await client.post("/api/v1/roles", headers=auth(a), json={"name": "Custom", "permissions": ["crm:view"]})
    assert c.status_code == 201
    assert (await client.post("/api/v1/roles", headers=auth(a), json={"name": "Custom", "permissions": []})).status_code == 409
    assert (await client.delete(f"/api/v1/roles/{c.json()['id']}", headers=auth(a))).status_code == 204


async def test_cannot_deactivate_self_and_deactivated_user_locked_out(client, two_tenants):
    a, _ = two_tenants
    me = (await client.get("/api/v1/auth/me", headers=auth(a))).json()["user"]["id"]
    assert (await client.patch(f"/api/v1/users/{me}", headers=auth(a), json={"is_active": False})).status_code == 409
    u = await _create_user(client, a, "tmp@acme.example.com", ["Employee"])
    tok = await _login(client, "tmp@acme.example.com")
    await client.patch(f"/api/v1/users/{u['id']}", headers=auth(a), json={"is_active": False})
    assert (await client.get("/api/v1/auth/me", headers=auth(tok))).status_code == 401
    assert (await client.post("/api/v1/auth/refresh", json={"refresh_token": tok["refresh_token"]})).status_code == 401


async def test_plan_user_limit(client, two_tenants):
    a, _ = two_tenants
    for i in range(9):  # plan allows 10 incl. admin
        await _create_user(client, a, f"u{i}@acme.example.com", ["Employee"])
    r = await client.post("/api/v1/users", headers=auth(a), json={
        "email": "over@acme.example.com", "full_name": "Over Limit", "password": PW})
    assert r.status_code == 403


async def test_branches_and_company_settings(client, two_tenants):
    a, b = two_tenants
    r = await client.post("/api/v1/branches", headers=auth(a), json={"code": "HQ", "name": "Head Office"})
    assert r.status_code == 201
    assert (await client.post("/api/v1/branches", headers=auth(a), json={"code": "HQ", "name": "Dup"})).status_code == 409
    assert (await client.get("/api/v1/branches", headers=auth(b))).json() == []  # same code allowed in other tenant
    assert (await client.post("/api/v1/branches", headers=auth(b), json={"code": "HQ", "name": "Globex HQ"})).status_code == 201
    r = await client.patch("/api/v1/company", headers=auth(a), json={"branding": {"primary": "#0a7"}, "currencies": ["USD", "EUR"]})
    assert r.status_code == 200 and r.json()["currencies"] == ["USD", "EUR"]
    r = await client.patch("/api/v1/company", headers=auth(a), json={"enabled_modules": ["crm", "teleportation"]})
    assert r.status_code == 403
    assert (await client.get("/api/v1/company", headers=auth(b))).json()["branding"] == {}


async def test_pagination_and_search(client, two_tenants):
    a, _ = two_tenants
    for i in range(5):
        await _create_user(client, a, f"p{i}@acme.example.com", ["Employee"])
    r = (await client.get("/api/v1/users?page=2&page_size=2", headers=auth(a))).json()
    assert r["total"] == 6 and len(r["items"]) == 2 and r["page"] == 2
    r = (await client.get("/api/v1/users?q=p3@", headers=auth(a))).json()
    assert r["total"] == 1
    assert (await client.get("/api/v1/users?page_size=1000", headers=auth(a))).status_code == 422
