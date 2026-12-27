import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.access import AccessStatus


class Row(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class AgencyRow(BaseModel):
    id: uuid.UUID
    name: str
    created_at: datetime
    owner_email: str | None
    members: int
    itineraries: int
    last_active_at: datetime | None
    status: AccessStatus
    days_left: int | None
    trial_ends_at: datetime
    paid_until: datetime | None
    comp_until: datetime | None
    suspended_reason: str | None
    plan: str | None  # of the running subscription
    subscription_status: str | None
    flagged: bool


class MemberOut(BaseModel):
    email: str
    name: str | None
    role: str
    last_login_at: datetime | None


class ClaimOut(Row):
    id: uuid.UUID
    outcome: str
    reason: str | None
    canonical_email: str
    ip: str | None
    created_at: datetime
    matched_agency_id: uuid.UUID | None
    matched_agency_name: str | None = None
    reviewed_at: datetime | None


class ActionOut(Row):
    id: uuid.UUID
    action: str
    detail: dict
    admin_email: str
    created_at: datetime


class SubscriptionOut(Row):
    id: uuid.UUID
    gateway_subscription_id: str
    plan: str | None = None
    status: str
    amount_minor: int
    currency: str
    started_at: datetime
    next_billing_date: datetime | None
    cancel_at_period_end: bool
    cancelled_at: datetime | None
    cancel_feedback: str | None
    cancel_comment: str | None
    is_duplicate: bool
    synced_at: datetime


class PaymentOut(Row):
    id: uuid.UUID
    agency_id: uuid.UUID
    agency_name: str | None = None
    gateway_payment_id: str
    amount_minor: int
    currency: str
    status: str
    refund_status: str | None
    method: str | None
    created_at: datetime


class AgencyDetail(AgencyRow):
    member_list: list[MemberOut]
    subscriptions: list[SubscriptionOut]
    payments: list[PaymentOut]
    claims: list[ClaimOut]
    actions: list[ActionOut]


class PlanOut(Row):
    id: uuid.UUID
    name: str
    description: str
    amount_minor: int
    currency: str
    seats: int
    agency_id: uuid.UUID | None
    agency_name: str | None = None
    retired_at: datetime | None
    subscribers: int = 0


class EventOut(Row):
    id: uuid.UUID
    type: str
    gateway_subscription_id: str | None
    received_at: datetime
    processed_at: datetime | None
    error: str | None


class Ending(BaseModel):
    agency_id: uuid.UUID
    agency_name: str
    at: datetime
    note: str | None = None


class Overview(BaseModel):
    agencies: dict[AccessStatus, int]
    # Plan prices of the subscriptions that are paid up, in US cents a month, before tax.
    monthly_revenue_minor: int
    subscribers: int
    trials_ending: list[Ending]
    payments_failing: list[Ending]
    cancellations: list[Ending]
    duplicates_to_refund: int
    events_failed: int
    claims_to_review: int


class ExtendTrial(BaseModel):
    days: int = Field(ge=1, le=90)


class FreeAccess(BaseModel):
    until: datetime | None


class Reason(BaseModel):
    reason: str = Field(min_length=1, max_length=500)


class CancelSubscription(Reason):
    immediately: bool = False


class NewPlan(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=300)
    amount_minor: int = Field(ge=100, le=1_000_000)
    seats: int = Field(ge=1, le=1000)
    agency_id: uuid.UUID | None = None
