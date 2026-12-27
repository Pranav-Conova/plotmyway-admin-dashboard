"""The parts of the main app's database this admin uses.

Itinerary-builder-BE owns these tables and their migrations: never create or alter them from
here. app/schema_check.py stops the admin from starting when a column below is missing."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True), dict: JSONB}


def _id() -> Mapped[uuid.UUID]:
    return mapped_column(primary_key=True, default=uuid.uuid4)


class Agency(Base):
    __tablename__ = "agencies"
    id: Mapped[uuid.UUID] = _id()
    name: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    trial_ends_at: Mapped[datetime]
    paid_until: Mapped[datetime | None]  # written by the main app only, from payments
    comp_until: Mapped[datetime | None]  # free access, given here
    suspended_at: Mapped[datetime | None]
    suspended_reason: Mapped[str | None]


class User(Base):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = _id()
    email: Mapped[str]
    name: Mapped[str | None]
    last_login_at: Mapped[datetime | None]


class Membership(Base):
    __tablename__ = "memberships"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    agency_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agencies.id"), primary_key=True)
    role: Mapped[str]


class Session(Base):
    __tablename__ = "sessions"
    id: Mapped[uuid.UUID] = _id()
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    last_seen_at: Mapped[datetime]


class Itinerary(Base):
    __tablename__ = "itineraries"
    id: Mapped[uuid.UUID] = _id()
    agency_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agencies.id"))


class TrialClaim(Base):
    __tablename__ = "trial_claims"
    id: Mapped[uuid.UUID] = _id()
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    agency_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("agencies.id"))
    canonical_email: Mapped[str]
    ip: Mapped[str | None]
    outcome: Mapped[str]  # granted | blocked | flagged
    reason: Mapped[str | None]
    matched_agency_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("agencies.id"))
    reviewed_at: Mapped[datetime | None]


class AdminAction(Base):
    __tablename__ = "admin_actions"
    id: Mapped[uuid.UUID] = _id()
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    admin_email: Mapped[str]
    agency_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("agencies.id"))
    action: Mapped[str]
    detail: Mapped[dict]


class Plan(Base):
    __tablename__ = "plans"
    id: Mapped[uuid.UUID] = _id()
    created_at: Mapped[datetime] = mapped_column(default=utcnow)
    name: Mapped[str]
    description: Mapped[str]
    amount_minor: Mapped[int]
    currency: Mapped[str]
    seats: Mapped[int]
    agency_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("agencies.id"))
    retired_at: Mapped[datetime | None]


class Subscription(Base):
    __tablename__ = "subscriptions"
    id: Mapped[uuid.UUID] = _id()
    agency_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agencies.id"))
    plan_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("plans.id"))
    gateway_subscription_id: Mapped[str]
    status: Mapped[str]
    amount_minor: Mapped[int]
    currency: Mapped[str]
    started_at: Mapped[datetime]
    next_billing_date: Mapped[datetime | None]
    cancel_at_period_end: Mapped[bool] = mapped_column(default=False)
    cancelled_at: Mapped[datetime | None]
    cancel_feedback: Mapped[str | None]
    cancel_comment: Mapped[str | None]
    is_duplicate: Mapped[bool] = mapped_column(default=False)
    synced_at: Mapped[datetime] = mapped_column(default=utcnow)


class Payment(Base):
    __tablename__ = "payments"
    id: Mapped[uuid.UUID] = _id()
    agency_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("agencies.id"))
    subscription_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("subscriptions.id"))
    gateway_payment_id: Mapped[str]
    amount_minor: Mapped[int]
    currency: Mapped[str]
    status: Mapped[str]
    refund_status: Mapped[str | None]
    method: Mapped[str | None]
    created_at: Mapped[datetime]


class BillingEvent(Base):
    __tablename__ = "billing_events"
    id: Mapped[uuid.UUID] = _id()
    type: Mapped[str]
    gateway_subscription_id: Mapped[str | None]
    received_at: Mapped[datetime]
    processed_at: Mapped[datetime | None]
    error: Mapped[str | None]
