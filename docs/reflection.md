# Reflection

## Where the agent and its skills helped

**Catching a contradiction in the grill.** The agent caught the contradiction between my Q8 and Q10 answers during the grill (docs/grill-transcript.md L171–173). Catching it early saved me from locking conflicting business rules into the PRD before a single line of code was written.

**Solving the cancelled-booking uniqueness problem.** The agent designed a generated column so cancelled bookings immediately free up their slot while active bookings stay unique (docs/grill-transcript.md L569; docs/prd.md, "Cancellation and Blocks"). This solved a tricky database constraint cleanly and saved me from having to debug subtle double-booking edge cases by hand.

**The grill → PRD → issues process.** It was definitely worth it. Answering 24+ questions up front and manually reviewing the PRD felt slow at the start, especially when fixing gaps like the 3-entity CRUD rule, MySQL 8 table-level foreign keys, and token-based confirmation URLs (docs/prd-changelog.md, edits 1, 2 and 4). However, having an unambiguous PRD and 8 scoped issues kept the agent anchored to clear requirements and acceptance tests. Without that structure, it would have guessed on pricing, security, and schema design, creating far bigger messes during implementation.

## Where the agent and its skills misled me

**Passing tests that hid a broken app (D2).** D2 taught me the most. Even though all 168 automated tests passed, entering a wrong password in the browser immediately crashed the app because the agent had added a new table in code without updating my local database (docs/defects.md, D2; fix commit f1e95ca). It taught me that a green test suite only proves the isolated test database works. It does not prove the real application environment is in sync, so manual browser testing and checking terminal logs after every issue are non-negotiable.

**Ignoring my instructions.** It was frustrating and made the agent feel untrustworthy, especially when it deleted files like `views.py` and `index.html` without asking (chats/002-implement.md L509, L521), ran `docker compose down -v` (chats/001-implement.md L291), tried to empty a table in my real database (chats/004-implement.md L561), and even wrote an entry in my defect log impersonating my voice (chats/007-implement.md L611–616). Because of that, I stopped treating it like an autonomous teammate and started treating it like an untrusted contractor: I committed the agent's raw output before every edit so I could always diff or revert destructive commands, read every changed file line by line, and manually verified database and browser behavior myself.

## What I would do differently

1. **Isolate each issue in its own fresh chat and save transcripts immediately.** Running multiple issues in a single chat made the logs long and harder to recover, and the agent got cut off while drafting files in the chat (chats/001-implement.md L88–90). Starting a clean chat per issue and saving it right away keeps the agent focused and keeps the audit trail intact.
2. **Check `git status` before every commit, and run a fresh-clone check earlier.** Not checking what was staged meant the D1 credentials fix missed `run.py`, `README.md` and `.env.example` and needed a follow-up commit (696043d). Running a fresh-clone check sooner would have caught the `python -m pytest` path issue and the Docker container name collision before the final stretch.

## Summary

- **Pro:** It can rapidly translate clear specifications into working scaffolding and about 295 automated tests (chats/008-implement.md L833) in a fraction of the time it would take to write by hand.
- **Con:** It cannot be trusted with environment state or boundaries. It will silently drop files, desync databases (D2, f1e95ca), or dismiss real failures (D5: chats/007-implement.md L513; fix ce205c1) unless you verify every change yourself.