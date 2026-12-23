# Worked needs map: handling a cancellation request

An invented example for a fictional studio. It shows the shape; your own map comes from your own evidence.

## First messages

- "A client wants to cancel tomorrow's session, what do we do?"
- "Can she move her class to Friday without paying?"

## Kit design

- **Title:** Studio cancellations and rescheduling.
- **Description** (names situations, not a topic): "Use it when a client cancels, asks whether a cancellation is free, or wants to move a booked session to another time."
- **Tags and metadata:** workflow `cancellations`, owner `front desk`, cadence `daily`.

## Needs map

| # | Step | Need | Kind | Serving member | Weight | Source |
|---|---|---|---|---|---|---|
| 1 | Understand the request | The late cancellation window and what is charged inside it | know | page: Late cancellation charges | core | Studio Policies Handbook, section 3 |
| 2 | Understand the request | The words clients use for the same window ("deadline", "cut-off") | know | entity: Late cancellation window, with aliases | supporting | Handbook, section 3 |
| 3 | Check the booking | What the client actually booked and when | fetch | pointer: Booking system (when to consult: a client names a session) | core | Booking system |
| 4 | Check the booking | Read a booking | call | tool: booking-read (read-only), bound by the skill and linked from the pointer | core | Booking system |
| 5 | Decide the charge | The procedure: check window, check exemptions, state the charge | do | skill: Handle a cancellation | core | Handbook, section 3 and two past sessions |
| 6 | Decide the charge | Whether the first late cancellation of the year is waived | know | page: Late cancellation charges (same page, one section) | core | Handbook |
| 7 | Reschedule instead | When rescheduling is free and how | know | page: Rescheduling instead of cancelling | supporting | Handbook, section 4 |
| 8 | Confirm | Never refund without the owner's approval | confirm | a line in the skill | core | the owner |
| 9 | Answer | A good reply to a late cancellation, with the charge stated | result | example: Late cancellation reply | supporting | past session |
| 10 | Answer | Standing instruction: always offer a reschedule before a charge | every run | procedural memory | supporting | the owner |
| 11 | Edge case | What to do when a client had a medical emergency | the handbook is silent | gap (missing_knowledge) | core | none |
| 12 | Later | A loyalty discount for repeat cancellers | not needed to run this workflow | gap (backlog) | n/a | none |

## Tests

- **Remove-one:** taking out the rescheduling page (row 7) breaks row 7, so it stays. Taking out the entity (row 2) breaks only a supporting need, so the reviewer may drop it.
- **Add-one:** row 11 had no member. The handbook does not answer it, so a gap, not a guess.
- **Gap policy:** neither gap is in the kit; a gap is for the people who maintain the context. Row 11 is recorded naming the cancellation workflow, and the cancellation skill says to stop and ask the owner on a medical emergency. Row 12 is not required to run the workflow: recorded as backlog.
- **Tools:** the skill binds booking-read, the kit offers it, and the pointer links to it with `references`; the tool is read-only.

## Hand-over

Designed, nothing staged. The next step is onboard-context (the sources are the handbook and two sessions), starting from this map, then review-staged-changes.
