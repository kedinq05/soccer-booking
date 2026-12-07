# Price is a snapshot; bands come from Season and hour

Every Booking stores the Price it was quoted. Price is looked up from a park-wide rate table keyed by Rate band, and the band of a Slot is derived by one pure function from two inputs: the Season of the booking date and the Slot's start hour. When the park changes a rate, existing Bookings keep the amount the Guest was told on the phone.

The alternative — computing the Price from current rates whenever it is displayed — is one lookup cheaper at booking time and permanently confusing afterwards: a Guest's quote silently changes, and a cancellation conversation has no shared number to argue about. We paid for this with a denormalised column written exactly once per Booking.

Rates are park-wide rather than per-Field: four pitches of the same surface and size at one park have no reason to differ, and a per-Field rate table invites a pricing mistake nobody notices until a Guest is overcharged.

Bands describe demand, which in this park is driven by weather. Summer (May–September) heat makes midday the emptiest part of the day, so 12:00 and 14:00 are the cheapest band. Winter (November–February) inverts that: midday is the warmest and most wanted, so it climbs to the dearest band. March, April and October are a shoulder season that behaves like winter except that midday stays mid-priced.

Consequence: the band function is a 3×7 table, not a formula. Adding a Season or changing a boundary is a code change plus a test, and no historical Booking is affected.
