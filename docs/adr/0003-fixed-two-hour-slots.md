# Fixed two-hour slots instead of arbitrary start times

A Field is bookable only in seven pre-defined two-hour windows per day, 08:00–10:00 through 20:00–22:00. A Booking names a Field, a date, and one of those windows; it never names a start time plus a duration.

The reason is double-booking. With a fixed grid, "is this Slot free" is a single equality lookup and the database can enforce it with one unique constraint on `(field_id, booking_date, slot_start_hour)`. Arbitrary ranges would need overlap predicates on every read and write, a transactional lock in the availability path, and a rule for part-hour gaps — all of it correct only if the app is. We gave up the ability to sell a 90-minute game, a 45-minute training session, or a half-hour of warm-up before another group's match; two hours covers a match plus arrival comfortably, which is the requirement that mattered.

Consequence: the Slot grid is a constant in the code and the set of legal `slot_start_hour` values is fixed at 8, 10, 12, 14, 16, 18, 20. Changing the grid later is a data migration, not a config change.
