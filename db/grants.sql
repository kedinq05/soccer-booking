-- Soccer field booking — MySQL initialisation grants
--
-- Runs once, after schema.sql and seed.sql, on a fresh volume. MySQL creates
-- the app user (park) with rights on soccer_booking only; the pytest harness
-- also builds and resets soccer_booking_test, so the same user needs rights
-- there. The two schemas stay separate; this only adds privileges.

CREATE DATABASE IF NOT EXISTS soccer_booking_test
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

GRANT ALL PRIVILEGES ON soccer_booking.*      TO 'park'@'%';
GRANT ALL PRIVILEGES ON soccer_booking_test.* TO 'park'@'%';
FLUSH PRIVILEGES;
