# Admin cancels a Booking and frees the Slot

Labels: ready-for-agent
Blocked by: 0005-admin-booking-lookup-and-search.md

## Parent

docs/prd.md — User Stories: Cancelling and changing, Admin (46, 47); Implementation Decisions: Cancellation and Blocks.

## What to build

The phone call the park actually gets: "I can't make Thursday."

An Admin cancels a Booking with a reason. Cancelling never deletes the row — the Booking keeps its Guest, Price and Confirmation code, gains a cancelled status, the reason, and a timestamp — so staff can explain later why a Slot was released. The Slot becomes available again immediately and appears that way on both the Admin grid and the Guest grid, with the Price a new Guest would pay.

The database guarantees this. A plain unique key on the Slot would let a cancelled Booking hold the Slot forever; instead the unique key includes a stored generated column that is `1` for a confirmed Booking and `NULL` for a cancelled one, so any number of cancelled Bookings may share a Slot while at most one confirmed Booking may. The application never has to remember to relax a constraint.

The app does not hold the released Slot, and the Admin flow does not create a replacement Booking. A Guest who wants a different time re-books online themselves, and may lose the Slot in the meantime — the confirmation page already warns that cancellations are handled by phone.

## Acceptance criteria

- [ ] An Admin can cancel a confirmed Booking, supplying a reason; the reason is required and the cancellation is refused if it is missing.
- [ ] The cancelled Booking's row survives with its Guest details, Price, Confirmation code, status, reason and cancellation timestamp.
- [ ] The Slot returns to available immediately on the Guest grid and on the Admin grid, showing the Price for its band.
- [ ] A Guest can book that freed Slot successfully, and the grid then shows it taken.
- [ ] Two confirmed Bookings can never occupy one Slot: a second confirmed insert for the same Slot fails at the database, and the app reports it as "just taken".
- [ ] Any number of cancelled Bookings may share the same Slot without a database error.
- [ ] Cancelling a Booking that is already cancelled is rejected or is a no-op, and either way leaves one cancellation reason recorded.
- [ ] An unauthenticated visitor cannot cancel anything.
- [ ] Tests cover the freed Slot end to end through HTTP, and the constraint itself directly against the database.

## User stories covered

33, 34, 35, 36, 46, 47.
