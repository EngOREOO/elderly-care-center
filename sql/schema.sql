-- =====================================================================
--  Elderly Care Center — Database Schema (DDL)
--  Dialect : SQLite 3 (standard SQL; see README for MySQL notes)
--  Source  : derived from docs/MAPPING.md (ER -> relational mapping)
-- =====================================================================

PRAGMA foreign_keys = ON;

DROP VIEW  IF EXISTS v_resident_overview;
DROP TABLE IF EXISTS checkup;
DROP TABLE IF EXISTS visit;
DROP TABLE IF EXISTS activity_participation;
DROP TABLE IF EXISTS activity;
DROP TABLE IF EXISTS care_assignment;
DROP TABLE IF EXISTS resident_medication;
DROP TABLE IF EXISTS medication;
DROP TABLE IF EXISTS staff_phone;
DROP TABLE IF EXISTS emergency_contact;
DROP TABLE IF EXISTS resident_allergy;
DROP TABLE IF EXISTS resident;
DROP TABLE IF EXISTS staff;
DROP TABLE IF EXISTS room;

-- ---------------------------------------------------------------------
-- Step 1: strong entities
-- ---------------------------------------------------------------------

CREATE TABLE room (
    room_no      INTEGER      PRIMARY KEY,
    floor        INTEGER      NOT NULL CHECK (floor BETWEEN 0 AND 10),
    room_type    VARCHAR(20)  NOT NULL CHECK (room_type IN ('Single', 'Double', 'Medical')),
    capacity     INTEGER      NOT NULL CHECK (capacity BETWEEN 1 AND 4),
    daily_rate   DECIMAL(8,2) NOT NULL CHECK (daily_rate >= 0)
);

-- SUPERVISES (recursive 1:N) -> supervisor_id FK to staff itself
CREATE TABLE staff (
    staff_id      INTEGER       PRIMARY KEY,
    first_name    VARCHAR(40)   NOT NULL,
    last_name     VARCHAR(40)   NOT NULL,
    role          VARCHAR(20)   NOT NULL CHECK (role IN ('Doctor', 'Nurse', 'Caregiver', 'Therapist', 'Admin')),
    hire_date     DATE          NOT NULL,
    salary        DECIMAL(10,2) NOT NULL CHECK (salary > 0),
    supervisor_id INTEGER       REFERENCES staff(staff_id) ON DELETE SET NULL,
    CHECK (supervisor_id IS NULL OR supervisor_id <> staff_id)
);

-- OCCUPIES (N:1, total on resident side) -> room_no FK NOT NULL
-- Name (composite) -> first_name, last_name ; Age (derived) -> not stored
CREATE TABLE resident (
    resident_id    INTEGER     PRIMARY KEY,
    first_name     VARCHAR(40) NOT NULL,
    last_name      VARCHAR(40) NOT NULL,
    national_id    VARCHAR(20) NOT NULL UNIQUE,
    birth_date     DATE        NOT NULL,
    gender         CHAR(1)     NOT NULL CHECK (gender IN ('M', 'F')),
    admission_date DATE        NOT NULL,
    status         VARCHAR(20) NOT NULL DEFAULT 'Active'
                               CHECK (status IN ('Active', 'Hospitalized', 'Discharged')),
    room_no        INTEGER     NOT NULL REFERENCES room(room_no) ON DELETE RESTRICT,
    CHECK (admission_date >= birth_date)
);

CREATE TABLE medication (
    med_id    INTEGER     PRIMARY KEY,
    med_name  VARCHAR(60) NOT NULL UNIQUE,
    form      VARCHAR(20) NOT NULL CHECK (form IN ('Tablet', 'Capsule', 'Syrup', 'Injection', 'Inhaler', 'Drops')),
    strength  VARCHAR(20) NOT NULL
);

-- LEADS (1:N, total on activity side) -> leader_id FK NOT NULL
CREATE TABLE activity (
    activity_id   INTEGER     PRIMARY KEY,
    title         VARCHAR(60) NOT NULL,
    activity_date DATE        NOT NULL,
    start_time    TIME        NOT NULL,
    location      VARCHAR(40) NOT NULL,
    leader_id     INTEGER     NOT NULL REFERENCES staff(staff_id) ON DELETE RESTRICT
);

-- RECEIVES_VISIT (1:N) -> resident_id FK
CREATE TABLE visit (
    visit_id     INTEGER     PRIMARY KEY,
    resident_id  INTEGER     NOT NULL REFERENCES resident(resident_id) ON DELETE CASCADE,
    visitor_name VARCHAR(60) NOT NULL,
    visit_date   DATE        NOT NULL,
    time_in      TIME        NOT NULL,
    time_out     TIME,
    purpose      VARCHAR(60),
    CHECK (time_out IS NULL OR time_out > time_in)
);

-- UNDERGOES (1:N) + PERFORMS (1:N) -> resident_id FK, doctor_id FK
CREATE TABLE checkup (
    checkup_id     INTEGER      PRIMARY KEY,
    resident_id    INTEGER      NOT NULL REFERENCES resident(resident_id) ON DELETE CASCADE,
    doctor_id      INTEGER      NOT NULL REFERENCES staff(staff_id) ON DELETE RESTRICT,
    checkup_date   DATE         NOT NULL,
    blood_pressure VARCHAR(7)   NOT NULL,   -- e.g. 120/80
    heart_rate     INTEGER      NOT NULL CHECK (heart_rate BETWEEN 20 AND 250),
    notes          VARCHAR(255)
);

-- ---------------------------------------------------------------------
-- Step 2: weak entity  (PK = owner PK + partial key)
-- ---------------------------------------------------------------------

-- HAS_CONTACT (identifying) ; Address (composite) -> street, city
CREATE TABLE emergency_contact (
    resident_id  INTEGER     NOT NULL REFERENCES resident(resident_id) ON DELETE CASCADE,
    contact_name VARCHAR(60) NOT NULL,
    relationship VARCHAR(20) NOT NULL,
    phone        VARCHAR(20) NOT NULL,
    street       VARCHAR(80),
    city         VARCHAR(40),
    PRIMARY KEY (resident_id, contact_name)
);

-- ---------------------------------------------------------------------
-- Step 3: M:N relationships  (PK = both FKs, relationship attrs moved in)
-- ---------------------------------------------------------------------

CREATE TABLE resident_medication (
    resident_id INTEGER     NOT NULL REFERENCES resident(resident_id) ON DELETE CASCADE,
    med_id      INTEGER     NOT NULL REFERENCES medication(med_id)    ON DELETE RESTRICT,
    dosage      VARCHAR(30) NOT NULL,
    frequency   VARCHAR(30) NOT NULL,
    start_date  DATE        NOT NULL,
    PRIMARY KEY (resident_id, med_id)
);

CREATE TABLE care_assignment (
    staff_id    INTEGER     NOT NULL REFERENCES staff(staff_id)       ON DELETE CASCADE,
    resident_id INTEGER     NOT NULL REFERENCES resident(resident_id) ON DELETE CASCADE,
    shift       VARCHAR(10) NOT NULL CHECK (shift IN ('Morning', 'Evening', 'Night')),
    PRIMARY KEY (staff_id, resident_id)
);

CREATE TABLE activity_participation (
    resident_id INTEGER NOT NULL REFERENCES resident(resident_id) ON DELETE CASCADE,
    activity_id INTEGER NOT NULL REFERENCES activity(activity_id) ON DELETE CASCADE,
    PRIMARY KEY (resident_id, activity_id)
);

-- ---------------------------------------------------------------------
-- Step 4: multivalued attributes  (PK = owner PK + the value)
-- ---------------------------------------------------------------------

CREATE TABLE resident_allergy (
    resident_id INTEGER     NOT NULL REFERENCES resident(resident_id) ON DELETE CASCADE,
    allergy     VARCHAR(40) NOT NULL,
    PRIMARY KEY (resident_id, allergy)
);

CREATE TABLE staff_phone (
    staff_id INTEGER     NOT NULL REFERENCES staff(staff_id) ON DELETE CASCADE,
    phone    VARCHAR(20) NOT NULL,
    PRIMARY KEY (staff_id, phone)
);

-- ---------------------------------------------------------------------
-- Derived attribute: Age is computed, never stored
-- ---------------------------------------------------------------------

CREATE VIEW v_resident_overview AS
SELECT r.resident_id,
       r.first_name || ' ' || r.last_name                         AS full_name,
       CAST((julianday('now') - julianday(r.birth_date)) / 365.25 AS INTEGER) AS age,
       r.gender,
       r.status,
       r.room_no,
       rm.room_type
FROM resident r
JOIN room rm ON rm.room_no = r.room_no;

CREATE INDEX idx_resident_room   ON resident(room_no);
CREATE INDEX idx_visit_resident  ON visit(resident_id);
CREATE INDEX idx_checkup_res     ON checkup(resident_id);
CREATE INDEX idx_activity_leader ON activity(leader_id);

-- ---------------------------------------------------------------------
-- Business rule: a room may not hold more residents than its capacity
-- ---------------------------------------------------------------------

CREATE TRIGGER trg_room_capacity_insert
BEFORE INSERT ON resident
WHEN (SELECT COUNT(*) FROM resident WHERE room_no = NEW.room_no AND status <> 'Discharged')
     >= (SELECT capacity FROM room WHERE room_no = NEW.room_no)
BEGIN
    SELECT RAISE(ABORT, 'Room is already at full capacity');
END;

CREATE TRIGGER trg_room_capacity_update
BEFORE UPDATE OF room_no ON resident
WHEN NEW.room_no <> OLD.room_no
 AND (SELECT COUNT(*) FROM resident WHERE room_no = NEW.room_no AND status <> 'Discharged')
     >= (SELECT capacity FROM room WHERE room_no = NEW.room_no)
BEGIN
    SELECT RAISE(ABORT, 'Room is already at full capacity');
END;
