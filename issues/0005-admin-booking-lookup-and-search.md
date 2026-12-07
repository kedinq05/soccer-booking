# Admin finds a Booking by date, code or phone

Labels: ready-for-agent
Blocked by: 0004-admin-authentication.md, 0003-guest-booking-and-confirmation.md

## Parent

docs/prd.md — User Stories: Admin (41–45, 48); Implementation Decisions: Availability, Routes.

## What to build

The desk's lookup tool, so a member of staff can answer a phone call without the paper sheet.

A signed-in Admin browses any date in the bookable window and sees every Booking for it — Field name, Guest name, phone, Price and Confirmation code — including cancelled Bookings, marked as cancelled with their reason, so a released Slot can be explained.

Search finds a Booking by its six-digit Confirmation code or by phone number. The code search is exact; the phone search tolerates the punctuation Guests type.

The list fetches the Field name with an explicit SQL `INNER JOIN` between `bookings` and `fields` — not a per-row lookup and not separate queries — because the assignment requires a join visible in the UI.

An Admin can correct a Booking's Guest name, phone or email so a mistyped number does not make it unreachable. Correcting contact details never moves a Booking to another Slot.

## Acceptance criteria

- [ ] An authenticated Admin can pick any date in the window and see that date's Bookings with Field name, Guest name, phone, Price and Confirmation code.
- [ ] Cancelled Bookings appear in the list, visually marked, with their cancellation reason.
- [ ] Searching by Confirmation code returns the matching Booking.
- [ ] Searching by phone number returns matches even when the search input differs in spaces, dashes, parentheses or a leading `+`.
- [ ] A search with no matches reports that clearly instead of showing an empty page.
- [ ] The Field name in the list is produced by a single SQL query joining `bookings` to `fields`; a test asserts the join is present and that no Booking row is shown with a missing or guessed Field name.
- [ ] An Admin can change a Booking's Guest name, phone or email and see the change persist and appear in the list.
- [ ] Editing contact details cannot change the Field, date or Slot of a Booking.
- [ ] Edited contact details follow the same rules as booking: name required and within its length limit, phone required and valid, email optional but valid if given; invalid edits are rejected with a clear message and nothing is saved.
- [ ] Guest-supplied text — a name, phone, email or note containing HTML or script — is rendered escaped in the Admin list, never executed.
- [ ] All of the above is refused to an unauthenticated visitor.

## User stories covered

41, 42, 43, 44, 45, 48.
