"""Who has access. Keep in step with Itinerary-builder-BE app/billing/access.py.

One difference: this always says "expired" when access is over, even while the main app isn't
enforcing it yet (ACCESS_ENFORCED), so you can see who would be locked out."""

import math
from datetime import datetime
from typing import Literal

from sqlalchemy import ColumnElement, and_, case, or_

from app.models import Agency

AccessStatus = Literal["active", "trialing", "expired", "suspended"]


def status_column(now: datetime) -> ColumnElement[str]:
    return case(
        (Agency.suspended_at.is_not(None), "suspended"),
        (or_(Agency.paid_until > now, Agency.comp_until > now), "active"),
        (Agency.trial_ends_at > now, "trialing"),
        else_="expired",
    )


def has_status(status: AccessStatus, now: datetime) -> ColumnElement[bool]:
    return and_(status_column(now) == status)


def days_left(status: str, agency: Agency, now: datetime) -> int | None:
    if status != "trialing":
        return None
    return math.ceil((agency.trial_ends_at - now).total_seconds() / 86400)
