# Defects caught

| Issue | What was wrong | How I caught it | Fix commit |


| 0001 | D1: `app/config.py` hardcoded a default Admin password hash (for "parkadmin") and a default `SESSION_SECRET`. Without an env file, the app accepts a password anyone can read in the repo, and anyone who knows the secret could forge an Admin session. PRD line 174 says defaults belong in the example env file, not the code. | Reviewed app/config.py after committing the agent's code; found the hash on lines 22–25 and the default secret on line 32. |80cc32d 696043d|

| 0004 | D2: Issue 0004 added an `admin_login_attempts` table to `db/schema.sql`, but the agent never rebuilt the running database or said it needed rebuilding. Docker only runs schema.sql when the database is first created, so the table didn't exist, and a wrong admin password crashed with "500 Internal Server Error" instead of showing a message. The agent's tests passed because they rebuild the test database every run. | After committing issue 0004, I tested the admin login in the browser. I entered a wrong password at /admin/login and got a 500 Internal Server Error instead of a "password not accepted" message. I checked the server log in the terminal, which showed `Table 'soccer_booking.admin_login_attempts' doesn't exist`. | f1e95ca |

| 0004, 0005 | D3: After signing out, pressing the browser's Back button showed the Admin bookings page again, with Guest names and phone numbers. Admin pages were sent without a "don't store this page" header, so the browser kept a copy. On the park's shared desk computer, the next person could see Guest details after the Admin signed out (story 40). | I signed in, opened the bookings list, clicked Sign out, then pressed Back in Chrome. The bookings page with Guest phone numbers came back. When I pressed Reload, it sent me to the sign-in page, so the session had ended and the browser was showing a saved copy. | af9a851 |
