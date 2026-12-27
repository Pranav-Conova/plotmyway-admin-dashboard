from app.config import get_settings

BOSS = {"email": "boss@example.com"}


async def test_everything_requires_sign_in(anyone):
    for path in ("auth/me", "agencies", "overview", "payments", "plans", "events"):
        assert (await anyone.get(f"/api/{path}")).status_code == 401, path
    assert (await anyone.post("/api/plans/defaults")).status_code == 401


async def test_dev_login(anyone):
    res = await anyone.post("/api/auth/dev-login", json={"email": "someone@example.com"})
    assert res.status_code == 403
    assert (await anyone.get("/api/auth/me")).status_code == 401
    assert (await anyone.post("/api/auth/dev-login", json=BOSS)).status_code == 204
    assert (await anyone.get("/api/auth/me")).json() == BOSS
    await anyone.post("/api/auth/logout")
    assert (await anyone.get("/api/auth/me")).status_code == 401


async def test_removed_admin_loses_access_at_once(admin, monkeypatch):
    monkeypatch.setattr(get_settings(), "admin_emails", "other@example.com")
    assert (await admin.get("/api/auth/me")).status_code == 401


async def test_dev_login_is_off_in_production(anyone, monkeypatch):
    monkeypatch.setattr(get_settings(), "app_env", "production")
    assert (await anyone.post("/api/auth/dev-login", json=BOSS)).status_code == 404


async def test_headers(anyone):
    res = await anyone.get("/api/health")
    assert res.headers["x-robots-tag"] == "noindex, nofollow"
    assert res.headers["x-frame-options"] == "DENY"
    del anyone.headers["X-Requested-With"]
    assert (await anyone.post("/api/auth/logout")).status_code == 403


async def test_site_serves_only_its_own_files(anyone):
    for path in ("/..%2f..%2fapi/pyproject.toml", "/%2e%2e/%2e%2e/api/pyproject.toml"):
        assert "plotmyway-admin" not in (await anyone.get(path)).text
