# Admin manages Fields

Labels: ready-for-agent
Blocked by: 0004-admin-authentication.md

## Parent

docs/prd.md — User Stories: Admin (64–67); Implementation Decisions: Schema shape, Availability.

## What to build

Field create, read, update and delete, so the app's main entity is not seed-only.

An Admin sees a list of Fields with their name, surface and active flag, and can add a Field, edit a Field's details, and delete a Field. The public grid and the Admin grid show **all active Fields** rather than exactly four, so a newly added Field becomes bookable and an inactive Field stops appearing without losing its history.

Deleting a Field that has any Bookings or Blocks is rejected with a clear message rather than cascading or orphaning them. The database enforces this with `ON DELETE RESTRICT`; the app catches the failure and explains it instead of showing a server error. Closing a Field to new bookings while keeping its history is done by clearing its active flag, not by deleting it.

## Acceptance criteria

- [ ] `/admin/fields` lists every Field with name, surface and active flag, and exposes Edit and Delete.
- [ ] An Admin can create a Field with a name, surface and active flag; the new Field appears on the Guest grid if active and stays off it if inactive.
- [ ] An Admin can edit a Field's name, surface and active flag, and the grids reflect the change.
- [ ] An inactive Field disappears from the Guest grid but keeps its Bookings and Blocks.
- [ ] Deleting a Field that has no Bookings and no Blocks succeeds and removes it from both grids.
- [ ] Deleting a Field that has any Booking or Block is rejected with a message naming the reason, and no Booking or Block is deleted or orphaned.
- [ ] The `ON DELETE RESTRICT` foreign key from `bookings` and `blocks` is what prevents the orphan; a test issues the delete directly against the database and asserts it fails.
- [ ] A Field name is required and has a length limit; invalid input is rejected with a message.
- [ ] All of the above is refused to an unauthenticated visitor.
- [ ] Tests cover list, create, edit, deactivate, delete-when-empty and delete-when-referenced.

## User stories covered

64, 65, 66, 67.
