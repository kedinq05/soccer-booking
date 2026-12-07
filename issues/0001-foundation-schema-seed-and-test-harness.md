# Foundation: schema, seed, local MySQL and the test harness

Labels: ready-for-agent
Blocked by: none

## Parent

docs/prd.md — Implementation Decisions: Data access, Schema shape, Configuration, Local MySQL; Testing Decisions.

## What to build

The database the rest of the app stands on, plus the smallest possible proof that it works.

`db/schema.sql` drops and recreates the database and its tables. `db/seed.sql` fills it with the park's four Fields, the four park-wide rates, and demonstration Bookings and Blocks whose dates are computed from the load date so the demo never goes stale.

A compose file runs MySQL 8 with its port bound to `127.0.0.1:3307` and mounts both SQL files as initialisation scripts, so a fresh volume comes up populated. Application configuration (database URL, Admin password hash, session secret) comes from environment variables with documented defaults in an example env file.

A pytest harness connects to a **separate** `soccer_booking_test` schema built from the same `schema.sql`, truncates Bookings and Blocks before each test, and re-seeds Fields and rates — it must never touch the development schema.

Note for the implementer: the PRD's Schema shape heading says five tables but lists four. Four is correct — `fields`, `rates`, `bookings`, `blocks`. There is no users table and no sessions table.

## Acceptance criteria

- [ ] `db/schema.sql` recreates the database and creates `fields`, `rates`, `bookings` and `blocks`, and can be run repeatedly to the same end state.
- [ ] `bookings` carries Field, date, Slot start hour, Guest name, phone, optional email and notes, quoted Price, six-digit Confirmation code, unique random `access_token`, status, cancellation reason and timestamp, created timestamp.
- [ ] `bookings` and `blocks` declare `FOREIGN KEY (field_id) REFERENCES fields(id) ON DELETE RESTRICT` as separate table-level clauses, not inline `REFERENCES`.
- [ ] The uniqueness rule for a Slot holds in the database: at most one **confirmed** Booking per `(field_id, booking_date, slot_start_hour)`, implemented with a stored generated column and a unique key that includes it, while any number of cancelled Bookings may share that Slot.
- [ ] `Confirmation code` is unique across Bookings and `access_token` is unique, both enforced by the database.
- [ ] `db/seed.sql` inserts four Fields, four rates per two-hour Slot (`discount` $40, `low` $60, `mid` $80, `high` $100), and demonstration Bookings and Blocks dated `CURRENT_DATE + INTERVAL n DAY` from yesterday through 14 days ahead — no hardcoded calendar dates.
- [ ] `docker compose up` on an empty volume yields a running MySQL on `127.0.0.1:3307` whose `soccer_booking` schema already holds the seed data.
- [ ] Configuration is read from the environment with documented defaults in an example env file; the default Admin password is documented as one to change.
- [ ] `pytest` is added to the dependency list and runs green against `soccer_booking_test`, which is a different schema from `soccer_booking`.
- [ ] A schema test asserts that all four tables exist, that a second confirmed Booking for the same Slot is rejected, and that a cancelled and a confirmed Booking can share one Slot.
- [ ] The test database is created by running `db/schema.sql` with the database name replaced by `soccer_booking_test`, so the tests never drop or change `soccer_booking`.
- [ ] A MySQL init script grants the app's database user (`park`) full access to `soccer_booking_test` as well as `soccer_booking`, so the tests can create and reset it without "access denied".
- [ ] `fields` has a required name, a surface and an active flag.

## User stories covered

59, 60, 61, 62, 63.
