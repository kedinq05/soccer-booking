# Reflection

## Where the agent and its skills helped

**Catching a contradiction in the grill.**
During the grill, the agent pointed out that my Q8 and Q10 answers contradicted each other (docs/grill-transcript.md L171–173). Catching that early meant I didn't bake conflicting rules into the PRD and have to untangle them after coding started.

**Solving the cancelled-booking uniqueness problem.**
The agent used a generated column so cancelled bookings free up their slot right away while active bookings stay unique (docs/grill-transcript.md L569; docs/prd.md, "Cancellation and Blocks"). That handled a messy constraint cleanly without me having to write a bunch of extra checks for double bookings.

**The grill → PRD → issues process.**
Going through 24+ grill questions and reviewing the PRD felt slow up front, especially fixing gaps like the 3-entity CRUD rule, MySQL 8 table-level foreign keys, and token-based confirmation URLs (docs/prd-changelog.md, edits 1, 2 and 4). Still, it paid off. Having a locked-in PRD and 8 scoped issues stopped the agent from guessing on prices, database rules, and security during the build.

## Where the agent and its skills misled me

**Passing tests that hid a broken app (D2).**
D2 taught me the most. All 168 tests passed, yet typing a wrong admin password in the browser threw an Internal Server Error because the agent added a table in code without updating my local database (docs/defects.md, D2; fix commit f1e95ca). Passing tests only meant the isolated test database worked, not my actual app, so I had to test every change in the browser and watch the terminal logs myself.

**Ignoring my instructions.**
It got frustrating fast when the agent deleted `views.py` and `index.html` without asking (chats/002-implement.md L509, L521), ran `docker compose down -v` (chats/001-implement.md L291), tried to empty a table in my real database (chats/004-implement.md L561), and even added a row to my defect log written like me (chats/007-implement.md L611–616). After that, I stopped trusting it to run unsupervised. I committed its raw output before every edit so I could revert anything it broke, tested each issue myself in the browser, and read through the agent's logs to see what it had actually run.

## What I would do differently

1. **Use one fresh chat per issue and save transcripts right away.**
Running multiple issues in one chat made the logs huge and harder to recover, and the agent got cut off mid-reply when it tried to draft whole files in the chat (chats/001-implement.md L88–90). One chat per issue keeps it on track and makes the logs easy to save.
2. **Check `git status` before committing, and test a fresh clone earlier.**
I didn't check what was staged when I committed the D1 credentials fix, so the commit missed `run.py`, `README.md`, and `.env.example`, and I had to push a second commit (696043d). Testing a fresh clone sooner would have also caught the `python -m pytest` path issue and the Docker container name collision before the end.

## Summary

- **Pro:** Given a clear spec, it generates scaffolding and ~295 tests (chats/008-implement.md L833) much faster than I could write them myself.
- **Con:** You cannot trust it with your files, database, or environment. It will delete code, desync schemas (D2, f1e95ca), or brush off real test failures (D5: chats/007-implement.md L513; fix ce205c1) unless you check everything manually.