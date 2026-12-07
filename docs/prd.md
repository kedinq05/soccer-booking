# PRD — Soccer field booking at the park

Labels: ready-for-agent
Blocked by: none

## Problem Statement

The park has four soccer Fields with lights, open 08:00–22:00, and no way to reserve them other than a phone call and a paper sheet at the front desk. A Guest who wants a Field has no idea whether it is free, cannot see what it costs, and has to ring during staffed hours. Staff, for their part, keep a schedule by hand: they take bookings, cross out maintenance, and re-cross the sheet when somebody calls to cancel. Two staff members writing on the same sheet produce double-bookings, and a Guest who is told "the evening is full" cannot tell whether that means booked or closed for resurfacing.

There is also no honest pricing. Midday in summer is the emptiest time of day because of the heat, and late evening is the busiest because it is the only cool part, but the desk quotes one number for both. Nobody wants to call and ask the price, and staff do not want to answer that call forty times a day.

## Solution

A small web app, built on the existing Flask template, that shows the park's real schedule for the next month and lets a Guest reserve a Slot in three clicks without creating an account.

A Guest picks a date, sees every Field and every Slot for that date with its Price, picks one, leaves a name and a phone number, and is shown a six-digit Confirmation code on screen. The Booking appears on the grid as taken, and the Price they saw is the Price they owe at the Field.

A single shared Admin login — held by the park supervisor, password issued to whoever is on the desk — lets staff search Bookings, cancel one when a Guest calls, correct a Guest's contact details, and Block a Slot when the Field is closed. Cancelling releases the Slot immediately, so a Guest who wants a different time calls in, staff cancel the old Booking, and the Guest re-books online while still on the phone.

## User Stories

**Finding and choosing**

1. As a Guest, I want to see the park's schedule for a chosen date, so that I can tell at a glance which Fields and Slots are free.
2. As a Guest, I want the schedule to show all active Fields side by side, so that I can compare Slots on different pitches without navigating.
3. As a Guest, I want each Slot labelled with its Price, so that I know what I will owe before I commit.
4. As a Guest, I want the schedule to open on tomorrow rather than today, so that I am not shown Slots that have already started or that staff are still handling on the same day.
5. As a Guest, I want a date picker covering today through thirty days ahead, so that I can plan around a match without ringing the park.
6. As a Guest, I want dates beyond thirty days to be visibly unavailable, so that I do not expect to book into a maintenance closure the park has not planned yet.
7. As a Guest, I want a Slot that has already been taken to say it is taken, so that I understand why I cannot pick it.
8. As a Guest, I want a Slot the park has Blocked to say it is unavailable, so that I do not think another Guest has grabbed it.
9. As a Guest, I want a Slot in the past to be unselectable, so that the schedule is never misleading.
10. As a Guest, I want each Slot to be a clear two-hour window, so that I know how long I have the Field and can plan arrival and warm-up around it.
11. As a Guest, I want to see the late-evening Slots the lights make possible, so that I can play after work.
12. As a Guest, I want the park's name and opening hours on the page, so that I know I am in the right place.

**Booking**

13. As a Guest, I want to book without creating an account, so that a forgotten password can never stop me playing.
14. As a Guest, I want to enter my name, so that the park knows who the Booking belongs to.
15. As a Guest, I want to enter my phone number, so that the park can reach me if something changes and so that staff can find my Booking when I call.
16. As a Guest, I want to give an email address if I choose to, so that the park has a second way to reach me without making it mandatory.
17. As a Guest, I want to add a short note about my Booking, so that I can mention a team name or ask for something reasonable.
18. As a Guest, I want to see the total Price on the confirmation step, so that the amount is never a surprise when I arrive.
19. As a Guest, I want to be told that the Price is paid at the Field, so that I do not look for a payment screen.
20. As a Guest, I want my Booking submitted in one action, so that I do not lose the Slot while filling in a form.
21. As a Guest, I want a six-digit Confirmation code shown on screen, so that I can write it down or photograph it and quote it on the phone.
22. As a Guest, I want the Confirmation code to be digits only, so that I can read it aloud to staff without confusion between letters and numbers.
23. As a Guest, I want a printable confirmation page, so that I have something to show at the gate.
24. As a Guest, I want a message if the Slot was taken while I was filling in the form, so that I understand why my Booking failed and can pick another.
25. As a Guest, I want a clear message if my phone number or name is not acceptable, so that I can fix it without guessing.
26. As a Guest, I want a clear message if I pick a date outside the booking window, so that I know the park takes bookings one month ahead.
27. As a Guest, I want my Booking to be rejected if the Field is closed, so that I cannot reserve a Field under maintenance.
28. As a Guest, I want to book the same Field again for a different date without re-entering everything twice, so that a weekly game is not painful.

**Confirming and turning up**

29. As a Guest, I want the Confirmation code and Price on the confirmation page, so that everything I need is in one place.
30. As a Guest, I want the confirmation page to repeat the date, Field and Slot, so that I cannot misremember which pitch I booked.
31. As a Guest, I want the confirmation page to show the park's cancellation policy, so that I know I must ring rather than expecting to cancel online.
32. As a Guest, I want the Price I was quoted to be the Price recorded against my Booking, so that a later rate change cannot alter what I owe.

**Cancelling and changing**

33. As a Guest, I want to cancel by ringing the park, so that I can talk to a person when my plans fall through.
34. As a Guest, I want the Slot to be free for someone else as soon as my Booking is cancelled, so that the park does not lose the sale.
35. As a Guest, I want to re-book a different Slot online straight after my cancellation, so that I keep my evening without needing the staff to do it for me.
36. As a Guest, I want to be told by staff that my Slot may be taken by someone else in the meantime, so that I am not surprised if my re-booking fails.

**Admin**

37. As an Admin, I want a dedicated login page, so that Guests never see an admin control on a page they are booking from.
38. As an Admin, I want to log in with the shared park password, so that the supervisor can decide who has access without managing accounts.
39. As an Admin, I want my login to be separate from the Guest booking flow, so that an admin session in a shared browser does not turn a Guest into an Admin.
40. As an Admin, I want to log out, so that the next person at the desk is not acting as me.
41. As an Admin, I want to browse any date in the window, so that I can answer "is the 14th free?" in one second.
42. As an Admin, I want to see all Bookings for a date with Field name, Guest name, phone, Price and Confirmation code, so that I can match a caller to a Booking.
43. As an Admin, I want to search Bookings by Confirmation code, so that I can find one while the Guest is still on the phone.
44. As an Admin, I want to search Bookings by phone number, so that I can find a Guest who has lost their code.
45. As an Admin, I want to see cancelled Bookings for a date, so that I can explain what happened to a Slot.
46. As an Admin, I want to cancel a Booking with a reason, so that the record shows why the Slot was released.
47. As an Admin, I want the Slot to become bookable the moment I cancel, so that the Guest on the phone can re-book it immediately.
48. As an Admin, I want to correct a Guest's name, phone or email, so that a mistyped number does not make a Booking unreachable.
49. As an Admin, I want to Block a Slot with a note, so that maintenance and closures are visible on the same grid as Bookings.
50. As an Admin, I want to unblock a Slot, so that a closed Field can be reopened when the work finishes early.
51. As an Admin, I want Blocked Slots to look different from booked Slots, so that I can tell a closure from a customer.
52. As an Admin, I want rejected login attempts to be visible, so that a colleague hammering the shared password does not go unnoticed.
53. As an Admin, I want my session to expire, so that a forgotten browser at the desk is not a permanent open door.
64. As an Admin, I want to see a list of all Fields, so that I can manage them in one place.
65. As an Admin, I want to add a Field with a name, surface and active flag, so that a new pitch can be booked.
66. As an Admin, I want to edit a Field's name, surface and active flag, so that I can correct details or close a Field.
67. As an Admin, I want deleting a Field to be rejected with a clear message if any Bookings or Blocks use it, so that no Booking loses its Field.
68. As an Admin, I want to edit an existing Block's date, Slot start hour and note, so that I can fix a closure without deleting it.

**Pricing**

54. As an Admin, I want the Price of a Slot to be fixed by the park's rate table, so that I never have to quote from memory.
55. As a Guest, I want summer midday Slots (12:00 and 14:00, every day) to be cheaper, so that I am rewarded for taking the time nobody wants.
56. As a Guest, I want winter midday Slots to cost the most, so that the Price reflects how many people want the warmest hours.
57. As a Guest, I want the same Price on every Field, so that choosing a pitch is never a pricing decision.
58. As an Admin, I want rate changes to apply only to future Bookings, so that a Guest quoted yesterday is not charged tomorrow's price.

**Operations**

59. As the supervisor, I want the database to be buildable from a schema script and filled from a seed script, so that the park's setup is reproducible.
60. As the supervisor, I want the app to run from a documented Docker setup, so that a replacement laptop does not need a locally installed MySQL.
61. As the supervisor, I want the default Admin password documented as changeable, so that the shared password is not the one shipped in the repo.
62. As a developer, I want the tests to run against a real MySQL database, so that a broken query fails the suite rather than the park.
63. As a developer, I want the test database kept separate from the development database, so that running tests never wipes a demo.

## Implementation Decisions

### Domain vocabulary

The PRD uses the terms fixed in `CONTEXT.md`: **Park**, **Field**, **Slot**, **Booking**, **Guest**, **Block**, **Confirmation code**, **Cancellation**, **Admin**, **Season**, **Rate band**, **Price**. Code identifiers, SQL, templates and tests use these words and no synonyms.

### Fixed Slot grid

Seven Slots per Field per day, each two hours: start hours 08, 10, 12, 14, 16, 18, 20. A Booking names a Field, a date and a start hour — never a start time plus a duration. The grid is a constant in the application, not configuration. This is recorded in ADR 0003.

### Rate bands from Season and hour

Price is park-wide and depends only on a Rate band. A Slot's band is computed by one pure function of the booking date's Season and the Slot's start hour, over the slot start hours above.

| Season | Months | 08 | 10 | 12 | 14 | 16 | 18 | 20 |
|---|---|---|---|---|---|---|---|---|
| Summer | May–Sep | low | low | discount | discount | mid | high | high |
| Shoulder | Mar, Apr, Oct | low | mid | mid | mid | mid | high | high |
| Winter | Nov–Feb | low | mid | high | high | mid | high | high |

The band name for the cheapest summer tier is `discount` rather than `hot`, because the name describes the Price rather than the weather. Rates live in a park-wide table of four rows, one per band, and each Booking stores the Price it was quoted. Prices per two-hour Slot: discount $40, low $60, mid $80, high $100.

### Identity

There is no user table and no Guest account. A Booking carries `guest_name` (required), `guest_phone` (required), `guest_email` (optional) and `guest_notes` (optional). The Confirmation code alone is never sufficient to identify a Booking.

### Confirmation code

Six random digits, generated in the application, unique across Bookings, retried on collision. It is displayed on screen and printed; nothing is emailed or texted, because the assignment forbids payment and there are no messaging credentials in the environment. There is no public lookup page: the Guest keeps the code, and staff search by code or phone.

### Admin

One shared credential, stored as a password hash in configuration and never in the database. Admin authentication lives on its own login route and writes a session key distinct from any Guest state, so a page's behaviour depends on that key and not on the presence of a cookie alone. Sessions expire.

Admin may: view the grid for any bookable date, list and search Bookings, cancel a Booking with a reason, edit a Booking's Guest contact details, Block a Slot with a note, edit a Block, unblock a Slot, and manage Fields (list, create, edit, delete). Admin may **not** create a Booking, and may **not** reassign one to another Slot — a reschedule is a Cancellation followed by the Guest booking online. This follows Q14 (b) and Q15 (a): the released Slot becomes publicly available at once, and the app does not hold it.

### Cancellation and Blocks

`Cancellation` sets a Booking's status and reason; it never deletes the row, so staff can explain a released Slot. Because the Slot must become bookable again, the uniqueness guarantee cannot be a plain unique key on `(field_id, booking_date, slot_start_hour)` — that would let a cancelled Booking hold its Slot forever. MySQL has no partial indexes, so the tables carry a stored generated column that is `1` for a confirmed Booking and `NULL` for a cancelled one, and the unique key includes it; MySQL treats `NULL`s as distinct, so any number of cancelled Bookings may share a Slot while at most one confirmed Booking may.

A Block shares the same three-part key (Field, date, Slot start hour) and carries a note. A Slot is unavailable if a confirmed Booking or a Block exists for it.

### Availability

The grid for a date is assembled from three sources — the seven Slots × all active Fields, the confirmed Bookings for that date, and the Blocks for that date — and each cell resolves to one of: available (with Price), taken, blocked, or past. Past Slots are hidden or marked unselectable rather than offered. The Admin Booking list fetches the Field name with an explicit SQL INNER JOIN between bookings and fields, not separate queries.

### Date window

The grid defaults to tomorrow. The date picker offers today through thirty days ahead. Same-day Booking is allowed for Slots that have not started; today is not the default because staff need time to reconcile same-day activity before it can be trusted as full inventory.

### Data access

Plain SQL through `pymysql` with a thin helper module per table — no ORM and no migrations, because `db/schema.sql` is the single source of truth and `db/seed.sql` its companion. Recorded in ADR 0001.

### Schema shape

Five tables:

- `fields` — name, surface, active flag. Four rows.
- `rates` — one row per Rate band (`low`, `mid`, `high`, `discount`) with a Price per Slot: discount $40, low $60, mid $80, high $100.
- `bookings` — Field, date, Slot start hour, Guest name, phone, optional email and notes, quoted Price, Confirmation code, access_token (CHAR(32), unique, random hex), status, cancellation reason and timestamp, created timestamp, plus the generated column that makes the unique key partial. `field_id` has a table-level FOREIGN KEY (field_id) REFERENCES fields(id) ON DELETE RESTRICT.
- `blocks` — Field, date, Slot start hour, note, created timestamp, unique on the triple.  `field_id` has a table-level FOREIGN KEY (field_id) REFERENCES fields(id) ON DELETE RESTRICT.
- No sessions table and no users table. 

Foreign keys are written as separate FOREIGN KEY clauses, not inline on the column, because MySQL 8 ignores inline REFERENCES.

`db/schema.sql` drops and recreates the database and all tables, so a re-run always yields a known state. `db/seed.sql` inserts the four Fields, the four rates, and a handful of demonstration Bookings and Blocks whose dates are relative to the load date (CURRENT_DATE + INTERVAL n DAY), from yesterday through 14 days ahead, never hardcoded calendar dates.

### Configuration

Database and Admin configuration come from environment variables with documented defaults in an example env file: a MySQL URL, the Admin password hash, and a session secret. The default Admin password is documented as one to change, not as one to keep.

### Local MySQL

A compose file runs MySQL 8 with its port bound to `127.0.0.1:3307` so it cannot collide with a locally installed server, and mounts `db/schema.sql` and `db/seed.sql` as initialisation scripts so a fresh volume is already populated. Development and test databases are separate schemas on the same server.

### Routes

Guest: the grid for a date, a booking form for a chosen Field/date/Slot showing the Price, booking submission, anda confirmation page addressed by the Booking's access_token (/bookings/<token>), not by the Confirmation code. The page shows the six-digit Confirmation code and the notice: "No email is sent. Bookmark or save this link if you want to return and print this confirmation later."

Admin: login, logout, the grid, the Booking list with search, cancel, edit Guest contact details, Block creation, Block editing and Block removal, and Field management: GET /admin/fields (list with Edit and Delete), POST /admin/fields, POST /admin/fields/:id/edit, POST /admin/fields/:id/delete, and POST /admin/blocks/:id/edit.

## Testing Decisions

**What makes a good test here:** it asserts something a Guest or an Admin can observe — the state of a Slot in the grid after an action, the text on the confirmation page, the row that survives in the database. It does not reach into helper internals or assert on SQL strings. A test that passes while the app is wrong about which Slot is free is worthless, so the SQL is exercised, never mocked.

**Single strategy, per Q27 (a):** pytest against a real MySQL instance, no database mocks. The suite needs Docker running; this is accepted deliberately in exchange for catching the class of bug that actually threatens this app — a query that returns the wrong availability.

**Test database:** a dedicated schema, `soccer_booking_test`, separate from the development schema, created by running `db/schema.sql` with the database name overridden. Each test starts from a known state: seed the four Fields and the four rates, truncate Bookings and Blocks. Test runs never touch the development schema.

**Seams, highest first:**

1. **HTTP** — Flask's test client against the real app and real test database. Covers booking, the confirmation page, validation failures, the taken-Slot race, Admin login, Cancellation, Blocks. This is where most tests live.
2. **Availability resolution** — the grid builder, called directly with a database already in a known state, to assert the four cell states for a date without parsing HTML.
3. **Rate band function** — pure, no database. Exhaustive over the 3 Seasons × 7 start hours, plus month-boundary cases at the edges of summer, shoulder and winter, and the year boundary between New Year's Eve and January.

**What is tested:**

- Availability: available/taken/blocked/past resolution; a cancelled Booking frees its Slot; a Block hides a Slot; past Slots are not offered.
- Booking: happy path yields a Booking, a six-digit code, and the band's Price; duplicate Slot is rejected with the taken message; a Blocked Slot is rejected; Field-inactive is rejected; date outside the window is rejected; missing phone is rejected; malformed phone and email are rejected; notes over the length limit are rejected.
- Price: the recorded Price equals the rate for the computed band, and changing a rate afterwards leaves existing Bookings unchanged.
- Admin: unauthenticated access to Admin routes redirects to login; wrong password fails; login grants access; logout revokes it; Cancellation sets status and reason and frees the Slot; contact-detail edits persist;Block and unblock take effect on the grid.
- Confirmation page: visiting /bookings/<six-digit code> or an invalid token returns 404 and never shows a Guest's name or phone.
 - Fields: the field list page loads; a Field can be created; name, surface and active can be edited; a new active Field appears on the public grid; deleting a Field with Bookings or Blocks is rejected with a message. Blocks: a Block's note and Slot start hour can be edited.
- Schema: `schema.sql` applied to an empty database produces all five tables, and the unique key rejects a second confirmed Booking for the same Slot while permitting a cancelled and a confirmed Booking for it.

**Prior art:** none in the repository — `tests/` is empty and `pytest` is not yet in `requirements.txt`. This PRD establishes the convention.

## Out of Scope

- Payments of any kind, including deposits, refunds, and card capture. The Price is informational and paid at the Field.
- Guest accounts, registration, login, password reset, and Guest self-cancellation.
- Emailing or texting a Confirmation code; SMS and SMTP integration.
- A public Booking lookup page.
- Admin-created Bookings and admin reassignment of a Booking to another Slot.
- Slot holds or reservations-in-progress that would keep a released Slot off the market.
- Multiple parks, per-Field pricing, tournaments, leagues, recurring bookings, and season passes.
- Availability calendars, week views, and email reminders.
- Accessibility audit, internationalisation, and mobile-app clients.
- Rate-band administration in the UI; rates are seed data changed by editing SQL.

## Further Notes

- **Same-day Booking is ambiguous and this PRD picks a reading.** Q25 says the grid should default to tomorrow because same-day reservations are hard to keep track of, while Q26's accepted validation allows today with no past Slot. This PRD threads both: today is bookable, tomorrow is the default view. If same-day Booking should be forbidden outright, the change is one validation rule and one test — say so and it flips.
- **The Q14 (b) + Q15 (a) consequence stands.** A Guest who rings to move their evening may lose that evening to another Guest while they re-book. The app does nothing to prevent it. Staff should say so on the call; the confirmation page states the cancellation policy.
- **Rate band naming.** `discount` replaces the `hot` in Q29's list of four bands. It is a one-word change in the seed and the constant table if the original name is preferred.
- The template ships unused Atlantis dashboard includes and a Bootstrap "Business Casual" theme; the Guest pages extend the existing base layout, and the unused includes are left alone rather than deleted.
- `flask_migrate` and `cryptography` in `requirements.txt` are template leftovers; `pytest` is the only addition this PRD requires.
