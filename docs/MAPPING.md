# ER → Relational Mapping

This document maps the ER diagram ([ERD.svg](ERD.svg)) to a relational schema using the standard 7-step mapping algorithm (Elmasri & Navathe).

**Notation:** <u>underlined</u> = primary key · *italic* = foreign key (→ referenced table)

---

## Step 1 — Regular (strong) entity types

Each strong entity becomes a table. Simple attributes become columns. A composite attribute is flattened into its components. A derived attribute is **not stored**, and multivalued attributes are handled in Step 6.

| Entity | Relation |
|---|---|
| ROOM | **ROOM**(<u>room_no</u>, floor, room_type, capacity, daily_rate) |
| STAFF | **STAFF**(<u>staff_id</u>, first_name, last_name, role, hire_date, salary) |
| RESIDENT | **RESIDENT**(<u>resident_id</u>, first_name, last_name, national_id, birth_date, gender, admission_date, status) |
| MEDICATION | **MEDICATION**(<u>med_id</u>, med_name, form, strength) |
| ACTIVITY | **ACTIVITY**(<u>activity_id</u>, title, activity_date, start_time, location) |
| VISIT | **VISIT**(<u>visit_id</u>, visitor_name, visit_date, time_in, time_out, purpose) |
| CHECKUP | **CHECKUP**(<u>checkup_id</u>, checkup_date, blood_pressure, heart_rate, notes) |

* `Name` (composite) on STAFF and RESIDENT → `first_name`, `last_name`.
* `Age` (derived) is not stored. It is computed from `birth_date` in the view `v_resident_overview`.
* `national_id` is a candidate key → `UNIQUE`.

## Step 2 — Weak entity types

A weak entity becomes a table whose PK = **owner's PK + partial key**.

| Weak entity | Owner | Relation |
|---|---|---|
| EMERGENCY_CONTACT | RESIDENT (via identifying rel. HAS_CONTACT) | **EMERGENCY_CONTACT**(<u>*resident_id*</u>, <u>contact_name</u>, relationship, phone, street, city) |

* `Address` (composite) → `street`, `city`.
* `resident_id` → RESIDENT, `ON DELETE CASCADE` (a contact cannot exist without its resident).

## Step 3 — Binary 1:1 relationship types

None in this model.

## Step 4 — Binary 1:N relationship types

Add the PK of the **1-side** as a foreign key in the **N-side** table.

| Relationship | 1-side | N-side | Change |
|---|---|---|---|
| OCCUPIES | ROOM | RESIDENT (total) | RESIDENT + *room_no* → ROOM, `NOT NULL` |
| SUPERVISES (recursive) | STAFF (supervisor) | STAFF (supervisee) | STAFF + *supervisor_id* → STAFF, nullable |
| LEADS | STAFF | ACTIVITY (total) | ACTIVITY + *leader_id* → STAFF, `NOT NULL` |
| RECEIVES_VISIT | RESIDENT | VISIT (total) | VISIT + *resident_id* → RESIDENT, `NOT NULL` |
| UNDERGOES | RESIDENT | CHECKUP (total) | CHECKUP + *resident_id* → RESIDENT, `NOT NULL` |
| PERFORMS | STAFF (doctor) | CHECKUP (total) | CHECKUP + *doctor_id* → STAFF, `NOT NULL` |

Total participation on the N-side → the FK is `NOT NULL`.

## Step 5 — Binary M:N relationship types

Each M:N relationship becomes a new table. Its PK = **both FKs**, and the relationship's own attributes move into it.

| Relationship | Relation |
|---|---|
| CARES_FOR (Staff M : N Resident) | **CARE_ASSIGNMENT**(<u>*staff_id*</u>, <u>*resident_id*</u>, shift) |
| TAKES (Resident M : N Medication) | **RESIDENT_MEDICATION**(<u>*resident_id*</u>, <u>*med_id*</u>, dosage, frequency, start_date) |
| JOINS (Resident M : N Activity) | **ACTIVITY_PARTICIPATION**(<u>*resident_id*</u>, <u>*activity_id*</u>) |

## Step 6 — Multivalued attributes

Each multivalued attribute becomes a new table. Its PK = **owner's PK + the attribute**.

| Attribute | Relation |
|---|---|
| RESIDENT.Allergy | **RESIDENT_ALLERGY**(<u>*resident_id*</u>, <u>allergy</u>) |
| STAFF.Phone | **STAFF_PHONE**(<u>*staff_id*</u>, <u>phone</u>) |

## Step 7 — N-ary relationship types

None in this model (all relationships are binary).

---

## Final relational schema (13 tables)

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

## Referential-integrity diagram

```mermaid
erDiagram
    ROOM ||--o{ RESIDENT : occupies
    STAFF |o--o{ STAFF : supervises
    RESIDENT ||--o{ EMERGENCY_CONTACT : has
    RESIDENT ||--o{ RESIDENT_ALLERGY : has
    STAFF ||--o{ STAFF_PHONE : has
    STAFF ||--o{ CARE_ASSIGNMENT : assigned
    RESIDENT ||--o{ CARE_ASSIGNMENT : receives
    RESIDENT ||--o{ RESIDENT_MEDICATION : takes
    MEDICATION ||--o{ RESIDENT_MEDICATION : prescribed
    STAFF ||--o{ ACTIVITY : leads
    RESIDENT ||--o{ ACTIVITY_PARTICIPATION : joins
    ACTIVITY ||--o{ ACTIVITY_PARTICIPATION : includes
    RESIDENT ||--o{ VISIT : receives
    RESIDENT ||--o{ CHECKUP : undergoes
    STAFF ||--o{ CHECKUP : performs
```

## Normalization check

All 13 relations are in **3NF / BCNF**:

* Every attribute is atomic. Composite attributes were flattened, and multivalued attributes were moved to their own tables (**1NF**).
* Tables with composite keys (`EMERGENCY_CONTACT`, `CARE_ASSIGNMENT`, `RESIDENT_MEDICATION`, …) have no attribute that depends on only part of the key (**2NF**).
* No non-key attribute depends on another non-key attribute (**3NF**). For example, a room's `daily_rate` lives in ROOM rather than in RESIDENT, and `age` is not stored because it depends on `birth_date`.
