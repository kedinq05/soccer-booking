-- Soccer field booking — seed data
--
-- Loaded after db/schema.sql. Demonstration Bookings and Blocks use dates
-- relative to the load date, so the demo never goes stale.

USE soccer_booking;

INSERT INTO fields (name, surface, active) VALUES
    ('North Field', 'grass', 1),
    ('South Field', 'grass', 1),
    ('East Field',  'turf',  1),
    ('West Field',  'turf',  1);

INSERT INTO rates (band, price) VALUES
    ('discount', 40),
    ('low',      60),
    ('mid',      80),
    ('high',    100);

-- Demonstration Bookings. Yesterday through 14 days ahead. Prices are copied
-- from the rate table so a seeded row always matches its band.
INSERT INTO bookings
    (field_id, booking_date, slot_start_hour, guest_name, guest_phone,
     guest_email, guest_notes, price, confirmation_code, access_token, status)
VALUES
    (1, CURRENT_DATE + INTERVAL -1 DAY, 18, 'Ana Ruiz',     '555-010-2201',
     'ana.ruiz@example.com', NULL, (SELECT price FROM rates WHERE band = 'high'),
     '482913', REPLACE(UUID(), '-', ''), 'confirmed'),
    (1, CURRENT_DATE + INTERVAL  1 DAY, 18, 'Bo Liang',     '555-010-2202',
     NULL, 'Bringing a cone for warm-up', (SELECT price FROM rates WHERE band = 'high'),
     '571024', REPLACE(UUID(), '-', ''), 'confirmed'),
    (2, CURRENT_DATE + INTERVAL  1 DAY, 20, 'Cara Doyle',   '555-010-2203',
     NULL, NULL, (SELECT price FROM rates WHERE band = 'high'),
     '639175', REPLACE(UUID(), '-', ''), 'confirmed'),
    (3, CURRENT_DATE + INTERVAL  2 DAY, 10, 'Dmitri Sokolov', '555-010-2204',
     'dmitri@example.com', NULL, (SELECT price FROM rates WHERE band = 'mid'),
     '708246', REPLACE(UUID(), '-', ''), 'confirmed'),
    (4, CURRENT_DATE + INTERVAL  3 DAY, 12, 'Esi Mensah',   '555-010-2205',
     NULL, NULL, (SELECT price FROM rates WHERE band = 'mid'),
     '817359', REPLACE(UUID(), '-', ''), 'confirmed'),
    (1, CURRENT_DATE + INTERVAL  4 DAY, 16, 'Farid Haddad', '555-010-2206',
     NULL, 'Birthday match', (SELECT price FROM rates WHERE band = 'mid'),
     '926480', REPLACE(UUID(), '-', ''), 'confirmed'),
    (2, CURRENT_DATE + INTERVAL  5 DAY,  8, 'Greta Novak',  '555-010-2207',
     NULL, NULL, (SELECT price FROM rates WHERE band = 'low'),
     '135791', REPLACE(UUID(), '-', ''), 'confirmed'),
    (3, CURRENT_DATE + INTERVAL  7 DAY, 14, 'Hugo Ferreira','555-010-2208',
     NULL, NULL, (SELECT price FROM rates WHERE band = 'mid'),
     '246802', REPLACE(UUID(), '-', ''), 'confirmed'),
    (4, CURRENT_DATE + INTERVAL 10 DAY, 18, 'Ines Costa',   '555-010-2209',
     NULL, NULL, (SELECT price FROM rates WHERE band = 'high'),
     '357913', REPLACE(UUID(), '-', ''), 'confirmed'),
    (1, CURRENT_DATE + INTERVAL 14 DAY, 20, 'Jonas Reed',   '555-010-2210',
     'jonas@example.com', NULL, (SELECT price FROM rates WHERE band = 'high'),
     '468024', REPLACE(UUID(), '-', ''), 'confirmed'),
    -- A Cancellation, so the demo shows a released Slot.
    (2, CURRENT_DATE + INTERVAL  2 DAY, 18, 'Kim Patel',    '555-010-2211',
     NULL, NULL, (SELECT price FROM rates WHERE band = 'high'),
     '579135', REPLACE(UUID(), '-', ''), 'cancelled');

UPDATE bookings
   SET cancellation_reason = 'Guest called to cancel',
       cancelled_at = CURRENT_TIMESTAMP
 WHERE confirmation_code = '579135';

-- Demonstration Blocks, shown as unavailable rather than taken.
INSERT INTO blocks (field_id, block_date, slot_start_hour, note) VALUES
    (4, CURRENT_DATE + INTERVAL 0 DAY, 12, 'Resurfacing'),
    (4, CURRENT_DATE + INTERVAL 1 DAY,  8, 'Resurfacing'),
    (4, CURRENT_DATE + INTERVAL 1 DAY, 10, 'Resurfacing'),
    (2, CURRENT_DATE + INTERVAL 6 DAY, 16, 'School tournament');
