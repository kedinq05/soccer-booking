-- Soccer field booking — schema
--
-- This file is the single source of truth for the database. It drops and
-- recreates the database and its four tables, so re-running it always ends in
-- the same state. The test harness applies the same file with the database
-- name replaced by soccer_booking_test.
--
-- Run as the MySQL root or park user:
--   mysql -u park -p < db/schema.sql

DROP DATABASE IF EXISTS soccer_booking;
CREATE DATABASE soccer_booking
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;
USE soccer_booking;

-- Four playable pitches at the Park.
CREATE TABLE fields (
    id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
    name        VARCHAR(80)  NOT NULL,
    surface     VARCHAR(40)  NOT NULL,
    active      TINYINT(1)   NOT NULL DEFAULT 1,
    PRIMARY KEY (id),
    UNIQUE KEY uq_fields_name (name)
) ENGINE = InnoDB;

-- One row per Rate band, park-wide. Prices are per two-hour Slot.
CREATE TABLE rates (
    band        VARCHAR(10)  NOT NULL,
    price       INT UNSIGNED NOT NULL,
    PRIMARY KEY (band)
) ENGINE = InnoDB;

-- A Guest's claim on one Field for one Slot on one date.
-- The stored generated column is 1 for a confirmed Booking and NULL for a
-- cancelled one; MySQL treats NULLs as distinct, so the unique key allows any
-- number of cancelled Bookings in a Slot but at most one confirmed one.
CREATE TABLE bookings (
    id                      INT UNSIGNED NOT NULL AUTO_INCREMENT,
    field_id                INT UNSIGNED NOT NULL,
    booking_date            DATE         NOT NULL,
    slot_start_hour         TINYINT UNSIGNED NOT NULL,
    guest_name              VARCHAR(120) NOT NULL,
    guest_phone             VARCHAR(32)  NOT NULL,
    guest_email             VARCHAR(254) NULL,
    guest_notes             VARCHAR(500) NULL,
    price                   INT UNSIGNED NOT NULL,
    confirmation_code       CHAR(6)      NOT NULL,
    access_token            CHAR(32)     NOT NULL,
    status                  ENUM('confirmed', 'cancelled') NOT NULL DEFAULT 'confirmed',
    cancellation_reason     VARCHAR(255) NULL,
    cancelled_at            DATETIME     NULL,
    created_at              TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    confirmed_slot          TINYINT UNSIGNED
        GENERATED ALWAYS AS (IF(status = 'confirmed', 1, NULL)) STORED,
    PRIMARY KEY (id),
    UNIQUE KEY uq_bookings_confirmation_code (confirmation_code),
    UNIQUE KEY uq_bookings_access_token (access_token),
    UNIQUE KEY uq_bookings_slot (field_id, booking_date, slot_start_hour, confirmed_slot),
    KEY ix_bookings_date (booking_date),
    KEY ix_bookings_phone (guest_phone),
    CONSTRAINT ck_bookings_confirmation_code
        CHECK (confirmation_code REGEXP '^[0-9]{6}$'),
    CONSTRAINT fk_bookings_field
        FOREIGN KEY (field_id) REFERENCES fields (id) ON DELETE RESTRICT
) ENGINE = InnoDB;

-- One row per rejected Admin sign-in, so a run of guesses is visible to the
-- next Admin who signs in. Nothing here records the password that was tried.
CREATE TABLE admin_login_attempts (
    id            INT UNSIGNED NOT NULL AUTO_INCREMENT,
    attempted_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY ix_admin_login_attempts_time (attempted_at)
) ENGINE = InnoDB;

-- An Admin's decision that one Slot on one date on one Field is unavailable.
CREATE TABLE blocks (
    id               INT UNSIGNED NOT NULL AUTO_INCREMENT,
    field_id         INT UNSIGNED NOT NULL,
    block_date       DATE         NOT NULL,
    slot_start_hour  TINYINT UNSIGNED NOT NULL,
    note             VARCHAR(255) NULL,
    created_at       TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_blocks_slot (field_id, block_date, slot_start_hour),
    KEY ix_blocks_date (block_date),
    CONSTRAINT fk_blocks_field
        FOREIGN KEY (field_id) REFERENCES fields (id) ON DELETE RESTRICT
) ENGINE = InnoDB;
