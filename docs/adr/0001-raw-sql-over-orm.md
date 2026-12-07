# Raw SQL over an ORM

The project requires `db/schema.sql` and `db/seed.sql` as deliverables, and the template's README documents a SQLAlchemy/Flask-Migrate path. We chose the SQL files as the single source of truth and access MySQL through `pymysql` with per-table query helpers, so schema changes are made once, in a file that is graded and readable. The cost is hand-written SQL and no ORM conveniences; the alternative would let the ORM models and the `.sql` files drift apart, with no reliable way to tell which one the running database actually matches.

`flask_migrate` remains in `requirements.txt` from the template but is unused.
