# Guest books a Slot and gets a Confirmation code

Labels: ready-for-agent
Blocked by: 0002-guest-availability-grid.md

## Parent

docs/prd.md — User Stories: Booking, Confirming and turning up; Implementation Decisions: Identity, Confirmation code, Cancellation and Blocks, Routes.

## What to build

The complete booking path, end to end, with no account.

A Guest picks an available cell, lands on a form showing the date, Field, Slot and the total Price with the words "paid at the Field", fills in name, phone, optional email and optional notes, and submits once. The Booking is written with the six-digit Confirmation code and the quoted Price, and the Guest is redirected to a confirmation page.

The Price stored on the Booking is the Price quoted; it is never recomputed later. The Confirmation code is six random digits, unique across Bookings, retried on collision.

The confirmation page repeats the date, Field, Slot, Price, Guest name and Confirmation code, states the park's rule that cancellations are by phone only, and is printable. It is addressed by the Booking's random `access_token`, not by the Confirmation code, so that guessing a six-digit code in a URL cannot expose another Guest's name and phone. The page carries a notice to bookmark or save the link, since nothing is emailed.

Two Guests may submit the same Slot a second apart. The database decides: the second insert fails and the Guest sees "that Slot was just taken, please pick another" rather than a server error.

## Acceptance criteria

- [ ] An available cell leads to a form pre-filled with date, Field, Slot and Price, and the total is shown before submission.
- [ ] Submitting name, phone and optional email and notes creates a confirmed Booking with a six-digit, digits-only Confirmation code and records the quoted Price.
- [ ] The confirmation page is reachable at its token URL, shows the date, Field, Slot, Price, Guest name, Confirmation code, the paid-at-the-Field note and the phone-only cancellation policy, and prints without losing detail.
- [ ] Visiting a token URL that does not exist returns 404.
- [ ] Visiting a six-digit Confirmation code or any invalid token in the token URL returns 404 and never displays a Guest's name or phone.
- [ ] A second submission for a taken Slot is rejected with a clear taken message and leaves exactly one confirmed Booking for that Slot.
- [ ] Validation rejects a missing name, a missing phone, a malformed phone, a malformed optional email, notes over the length limit, a date outside today through thirty days, a past Slot on today, an inactive Field, and a Blocked Slot — each with a message the Guest can act on, never a 500.
- [ ] The phone and email rules accepted in the PRD are enforced server-side as well as in the browser.
- [ ] Changing a rate after a Booking exists leaves that Booking's recorded Price unchanged.
- [ ] Tests cover the happy path and every rejection above through the HTTP seam against the real test database.

## User stories covered

13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 58.
