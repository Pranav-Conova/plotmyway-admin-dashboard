from datetime import timedelta

from app.models import Itinerary, TrialClaim, utcnow
from tests.conftest import add, seed_agency

DAY = timedelta(days=1)


async def detail(c, agency_id) -> dict:
    res = await c.get(f"/api/agencies/{agency_id}")
    assert res.status_code == 200, res.text
    return res.json()


async def post(c, path: str, body: dict | None = None) -> int:
    return (await c.post(f"/api/{path}", json=body or {})).status_code


async def test_list_filter_and_search(admin):
    old = await seed_agency("Old", "asha@example.com", trial_ends_at=utcnow() - DAY)
    await seed_agency("New", "ben@example.com")
    await add(Itinerary(agency_id=old), Itinerary(agency_id=old))
    rows = (await admin.get("/api/agencies?status=expired")).json()
    assert [(r["name"], r["members"], r["itineraries"], r["owner_email"]) for r in rows] == [
        ("Old", 1, 2, "asha@example.com")
    ]
    assert [r["name"] for r in (await admin.get("/api/agencies?q=BEN@")).json()] == ["New"]
    assert (await admin.get("/api/agencies?q=%25")).json() == []


async def test_extend_trial(admin):
    ended = await seed_agency("Ended", "a@example.com", trial_ends_at=utcnow() - 5 * DAY)
    running = await seed_agency("Running", "b@example.com", trial_ends_at=utcnow() + 2 * DAY)
    assert await post(admin, f"agencies/{ended}/extend-trial", {"days": 7}) == 204
    assert await post(admin, f"agencies/{running}/extend-trial", {"days": 3}) == 204
    d = await detail(admin, ended)
    assert (d["status"], d["days_left"]) == ("trialing", 7)
    assert [(a["action"], a["admin_email"]) for a in d["actions"]] == [
        ("extend_trial", "boss@example.com")
    ]
    assert (await detail(admin, running))["days_left"] == 5
    for days in (0, 91):
        assert await post(admin, f"agencies/{ended}/extend-trial", {"days": days}) == 422


async def test_free_access_and_suspension(admin):
    a = await seed_agency("A", "a@example.com", trial_ends_at=utcnow() - DAY)
    until = (utcnow() + 30 * DAY).isoformat()
    steps = [
        ("free-access", {"until": until}, "active"),
        ("suspend", {"reason": "Fraud"}, "suspended"),
        ("unsuspend", None, "active"),
        ("free-access", {"until": None}, "expired"),
    ]
    for action, body, status in steps:
        assert await post(admin, f"agencies/{a}/{action}", body) == 204
        assert (await detail(admin, a))["status"] == status
    assert len((await detail(admin, a))["actions"]) == 4


async def test_flag_and_review(admin):
    first = await seed_agency("First", "a@example.com")
    again = await seed_agency("Again", "a+2@example.com")
    claim = TrialClaim(
        agency_id=again,
        canonical_email="a@example.com",
        outcome="blocked",
        reason="Same email",
        matched_agency_id=first,
    )
    await add(claim)
    assert [r["name"] for r in (await admin.get("/api/agencies?flagged=true")).json()] == ["Again"]
    assert (await detail(admin, again))["claims"][0]["matched_agency_name"] == "First"
    assert await post(admin, f"claims/{claim.id}/review") == 204
    assert (await detail(admin, again))["flagged"] is False
