import json
import uuid
from datetime import timedelta

import httpx
import pytest
from fastapi import HTTPException

from app import main_api
from app.models import BillingEvent, Payment, Plan, Subscription, utcnow
from tests.conftest import add, seed_agency

DAY = timedelta(days=1)


async def subscribe(agency_id, plan, *, paid=True, **cols) -> Payment | None:
    now = utcnow()
    sub = Subscription(
        **{
            "id": uuid.uuid4(),
            "agency_id": agency_id,
            "plan_id": plan.id,
            "gateway_subscription_id": f"sub_{uuid.uuid4().hex[:8]}",
            "status": "active",
            "amount_minor": 499900,
            "currency": "INR",
            "started_at": now,
        }
        | cols
    )
    await add(sub)
    if not paid:
        return None
    payment = Payment(
        id=uuid.uuid4(),
        agency_id=agency_id,
        subscription_id=sub.id,
        gateway_payment_id=f"pay_{uuid.uuid4().hex[:8]}",
        amount_minor=589900,
        currency="INR",
        status="succeeded",
        created_at=now,
    )
    await add(payment)
    return payment


@pytest.fixture
async def team():
    plan = Plan(
        id=uuid.uuid4(), name="Team", description="", amount_minor=6000, currency="USD", seats=5
    )
    await add(plan)
    return plan


async def test_overview(admin, team):
    ids = [await seed_agency(n, f"{n}@example.com") for n in ("ok", "bad", "gone", "trial")]
    await subscribe(ids[0], team)
    duplicate = await subscribe(ids[0], team, status="cancelled", is_duplicate=True)
    await subscribe(ids[1], team, status="on_hold")
    await subscribe(
        ids[2], team, status="cancelled", cancelled_at=utcnow(), cancel_feedback="too_expensive"
    )
    await subscribe(ids[3], team, paid=False)  # card on file, not charged yet
    await add(BillingEvent(type="payment.failed", received_at=utcnow(), error="boom"))
    o = (await admin.get("/api/overview")).json()
    assert (o["monthly_revenue_minor"], o["subscribers"]) == (6000, 1)
    assert [e["agency_name"] for e in o["payments_failing"]] == ["bad"]
    assert [(e["agency_name"], e["note"]) for e in o["cancellations"]] == [
        ("gone", "too_expensive")
    ]
    assert (o["duplicates_to_refund"], o["events_failed"]) == (1, 1)
    to_refund = (await admin.get("/api/payments?to_refund=true")).json()
    assert [p["id"] for p in to_refund] == [str(duplicate.id)]
    assert (await admin.get("/api/plans")).json()[0]["subscribers"] == 3
    assert len((await admin.get("/api/events?failed=true")).json()) == 1


async def test_agency_shows_its_plan(admin, team):
    a = await seed_agency("A", "a@example.com", paid_until=utcnow() + DAY)
    await subscribe(a, team)
    d = (await admin.get(f"/api/agencies/{a}")).json()
    assert (d["status"], d["plan"], d["subscriptions"][0]["plan"]) == ("active", "Team", "Team")
    assert d["payments"][0]["currency"] == "INR"


async def test_payments_page_through(admin, team):
    a = await seed_agency("A", "a@example.com")
    first, second = await subscribe(a, team), await subscribe(a, team)
    page = (await admin.get(f"/api/payments?before={second.id}")).json()
    assert [p["id"] for p in page] == [str(first.id)]


async def test_calls_to_the_main_app_are_signed():
    seen: list[httpx.Request] = []

    def ok(request):
        seen.append(request)
        return httpx.Response(204)

    await main_api.post(
        "/plans/defaults", "boss@example.com", {"a": 1}, transport=httpx.MockTransport(ok)
    )
    r = seen[0]
    assert str(r.url) == "http://main/api/internal/billing/plans/defaults"
    assert json.loads(r.content) == {"a": 1}
    assert r.headers["x-admin-signature"] == main_api.signature(
        "test-secret",
        "POST",
        r.url.path,
        r.headers["x-admin-timestamp"],
        "boss@example.com",
        r.content,
    )


@pytest.mark.parametrize(
    ("status", "body", "expected"),
    [
        (409, {"detail": "Already refunded."}, (409, "Already refunded.")),
        (500, {}, (502, main_api.UNREACHABLE)),
        (401, {"detail": "Invalid signature"}, (502, None)),
    ],
)
async def test_problems_from_the_main_app(status, body, expected):
    transport = httpx.MockTransport(lambda _: httpx.Response(status, json=body))
    with pytest.raises(HTTPException) as e:
        await main_api.post("/x", "boss@example.com", transport=transport)
    assert e.value.status_code == expected[0]
    if expected[1]:
        assert e.value.detail == expected[1]
