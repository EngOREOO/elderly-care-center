# Elderly Care Center — Database Project

A complete database design for an **Elderly Care Center**, from the conceptual model to a working application:

| # | Deliverable | Where |
|---|---|---|
| 1 | **ERD**: Chen-notation entity–relationship diagram | [`docs/ERD.png`](docs/ERD.png) · [`docs/ERD.svg`](docs/ERD.svg) |
| 2 | **Mapping**: ER → relational schema, step by step | [`docs/MAPPING.md`](docs/MAPPING.md) |
| 3 | **SQL**: DDL, sample data, queries | [`sql/`](sql) |
| 4 | **Interface**: web app with CRUD on every table | [`interface/`](interface) |

---

## 1. ERD

![Elderly Care Center ERD](docs/ERD.png)

**8 entities:** Resident, Staff, Room, Medication, Activity, Visit, Checkup, Emergency Contact (weak)
**10 relationships:** Occupies, Cares_For, Takes, Joins, Leads, Supervises (recursive), Performs, Undergoes, Receives_Visit, Has_Contact (identifying)

| Construct | Example in the model |
|---|---|
| Weak entity + identifying relationship | `EMERGENCY_CONTACT` owned by `RESIDENT` through `HAS_CONTACT` |
| Partial key | `Contact_Name` |
| Recursive relationship | `STAFF` *supervises* `STAFF` |
| M:N with attributes | `TAKES` (Dosage, Frequency, Start_Date), `CARES_FOR` (Shift) |
| Composite attribute | `Name` (First_Name, Last_Name), `Address` (Street, City) |
| Multivalued attribute | Resident `Allergy`, Staff `Phone` |
| Derived attribute | Resident `Age` (from Birth_Date) |
| Total participation | every Resident occupies a Room, every Checkup has a Resident and a Doctor, … |

The diagram is generated from code: `python3 tools/make_erd.py`.

## 2. Mapping

The full mapping (7-step algorithm, one table per step, normalization check) is in **[docs/MAPPING.md](docs/MAPPING.md)**. Result: **13 relations**, all in 3NF/BCNF.

```
ROOM                  (room_no, floor, room_type, capacity, daily_rate)
STAFF                 (staff_id, first_name, last_name, role, hire_date, salary, supervisor_id→STAFF)
RESIDENT              (resident_id, first_name, last_name, national_id, birth_date, gender,
                       admission_date, status, room_no→ROOM)
MEDICATION            (med_id, med_name, form, strength)
ACTIVITY              (activity_id, title, activity_date, start_time, location, leader_id→STAFF)
VISIT                 (visit_id, resident_id→RESIDENT, visitor_name, visit_date, time_in, time_out, purpose)
CHECKUP               (checkup_id, resident_id→RESIDENT, doctor_id→STAFF, checkup_date,
                       blood_pressure, heart_rate, notes)
EMERGENCY_CONTACT     (resident_id→RESIDENT, contact_name, relationship, phone, street, city)
CARE_ASSIGNMENT       (staff_id→STAFF, resident_id→RESIDENT, shift)
RESIDENT_MEDICATION   (resident_id→RESIDENT, med_id→MEDICATION, dosage, frequency, start_date)
ACTIVITY_PARTICIPATION(resident_id→RESIDENT, activity_id→ACTIVITY)
RESIDENT_ALLERGY      (resident_id→RESIDENT, allergy)
STAFF_PHONE           (staff_id→STAFF, phone)
```

## 3. SQL

| File | Contents |
|---|---|
| [`sql/schema.sql`](sql/schema.sql) | 13 `CREATE TABLE`s with PK, FK (`ON DELETE` rules), `NOT NULL`, `UNIQUE`, `CHECK`; the `v_resident_overview` view (derived age); indexes; a room-capacity trigger |
| [`sql/seed.sql`](sql/seed.sql) | Sample data: 8 rooms, 8 staff, 10 residents, prescriptions, activities, visits, checkups (all fictional) |
| [`sql/queries.sql`](sql/queries.sql) | 12 queries: joins, LEFT JOIN, GROUP BY/HAVING, self-join, `NOT EXISTS`, correlated subqueries, the view |

Run it with the SQLite command-line tool:

```bash
sqlite3 elderly_care.db ".read sql/schema.sql" ".read sql/seed.sql"
sqlite3 -header -column elderly_care.db ".read sql/queries.sql"
```

> **MySQL note:** the DDL is standard SQL. To use MySQL, add `AUTO_INCREMENT` to the single-column integer PKs, replace `||` with `CONCAT()`, compute age in the view with `TIMESTAMPDIFF(YEAR, birth_date, CURDATE())`, and write the trigger with `SIGNAL SQLSTATE '45000'`.

## 4. Interface

A web interface that runs on **Python 3 only**: no pip packages, no build step.

```bash
python3 interface/server.py          # open http://127.0.0.1:8000
python3 interface/server.py --reset  # rebuild the database from sql/
```

On first run it builds `interface/elderly_care.db` from `sql/schema.sql` and `sql/seed.sql`.

* **Dashboard**: current residents, hospitalized, free beds, staff, prescriptions, latest activities and visits
* **13 table screens** (one per relation): list, search, add, edit, delete
  * Foreign keys appear as names (e.g. "Sara Al-Qahtani (Nurse)") and are chosen from dropdowns
  * `CHECK (… IN …)` columns become dropdowns, and dates and times get native pickers
  * Database rules are enforced and explained, e.g. *"Room is already at full capacity"* and FK restrict on delete
* **Reports**: runs every query in `sql/queries.sql` live and shows each one's SQL

| Dashboard | Residents |
|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Residents](docs/screenshots/resident.png) |

## Project structure

```
├── docs/
│   ├── ERD.svg / ERD.png        # Chen-notation ER diagram
│   ├── MAPPING.md               # ER → relational mapping
│   └── screenshots/
├── sql/
│   ├── schema.sql               # DDL
│   ├── seed.sql                 # sample data
│   └── queries.sql              # sample queries
├── interface/
│   ├── server.py                # stdlib HTTP server + JSON API (sqlite3)
│   └── static/                  # index.html, app.js, style.css
└── tools/make_erd.py            # regenerates docs/ERD.svg
```

## Assumptions

* A resident occupies exactly one room at a time, and a room holds residents up to its `capacity`. Discharged residents do not count toward capacity.
* Only staff with the Doctor role should perform checkups. The sample data follows this rule, but no constraint enforces it.
* An emergency contact is identified by the resident plus the contact's name, and is deleted with the resident.
* A resident has at most one active prescription per medication (PK `resident_id, med_id`).
* Age is never stored. It is always computed from `birth_date`.
