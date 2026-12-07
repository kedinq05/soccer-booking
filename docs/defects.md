# Defects caught

| Issue | What was wrong | How I caught it | Fix commit |


| 0001 | D1: `app/config.py` hardcoded a default Admin password hash (for "parkadmin") and a default `SESSION_SECRET`. Without an env file, the app accepts a password anyone can read in the repo, and anyone who knows the secret could forge an Admin session. PRD line 174 says defaults belong in the example env file, not the code. | Reviewed app/config.py after committing the agent's code; found the hash on lines 22–25 and the default secret on line 32. |80cc32d 696043d|