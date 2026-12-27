import { expect, it } from "vitest";
import type { AgencyRow } from "./api";
import { accessLabel, money, words } from "./format";

const agency = (over: Partial<AgencyRow>) =>
  ({ status: "expired", trial_ends_at: "2026-12-12T12:00:00Z", paid_until: null, comp_until: null, days_left: null, suspended_reason: null, ...over }) as AgencyRow;
const now = new Date("2026-12-27T12:00:00Z");

it("says why and until when an agency has access", () => {
  expect(accessLabel(agency({ status: "trialing", days_left: 3 }), now)).toBe("Trial ends in 3 days");
  expect(accessLabel(agency({ status: "active", paid_until: "2027-03-31T12:00:00Z" }), now)).toBe("Paid until 31 Mar 2027");
  expect(accessLabel(agency({ status: "active", paid_until: "2027-01-01T12:00:00Z", comp_until: "2027-06-01T12:00:00Z" }), now)).toBe("Free until 1 Jun 2027");
  expect(accessLabel(agency({ paid_until: "2026-12-20T12:00:00Z" }), now)).toBe("Ended 20 Dec 2026");
});

it("formats money in the currency's own units", () => {
  expect(money(6000, "USD")).toBe("$60");
  expect(money(499950, "INR")).toBe("₹4,999.50");
});

it("turns codes into words", () => {
  expect(words("cancel_subscription")).toBe("Cancel subscription");
});
