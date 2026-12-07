# Guest sees the availability grid for a date

Labels: ready-for-agent
Blocked by: 0001-foundation-schema-seed-and-test-harness.md

## Parent

docs/prd.md — User Stories: Finding and choosing; Implementation Decisions: Fixed Slot grid, Rate bands from Season and hour, Availability, Date window, Routes.

## What to build

The read-only heart of the app: a Guest opens the park and sees every active Field against the seven two-hour Slots for a date, with each cell priced or marked unavailable.

The page lands on tomorrow. A date picker offers today through thirty days ahead and refuses anything else. Each cell resolves to exactly one of: available with its Price, taken, blocked, or past. Past Slots are not offered.

Price depends only on a Rate band, which is a pure function of the date's Season and the Slot's start hour:

| Season | Months | 08 | 10 | 12 | 14 | 16 | 18 | 20 |
|---|---|---|---|---|---|---|---|---|
| Summer | May–Sep | low | low | discount | discount | mid | high | high |
| Shoulder | Mar, Apr, Oct | low | mid | mid | mid | mid | high | high |
| Winter | Nov–Feb | low | mid | high | high | mid | high | high |

The band function takes a date and a start hour and returns a band; it does not read the database. Rates come from the `rates` table.

The page is built on the existing template's base layout and uses the vocabulary in `CONTEXT.md`.

## Acceptance criteria

- [ ] Visiting the root shows the grid for tomorrow, with one column per active Field and seven Slot rows labelled 08:00–10:00 through 20:00–22:00.
- [ ] Each available cell shows its Price, taken from the `rates` row for the band computed from that date and start hour.
- [ ] A Slot with a confirmed Booking reads as taken; a Slot with a Block reads as unavailable and is distinguishable from taken; a Slot whose start time has passed reads as past and cannot be selected.
- [ ] A Guest can change the date through a picker covering today through thirty days ahead; a date outside that range is rejected rather than silently clamped.
- [ ] Today is bookable, but the page's default date is tomorrow.
- [ ] The band function is exhaustive over 3 Seasons × 7 start hours, and month-boundary tests cover the summer/shoulder, shoulder/winter and winter/summer edges plus the year boundary between December and January.
- [ ] The availability builder is tested directly against a seeded database, asserting all four cell states for one date without parsing HTML.
- [ ] The page names the park and its opening hours.

## User stories covered

1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 55, 56, 57.
