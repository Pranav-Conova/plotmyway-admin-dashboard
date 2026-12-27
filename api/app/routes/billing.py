"""Money: the overview, payments, plans and webhook log. Reads come from the database; changes
go through the main app (app/main_api.py)."""

import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import main_api
from app.access import has_status, status_column
from app.auth import require_admin
from app.db import get_db
from app.models import Agency, BillingEvent, Payment, Plan, Subscription, TrialClaim, utcnow
from app.routes.agencies import LIVE, NEEDS_REVIEW
from app.schemas import (
    CancelSubscription,
    Ending,
    EventOut,
    NewPlan,
    Overview,
    PaymentOut,
    PlanOut,
    Reason,
)

router = APIRouter(prefix="/api", dependencies=[Depends(require_admin)])

STATUSES = ("active", "trialing", "expired", "suspended")


@router.get("/overview", response_model=Overview)
async def overview(db: AsyncSession = Depends(get_db)):
    now = utcnow()
    status = status_column(now).label("status")
    counts = dict((await db.execute(select(status, func.count()).group_by(status))).all())

    # Paid at least once and up to date: not in a trial, and not ending.
    paid = select(Payment.subscription_id).where(
        Payment.status == "succeeded", Payment.amount_minor > 0
    )
    revenue, subscribers = (
        await db.execute(
            select(func.coalesce(func.sum(Plan.amount_minor), 0), func.count())
            .select_from(Subscription)
            .join(Plan, Plan.id == Subscription.plan_id)
            .where(
                Subscription.status == "active",
                Subscription.cancel_at_period_end.is_(False),
                Subscription.is_duplicate.is_(False),
                Subscription.id.in_(paid),
            )
        )
    ).one()

    async def endings(at, note, *where) -> list[Ending]:
        rows = await db.execute(
            select(Agency.id, Agency.name, at, note)
            .join(Subscription, Subscription.agency_id == Agency.id)
            .where(Subscription.is_duplicate.is_(False), *where)
            .order_by(at.desc())
            .limit(20)
        )
        return [Ending(agency_id=i, agency_name=n, at=t, note=x) for i, n, t, x in rows]

    trials = await db.execute(
        select(Agency.id, Agency.name, Agency.trial_ends_at)
        .where(has_status("trialing", now), Agency.trial_ends_at < now + timedelta(days=3))
        .order_by(Agency.trial_ends_at)
        .limit(20)
    )

    async def count(model, *where) -> int:
        return await db.scalar(select(func.count()).select_from(model).where(*where)) or 0

    return Overview(
        agencies={s: counts.get(s, 0) for s in STATUSES},
        monthly_revenue_minor=revenue,
        subscribers=subscribers,
        trials_ending=[Ending(agency_id=i, agency_name=n, at=t) for i, n, t in trials],
        payments_failing=await endings(
            Subscription.synced_at,
            Subscription.status,
            Subscription.status.in_(("past_due", "on_hold")),
        ),
        cancellations=await endings(
            Subscription.cancelled_at,
            Subscription.cancel_feedback,
            Subscription.cancelled_at > now - timedelta(days=30),
        ),
        duplicates_to_refund=await db.scalar(
            select(func.count())
            .select_from(Payment)
            .join(Subscription, Subscription.id == Payment.subscription_id)
            .where(
                Subscription.is_duplicate,
                Payment.status == "succeeded",
                Payment.amount_minor > 0,
                Payment.refund_status.is_(None),
            )
        )
        or 0,
        events_failed=await count(
            BillingEvent, BillingEvent.processed_at.is_(None), BillingEvent.error.is_not(None)
        ),
        claims_to_review=await count(TrialClaim, *NEEDS_REVIEW),
    )


@router.get("/payments", response_model=list[PaymentOut])
async def list_payments(
    status: str | None = None,
    to_refund: bool = False,
    before: uuid.UUID | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Newest first, 100 at a time. `to_refund`: paid twice by mistake."""
    query = (
        select(Payment, Agency.name)
        .join(Agency, Agency.id == Payment.agency_id)
        .order_by(Payment.created_at.desc(), Payment.id.desc())
        .limit(100)
    )
    if status == "refunded":
        query = query.where(Payment.refund_status.is_not(None))
    elif status:
        query = query.where(Payment.status == status, Payment.refund_status.is_(None))
    if to_refund:
        query = query.join(Subscription, Subscription.id == Payment.subscription_id).where(
            Subscription.is_duplicate,
            Payment.status == "succeeded",
            Payment.amount_minor > 0,
            Payment.refund_status.is_(None),
        )
    last = await db.get(Payment, before) if before else None
    if last:
        query = query.where(
            (Payment.created_at < last.created_at)
            | ((Payment.created_at == last.created_at) & (Payment.id < last.id))
        )
    return [
        PaymentOut.model_validate(p).model_copy(update={"agency_name": name})
        for p, name in await db.execute(query)
    ]


@router.get("/plans", response_model=list[PlanOut])
async def list_plans(db: AsyncSession = Depends(get_db)):
    """On sale first, cheapest first."""
    subscribers = (
        select(func.count())
        .where(
            Subscription.plan_id == Plan.id,
            Subscription.status.in_(LIVE),
            Subscription.is_duplicate.is_(False),
        )
        .correlate(Plan)
        .scalar_subquery()
    )
    rows = await db.execute(
        select(Plan, Agency.name, subscribers)
        .outerjoin(Agency, Agency.id == Plan.agency_id)
        .order_by(Plan.retired_at.is_not(None), Plan.amount_minor)
    )
    return [
        PlanOut.model_validate(p).model_copy(update={"agency_name": name, "subscribers": n})
        for p, name, n in rows
    ]


@router.get("/events", response_model=list[EventOut])
async def list_events(failed: bool = False, db: AsyncSession = Depends(get_db)):
    query = select(BillingEvent).order_by(BillingEvent.received_at.desc()).limit(200)
    if failed:
        query = query.where(BillingEvent.processed_at.is_(None), BillingEvent.error.is_not(None))
    return [EventOut.model_validate(e) for e in await db.scalars(query)]


# ---------------------------------------------------------------- done by the main app


@router.post("/subscriptions/{subscription_id}/sync", status_code=204)
async def sync_subscription(subscription_id: uuid.UUID, admin: str = Depends(require_admin)):
    await main_api.post(f"/subscriptions/{subscription_id}/sync", admin)


@router.post("/subscriptions/{subscription_id}/cancel", status_code=204)
async def cancel_subscription(
    subscription_id: uuid.UUID, body: CancelSubscription, admin: str = Depends(require_admin)
):
    await main_api.post(f"/subscriptions/{subscription_id}/cancel", admin, body.model_dump())


@router.post("/payments/{payment_id}/refund", status_code=204)
async def refund_payment(payment_id: uuid.UUID, body: Reason, admin: str = Depends(require_admin)):
    await main_api.post(f"/payments/{payment_id}/refund", admin, body.model_dump())


@router.post("/plans", status_code=204)
async def create_plan(body: NewPlan, admin: str = Depends(require_admin)):
    await main_api.post("/plans", admin, body.model_dump(mode="json"))


@router.post("/plans/defaults", status_code=204)
async def create_default_plans(admin: str = Depends(require_admin)):
    await main_api.post("/plans/defaults", admin)


@router.post("/plans/{plan_id}/retire", status_code=204)
async def retire_plan(plan_id: uuid.UUID, admin: str = Depends(require_admin)):
    await main_api.post(f"/plans/{plan_id}/retire", admin)


@router.post("/events/{event_id}/retry", status_code=204)
async def retry_event(event_id: uuid.UUID, admin: str = Depends(require_admin)):
    await main_api.post(f"/events/{event_id}/retry", admin)
