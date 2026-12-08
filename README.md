# Soccer Field Booking — Riverside Park

**Video demo:** 
https://drive.google.com/file/d/144B_ykMS28rdlcnY7ZX_cUCtYYlrWsEL/view?usp=sharing

A Flask + MySQL web app for booking two-hour Slots on the park's soccer Fields. Guests book without an account; staff use a password-protected Admin area to look up, cancel and correct Bookings, block Slots for maintenance, and manage Fields.

## Requirements

- Python 3, with `python3 -m venv` available
- Docker Desktop, running
- git

## Setup (first time)

```bash
git clone <this-repo-url> soccer-booking
cd soccer-booking
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Generate the two required values, and paste them into `.env` after `ADMIN_PASSWORD_HASH=` and `SESSION_SECRET=`:

```bash
python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('choose-a-password'))"
python -c "import secrets; print(secrets.token_hex(32))"
```

Start MySQL. The first run downloads MySQL 8 and loads `db/schema.sql` and `db/seed.sql`, so wait about 30 seconds. Docker may print warnings about a variable "not set"; they come from the `$` signs in the password hash and are harmless.

```bash
docker compose up -d
```

## Run

```bash
flask --app run run --port 5001
```

- Guest booking: http://127.0.0.1:5001/
- Admin: http://127.0.0.1:5001/admin/login, using the password you chose above

## Tests

```bash
python -m pytest
```

The tests use a separate `soccer_booking_test` database and never touch the demo data.

## Repository layout

- `app/`: Flask app (routes, templates, SQL helpers)
- `db/`: `schema.sql`, `seed.sql`, `grants.sql`
- `tests/`: pytest suite
- `docs/`: grill transcript, decisions, PRD, PRD changelog, defects, reflection
- `issues/`: output of to-issues
- `chats/`: saved agent chat histories

---
## Local database and tests

The park's database lives in `db/` and runs on MySQL 8 via Docker Compose.

```bash
$ cp .env.example .env          # then fill in the two required Admin values
$ docker compose up -d          # MySQL on 127.0.0.1:3307
$ # A fresh volume already holds the schema and seed data. To rebuild:
$ docker compose down -v && docker compose up -d
$
$ python -m pytest                 # runs against soccer_booking_test
```

`cp .env.example .env` alone is not enough to start the app: two values are
required and have no default in code. Generate them and paste them into `.env`.

```bash
# ADMIN_PASSWORD_HASH — the shared Admin credential, hashed
$ python -c "from werkzeug.security import generate_password_hash; \
             print(generate_password_hash('choose-a-password'))"

# SESSION_SECRET — signs the Admin session cookie
$ python -c "import secrets; print(secrets.token_hex(32))"
```

If either is missing the app stops at startup with a message naming the
missing setting, rather than running with a password or secret that is in the
repository.

`db/schema.sql` drops and recreates the schema and its tables (`fields`,
`rates`, `bookings`, `blocks`, and `admin_login_attempts` for rejected Admin
sign-ins); `db/seed.sql` fills it with the four Fields, the
four rates and demonstration Bookings and Blocks dated relative to the load
date. `db/grants.sql` gives the app user `park` access to both the development
and test schemas.

**Any change to `db/schema.sql` needs the database rebuilt.** Docker runs the
initialisation scripts only when it creates an empty volume, so an already
running database keeps its old tables. After editing the schema run:

```bash
$ docker compose down -v && docker compose up -d
```

The app checks at startup that every table it needs exists and refuses to start
with a message naming any that are missing and repeating this command. The test
suite builds `soccer_booking_test` from `db/schema.sql` on every run, so it never
shows this problem — only the development database does.

The test suite applies `db/schema.sql` with the database name replaced by
`soccer_booking_test`, then truncates Bookings and Blocks and re-seeds Fields
and rates before each test. It never touches `soccer_booking`.

MySQL runs in the container on the park's own time zone (`America/New_York`,
set in `compose.yaml`), so its `CURRENT_DATE` matches the app's and `db/seed.sql`'s
relative dates land on the intended days. The app also pins each connection's
session zone to the same value, so a server still on UTC — an existing volume
keeps its old setting until it is rebuilt — cannot disagree about today.

Configuration is read from the environment, loaded from `.env` at startup;
existing environment variables win over the file. Database settings have
defaults in code, but `ADMIN_PASSWORD_HASH` and `SESSION_SECRET` do not: the app
refuses to start without them. `.env.example` documents every value and `.env`
is git-ignored.

## Admin sign in

There is no Admin account page: one shared password protects the Admin routes.
`/admin/login` is a bare password form with no Guest navigation, and every other
`/admin` route redirects there until the session carries the Admin key.

- `ADMIN_PASSWORD_HASH` — the shared credential, hashed with werkzeug. The
  plaintext password is never in the database or the source.
- `ADMIN_SESSION_IDLE_MINUTES` — how long an Admin session survives without a
  request (default 30). A request after that period redirects to login.
- Signing out (`POST /admin/logout`) clears access immediately.
- Rejected sign-ins are written to `admin_login_attempts` with a timestamp and
  listed on the Admin landing page for the last 24 hours.

A Guest cookie, or any session without the Admin key, gains nothing: Admin
access depends only on that key plus a fresh timestamp, both inside the signed
session.

## Admin Booking lookup

`/admin` and `/admin/bookings` are the desk's lookup tool. Both need the Admin
session.

- `?date=YYYY-MM-DD` lists every Booking for a date in the bookable window —
  Field name, Guest name, phone, Price and Confirmation code — with cancelled
  Bookings marked and showing their cancellation reason.
- `?q=` searches by Confirmation code (exact, six digits) or by phone number.
  The phone search compares digits only, so spaces, dashes, brackets, dots and a
  leading `+` make no difference. A search with no matches says so.
- Field names come from one statement with an explicit
  `INNER JOIN fields f ON f.id = b.field_id`, not a per-row lookup.
- `/admin/bookings/<id>/contact` edits a Guest's name, phone or email only. The
  URL and the `UPDATE` name no Field, date or Slot, so an edit cannot move a
  Booking; the same validation as the Guest's booking form applies, and a
  rejected edit saves nothing.

## Cancelling a Booking

Cancelling is how a phone call ends: the Booking is released, never deleted.

- `/admin/grid?date=YYYY-MM-DD` is the desk's grid — the same Slots the Guest
  grid shows, with the Guest, phone and Confirmation code in each booked cell
  and a Cancel link. A cancelled Booking is not taken, so its cell shows as
  available with the band's Price the moment the Cancellation is written.
- `/admin/bookings/<id>/cancel` asks for a required reason and then sets
  `status = 'cancelled'`, `cancellation_reason` and `cancelled_at`. The Guest,
  Price and Confirmation code are untouched, so the row survives for staff to
  explain the released Slot. The confirmation link still prints.
- Cancelling a Booking that is already cancelled is refused with a message and
  leaves the first reason in place.
- The Slot is not held for anyone: the next Guest to book it online gets it.
- The database enforces one confirmed Booking per Slot with a unique key over a
  stored generated column that is `1` when confirmed and `NULL` when cancelled.
  Any number of cancelled Bookings may therefore share a Slot, while a second
  confirmed Booking fails as "just taken". Changing `status` alone relaxes the
  key; the application never rewrites the constraint.

<br />

## Blocking a Slot

A Block closes one Slot on one date without pretending a Guest took it.

- `/admin/grid?date=YYYY-MM-DD` shows each Block as a **Blocked** badge with its
  note and Edit and Remove links, visually distinct from a **Booked** cell; the
  same page's **Block a Slot** link opens the form.
- `/admin/blocks/new` takes a Field, date, Slot and a **required** note. The
  new Block appears on the Admin grid as Blocked and on the Guest grid as
  **Unavailable**, so a Guest can tell a closure from a Slot another Guest
  holds.
- `/admin/blocks/<id>/edit` corrects a Block's Field, date, Slot and note
  without deleting and recreating it; both grids follow the change.
- `/admin/blocks/<id>/delete` removes the Block and returns the Slot to
  availability with its Price.
- A Slot that already holds a confirmed Booking is refused with a message
  naming that Booking's Confirmation code; cancel it first. A duplicate Block
  is refused too. The database enforces both: `blocks` is unique on
  `(field_id, block_date, slot_start_hour)`.
- A multi-day closure is entered as one Block per day. Every Block route needs
  the Admin session.

<br />

## Managing Fields

`/admin/fields` is the Field list; every route below needs the Admin session.

- The list shows every Field — inactive ones too — with its name, surface and
  Active/Inactive badge, plus Edit and Delete links.
- `GET /admin/fields/new` and `POST /admin/fields/new` add a Field with a
  required name (up to 80 characters), a required surface (up to 40) and an
  active flag. An active Field is on the Guest grid straight away; an inactive
  one stays off it.
- `GET|POST /admin/fields/<id>/edit` changes those three details. Clearing
  **Active** closes the Field to new Bookings and leaves its Bookings and
  Blocks untouched; ticking it puts the Field back on the grid.
- `GET|POST /admin/fields/<id>/delete` deletes a Field only when it has no
  Bookings and no Blocks. Otherwise the page and the POST are refused with a
  message counting what still uses it, and nothing is removed. The guarantee is
  `ON DELETE RESTRICT` on `bookings.field_id` and `blocks.field_id`; the app
  turns MySQL's error 1451 into that message instead of a 500.
- A duplicate Field name is refused with a message, so `uq_fields_name` never
  surfaces as a server error.
- Both grids render all active Fields rather than a fixed four, so a new Field
  becomes a column and an inactive one loses its column.

<br />

