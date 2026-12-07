"""
Shared pytest fixtures.

The suite runs against the real MySQL in compose.yaml, on its own schema,
soccer_booking_test, built from db/schema.sql with the database name replaced.
Each test starts from the four Fields and four rates with Bookings and Blocks
truncated. The development schema soccer_booking is never referenced.

Docker must be running (`docker compose up -d`).
"""

import pytest

from app import config, db

# The schema the tests own. Asserted below so a misconfigured TEST_DATABASE_URL
# cannot quietly point the suite at the demo database.
DEVELOPMENT_SCHEMA = "soccer_booking"
TEST_SCHEMA = "soccer_booking_test"


def _test_url():
    url = config.TEST_DATABASE_URL
    schema = config.parse_database_url(url)["database"]
    if schema != TEST_SCHEMA:
        pytest.exit(
            f"TEST_DATABASE_URL points at {schema!r}; tests require {TEST_SCHEMA!r}",
            returncode=1,
        )
    if schema == DEVELOPMENT_SCHEMA:
        pytest.exit("TEST_DATABASE_URL must not point at the development schema",
                    returncode=1)
    return url


@pytest.fixture(scope="session")
def test_url():
    return _test_url()


@pytest.fixture(scope="session")
def test_schema_name():
    return TEST_SCHEMA


@pytest.fixture(scope="session", autouse=True)
def test_schema(test_url):
    """Build soccer_booking_test from db/schema.sql once per session."""
    connection = db.connect(config.DATABASE_URL, database=False)
    try:
        db.apply_schema(connection, TEST_SCHEMA)
    finally:
        connection.close()


@pytest.fixture
def connection(test_url):
    """A connection to the test schema, closed after each test."""
    conn = db.connect(test_url)
    try:
        yield conn
    finally:
        conn.close()


@pytest.fixture(autouse=True)
def known_state(connection):
    """Truncate Bookings and Blocks, re-seed the four Fields and four rates."""
    db.execute(connection, "SET FOREIGN_KEY_CHECKS = 0")
    db.execute(connection, "TRUNCATE TABLE bookings")
    db.execute(connection, "TRUNCATE TABLE blocks")
    db.execute(connection, "TRUNCATE TABLE fields")
    db.execute(connection, "TRUNCATE TABLE rates")
    db.execute(connection, "SET FOREIGN_KEY_CHECKS = 1")

    db.execute(
        connection,
        "INSERT INTO fields (id, name, surface, active) VALUES "
        "(1, 'North Field', 'grass', 1), (2, 'South Field', 'grass', 1), "
        "(3, 'East Field', 'turf', 1), (4, 'West Field', 'turf', 1)",
    )
    db.execute(
        connection,
        "INSERT INTO rates (band, price) VALUES "
        "('discount', 40), ('low', 60), ('mid', 80), ('high', 100)",
    )
    yield
