title: Functional requirements - Late Checkout Request (Bonvoy app)
id: FRD-LCO-001
updated: 2026-10-20
status: final
synthetic: true (training data, not actual programme terms)

## Context
Elite members request late checkout in the app and receive an instant, consistent decision.
Confirmed discovery decisions: tier times follow the tier benefits matrix (CONF-127);
the decline rule follows PMS-MAN section 7.3.

## FR-1 Eligibility
Only Gold, Platinum, Titanium and Ambassador members with an in-house or upcoming stay can see the
Late checkout option. Other members see no option.

## FR-2 Request window and time limits
A member can request late checkout from 48 hours before departure. The time picker offers times in
30-minute steps from 12:30 up to the tier maximum: 14:00 for Gold, 16:00 for Platinum and above.

## FR-3 Property approval decision
The system decides each request automatically. It approves a request within the tier entitlement
when forecast occupancy is at or below 90% and declines it when forecast occupancy is above 90%.

## FR-4 Request status and notifications
While the decision is being made, the app shows a progress (loading) state. The member receives an
in-app and email confirmation of the decision. The property receives each approved late checkout
for front-desk and housekeeping planning by 18:00 on the evening before departure.

## FR-5 Decline reasons
When a request is declined, the app shows the reason in plain language (for example "The hotel is
expected to be full") and offers the latest time that can be approved, if any.

## FR-6 Front-desk view
Front-desk agents see app requests and decisions on the PMS Late Departure screen and can override
a decision with a recorded reason.

## FR-7 Analytics
The app records request, approval, decline and override events with tier and property, without
personal data.

## FR-8 Audit trail
Every decision stores the rule applied, the forecast occupancy value and the time of the decision.

## FR-9 Accessibility
All Late checkout screens meet WCAG 2.2 Level AA, including visible keyboard focus, accessible names
for controls, and screen-reader announcement of the decision.
