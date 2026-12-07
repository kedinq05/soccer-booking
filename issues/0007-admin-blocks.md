# Admin blocks a Slot for maintenance, and unblocks it

Labels: ready-for-agent
Blocked by: 0005-admin-booking-lookup-and-search.md

## Parent

docs/prd.md — User Stories: Admin (49, 50, 51, 68); Implementation Decisions: Cancellation and Blocks, Availability.

## What to build

Closing a Field without pretending a Guest took it.

An Admin blocks one Slot on one Field on one date, with a note explaining why. The Block appears on the Admin grid as a closure, visually distinct from a Booking, and on the Guest grid as unavailable — not as taken, so a Guest can tell a resurfacing from a full park. Blocked Slots cannot be booked, and the booking path rejects them with a clear message rather than the taken message.

A Block shares the same three-part key as a Booking — Field, date, Slot start hour — and is unique on it. An Admin can edit an existing Block's date, Slot start hour and note so a closure can be corrected without deleting and recreating it, and can remove a Block when the work finishes early, which returns the Slot to available.

Blocking a Slot that already has a confirmed Booking is a conflict the Admin must resolve by cancelling that Booking first; the Block must not silently override it. Multi-day closures are entered as several Blocks.

## Acceptance criteria

- [ ] An Admin can create a Block for a Field, date and Slot start hour with a required note.
- [ ] A Blocked Slot shows as unavailable on the Guest grid and reads differently from a Slot that is taken.
- [ ] A Guest attempting to book a Blocked Slot gets a clear unavailable message and no Booking row is created.
- [ ] An Admin can edit a Block's date, Slot start hour and note, and the change is reflected on both grids.
- [ ] An Admin can delete a Block, and the Slot returns to available with its Price.
- [ ] Blocks are unique on `(field_id, booking_date, slot_start_hour)`; a duplicate Block is rejected with a message.
- [ ] Attempting to Block a Slot that holds a confirmed Booking is rejected with a message telling the Admin to cancel that Booking first, and the existing Booking is untouched.
- [ ] Editing a Block onto a Slot that already has a Block or a confirmed Booking is rejected the same way, and nothing changes.
- [ ] All of the above is refused to an unauthenticated visitor.
- [ ] Tests cover create, edit, delete, the duplicate Block, the conflict with a confirmed Booking, and the Guest-facing unavailability.

## User stories covered

49, 50, 51, 68.
