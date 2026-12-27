"""Agencies: finding them, seeing everything about one, and changing its access."""

import uuid
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.access import AccessStatus, days_left, has_status, status_column
from app.auth import require_admin
from app.db import get_db
from app.models import (
    AdminAction,
    Agency,
    Itinerary,
    Membership,
    Payment,
    Plan,
    Session,
    Subscription,
    TrialClaim,
    User,
    utcnow,
)
from app.schemas import (
    ActionOut,
    AgencyDetail,
    AgencyRow,
    ClaimOut,
    ExtendTrial,
    FreeAccess,
    MemberOut,
    PaymentOut,
    Reason,
    SubscriptionOut,
)

router = APIRouter(prefix="/api", dependencies=[Depends(require_admin)])

LIVE = ("active", "past_due", "on_hold", "paused")
NEEDS_REVIEW = (TrialClaim.outcome.in_(("blocked", "flagged")), TrialClaim.reviewed_at.is_(None))


def _count(model) -> object:
    return (
        select(func.count())
        .select_from(model)
        .where(model.agency_id == Agency.id)
        .correlate(Agency)
        .scalar_subquery()
    )


def _live_subscription(column) -> object:
    return (
        select(column)
        .select_from(Subscription)
        .outerjoin(Plan, Plan.id == Subscription.plan_id)
        .where(
            Subscription.agency_id == Agency.id,
            Subscription.status.in_(LIVE),
            Subscription.is_duplicate.is_(False),
        )
        .order_by(Subscription.started_at.desc())
        .limit(1)
        .correlate(Agency)
        .scalar_subquery()
    )


def _rows_query(now: datetime):
    owner = (
        select(func.min(User.email))
        .join(Membership, Membership.user_id == User.id)
        .where(Membership.agency_id == Agency.id, Membership.role == "owner")
        .correlate(Agency)
        .scalar_subquery()
    )
    last_active = (
        select(func.max(Session.last_seen_at))
        .join(Membership, Membership.user_id == Session.user_id)
        .where(Membership.agency_id == Agency.id)
        .correlate(Agency)
        .scalar_subquery()
    )
    return select(
        Agency,
        status_column(now).label("status"),
        owner.label("owner_email"),
        _count(Membership).label("members"),
        _count(Itinerary).label("itineraries"),
        last_active.label("last_active_at"),
        _live_subscription(Plan.name).label("plan"),
        _live_subscription(Subscription.status).label("subscription_status"),
        exists().where(TrialClaim.agency_id == Agency.id, *NEEDS_REVIEW).label("flagged"),
    )


def _row(r, now: datetime) -> dict:
    a: Agency = r.Agency
    return {
        **{
            k: getattr(a, k)
            for k in (
                "id",
                "name",
                "created_at",
                "trial_ends_at",
                "paid_until",
                "comp_until",
                "suspended_reason",
            )
        },
        "status": r.status,
        "days_left": days_left(r.status, a, now),
        "owner_email": r.owner_email,
        "members": r.members,
        "itineraries": r.itineraries,
        "last_active_at": r.last_active_at,
        "plan": r.plan,
        "subscription_status": r.subscription_status,
        "flagged": r.flagged,
    }


@router.get("/agencies", response_model=list[AgencyRow])
async def list_agencies(
    q: str = "",
    status: AccessStatus | None = None,
    flagged: bool = False,
    db: AsyncSession = Depends(get_db),
):
    """Newest first, up to 200. `q` looks in the name and in every member's email."""
    now = utcnow()
    query = _rows_query(now).order_by(Agency.created_at.desc()).limit(200)
    if q.strip():
        member = (
            exists()
            .where(Membership.agency_id == Agency.id)
            .where(Membership.user_id == User.id, User.email.icontains(q.strip(), autoescape=True))
        )
        query = query.where(or_(Agency.name.icontains(q.strip(), autoescape=True), member))
    if status:
        query = query.where(has_status(status, now))
    if flagged:
        query = query.where(exists().where(TrialClaim.agency_id == Agency.id, *NEEDS_REVIEW))
    return [_row(r, now) for r in await db.execute(query)]


@router.get("/agencies/{agency_id}", response_model=AgencyDetail)
async def get_agency(agency_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    now = utcnow()
    row = (await db.execute(_rows_query(now).where(Agency.id == agency_id))).first()
    if not row:
        raise HTTPException(404, "That organization no longer exists.")
    members = await db.execute(
        select(User.email, User.name, Membership.role, User.last_login_at)
        .join(Membership, Membership.user_id == User.id)
        .where(Membership.agency_id == agency_id)
        .order_by(User.email)
    )
    subscriptions = await db.execute(
        select(Subscription, Plan.name)
        .outerjoin(Plan, Plan.id == Subscription.plan_id)
        .where(Subscription.agency_id == agency_id)
        .order_by(Subscription.started_at.desc())
    )
    payments = await db.scalars(
        select(Payment)
        .where(Payment.agency_id == agency_id)
        .order_by(Payment.created_at.desc())
        .limit(100)
    )
    matched = select(Agency.id, Agency.name).subquery()
    claims = await db.execute(
        select(TrialClaim, matched.c.name)
        .outerjoin(matched, matched.c.id == TrialClaim.matched_agency_id)
        .where(TrialClaim.agency_id == agency_id)
        .order_by(TrialClaim.created_at.desc())
    )
    actions = await db.scalars(
        select(AdminAction)
        .where(AdminAction.agency_id == agency_id)
        .order_by(AdminAction.created_at.desc())
        .limit(100)
    )
    return AgencyDetail(
        **_row(row, now),
        member_list=[MemberOut(**m._mapping) for m in members],
        subscriptions=[
            SubscriptionOut.model_validate(s).model_copy(update={"plan": plan})
            for s, plan in subscriptions
        ],
        payments=[PaymentOut.model_validate(p) for p in payments],
        claims=[
            ClaimOut.model_validate(c).model_copy(update={"matched_agency_name": name})
            for c, name in claims
        ],
        actions=[ActionOut.model_validate(a) for a in actions],
    )


# ---------------------------------------------------------------- changes


async def _locked(db: AsyncSession, agency_id: uuid.UUID) -> Agency:
    agency = await db.get(Agency, agency_id, with_for_update=True)
    if not agency:
        raise HTTPException(404, "That organization no longer exists.")
    return agency


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _record(db: AsyncSession, admin: str, action: str, agency_id: uuid.UUID | None, **detail):
    db.add(AdminAction(admin_email=admin, action=action, agency_id=agency_id, detail=detail))


@router.post("/agencies/{agency_id}/extend-trial", status_code=204)
async def extend_trial(
    agency_id: uuid.UUID,
    body: ExtendTrial,
    admin: str = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> None:
    """From today when the trial is over, or from its end when it isn't."""
    agency = await _locked(db, agency_id)
    old = agency.trial_ends_at
    agency.trial_ends_at = max(utcnow(), old) + timedelta(days=body.days)
    _record(
        db,
        admin,
        "extend_trial",
        agency_id,
        days=body.days,
        old=_iso(old),
        new=_iso(agency.trial_ends_at),
    )
    await db.commit()


@router.post("/agencies/{agency_id}/free-access", status_code=204)
async def set_free_access(
    agency_id: uuid.UUID,
    body: FreeAccess,
    admin: str = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Access without paying, until a date. None ends it. Subscriptions aren't touched."""
    agency = await _locked(db, agency_id)
    old, agency.comp_until = agency.comp_until, body.until
    _record(db, admin, "free_access", agency_id, old=_iso(old), new=_iso(body.until))
    await db.commit()


@router.post("/agencies/{agency_id}/suspend", status_code=204)
async def suspend(
    agency_id: uuid.UUID,
    body: Reason,
    admin: str = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Locks everyone out and stops customer links. A subscription keeps charging: cancel it
    separately."""
    agency = await _locked(db, agency_id)
    agency.suspended_at = agency.suspended_at or utcnow()
    agency.suspended_reason = body.reason
    _record(db, admin, "suspend", agency_id, reason=body.reason)
    await db.commit()


@router.post("/agencies/{agency_id}/unsuspend", status_code=204)
async def unsuspend(
    agency_id: uuid.UUID,
    admin: str = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> None:
    agency = await _locked(db, agency_id)
    _record(db, admin, "unsuspend", agency_id, reason=agency.suspended_reason)
    agency.suspended_at = agency.suspended_reason = None
    await db.commit()


@router.post("/claims/{claim_id}/review", status_code=204)
async def review_claim(
    claim_id: uuid.UUID,
    admin: str = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> None:
    claim = await db.get(TrialClaim, claim_id)
    if not claim:
        raise HTTPException(404, "That trial check no longer exists.")
    if not claim.reviewed_at:
        claim.reviewed_at = utcnow()
        _record(db, admin, "review_claim", claim.agency_id, outcome=claim.outcome)
        await db.commit()
