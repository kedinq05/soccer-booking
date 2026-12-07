# Soccer Field Booking

A booking service for the soccer fields at a single public park. Guests reserve a field for a fixed window without creating an account; park staff manage the schedule through a shared admin login.

## Language

**Park**:
The single venue whose fields this app schedules.
_Avoid_: Facility, complex, location

**Field**:
One of the four playable pitches at the Park.
_Avoid_: Court, pitch, rink, ground

**Slot**:
A fixed two-hour window on a Field, sized for a match plus arrival and warm-up.
_Avoid_: Time block, appointment, session

**Booking**:
A Guest's claim on one Field for one Slot on one date.
_Avoid_: Reservation, appointment, rental

**Guest**:
A person who books a Field without creating an account.
_Avoid_: User, customer, client, member

**Block**:
An Admin's decision that one Slot on one date on one Field is unavailable, whether or not anyone has booked it.
_Avoid_: Closure, blackout, maintenance window

**Confirmation code**:
The short reference that identifies a Booking to its Guest and to park staff.
_Avoid_: Booking ID, reference number, ticket

**Cancellation**:
An Admin's act of releasing a Booking, ending its Guest's claim on the Slot.
_Avoid_: Refund, void, delete, withdraw

**Admin**:
Park staff acting under the park's single shared supervisor-issued credential.
_Avoid_: Staff account, operator, superuser

**Season**:
The stretch of the year that decides which hours of the day are in demand — summer heat pushes people out of midday, winter cold pushes them into it.
_Avoid_: Period, quarter, term

**Rate band**:
The demand tier a Slot falls into, determined by its Season and its hour of day. Rates are park-wide: every Field charges the same for the same band.
_Avoid_: Peak period, tariff, pricing window

**Price**:
The amount owed for a Booking, fixed when the Booking is made and paid at the Field.
_Avoid_: Fee, charge, cost, total due
