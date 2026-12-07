# Admin logs in on a dedicated route

Labels: ready-for-agent
Blocked by: 0002-guest-availability-grid.md

## Parent

docs/prd.md — User Stories: Admin (37–40, 52, 53); Implementation Decisions: Admin, Configuration.

## What to build

The park's single shared credential, and nothing else yet.

One Admin password, supplied as a hash in configuration and never stored in the database. A dedicated login route renders a bare page with a password field and no Guest controls. A correct password writes an Admin session key that is distinct from any Guest state, so a page never infers Admin rights from the mere presence of a cookie. Logging out clears it, and the session expires on its own after an idle period.

Every Admin route added by later issues depends on this one through a single guard, so unauthenticated requests are redirected to the login page rather than shown an empty admin screen.

Failed attempts are recorded somewhere an Admin can see them, so a colleague repeatedly guessing the shared password does not go unnoticed; a simple count with timestamps is enough.

## Acceptance criteria

- [ ] `/admin/login` renders a password form with no Guest navigation to the booking flow.
- [ ] The correct password authenticates and lands on an Admin page; a wrong password fails with a message and does not authenticate.
- [ ] The Admin credential is read from configuration as a hash; the plaintext password is not in the database and not in source.
- [ ] An unauthenticated request to any Admin route redirects to the login page.
- [ ] A Guest holding a booking cookie or a stale Guest session gains nothing: Admin access depends only on the Admin session key.
- [ ] Logging out revokes access immediately.
- [ ] An Admin session expires after the configured idle period, and a request after expiry redirects to login.
- [ ] Failed login attempts are recorded with a timestamp and are visible to an authenticated Admin.
- [ ] Tests cover success, failure, redirect for unauthenticated access, logout revocation and expiry.

## User stories covered

37, 38, 39, 40, 52, 53.
