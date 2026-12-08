-- =====================================================================
--  Elderly Care Center — Sample Queries
--  Run after schema.sql + seed.sql
-- =====================================================================

-- Q1. Active residents with their computed age and room (uses the view)
SELECT resident_id, full_name, age, room_no, room_type
FROM v_resident_overview
WHERE status = 'Active'
ORDER BY age DESC;

-- Q2. Room occupancy: occupied beds vs. capacity (LEFT JOIN + GROUP BY)
SELECT rm.room_no, rm.room_type, rm.capacity,
       COUNT(r.resident_id)                AS occupied,
       rm.capacity - COUNT(r.resident_id)  AS free_beds
FROM room rm
LEFT JOIN resident r ON r.room_no = rm.room_no AND r.status <> 'Discharged'
GROUP BY rm.room_no, rm.room_type, rm.capacity
ORDER BY rm.room_no;

-- Q3. Current medication list per resident (M:N join)
SELECT r.first_name || ' ' || r.last_name AS resident,
       m.med_name, m.strength, rmd.dosage, rmd.frequency
FROM resident_medication rmd
JOIN resident   r ON r.resident_id = rmd.resident_id
JOIN medication m ON m.med_id      = rmd.med_id
ORDER BY resident, m.med_name;

-- Q4. Residents taking a drug they could be allergic to? (safety check)
--     Example: anyone allergic to Penicillin who has any active prescription
SELECT DISTINCT r.resident_id, r.first_name, r.last_name, a.allergy
FROM resident r
JOIN resident_allergy    a   ON a.resident_id   = r.resident_id
JOIN resident_medication rmd ON rmd.resident_id = r.resident_id
WHERE a.allergy = 'Penicillin';

-- Q5. Staff with their supervisor (recursive self-join)
SELECT s.staff_id,
       s.first_name || ' ' || s.last_name   AS staff,
       s.role,
       sup.first_name || ' ' || sup.last_name AS supervisor
FROM staff s
LEFT JOIN staff sup ON sup.staff_id = s.supervisor_id
ORDER BY s.staff_id;

-- Q6. Workload: number of residents each caregiver/nurse looks after
SELECT s.first_name || ' ' || s.last_name AS staff, s.role,
       COUNT(ca.resident_id) AS residents_cared_for
FROM staff s
JOIN care_assignment ca ON ca.staff_id = s.staff_id
GROUP BY s.staff_id
HAVING COUNT(ca.resident_id) >= 3
ORDER BY residents_cared_for DESC;

-- Q7. Most popular activities (aggregate over M:N)
SELECT a.title, a.activity_date, COUNT(p.resident_id) AS participants
FROM activity a
LEFT JOIN activity_participation p ON p.activity_id = a.activity_id
GROUP BY a.activity_id
ORDER BY participants DESC;

-- Q8. Residents who never received a visit (NOT EXISTS subquery)
SELECT r.resident_id, r.first_name, r.last_name
FROM resident r
WHERE r.status <> 'Discharged'
  AND NOT EXISTS (SELECT 1 FROM visit v WHERE v.resident_id = r.resident_id);

-- Q9. Latest checkup of every resident (correlated subquery)
SELECT r.first_name || ' ' || r.last_name AS resident,
       c.checkup_date, c.blood_pressure, c.heart_rate,
       d.first_name || ' ' || d.last_name AS doctor
FROM checkup c
JOIN resident r ON r.resident_id = c.resident_id
JOIN staff    d ON d.staff_id    = c.doctor_id
WHERE c.checkup_date = (SELECT MAX(c2.checkup_date)
                        FROM checkup c2
                        WHERE c2.resident_id = c.resident_id);

-- Q10. Monthly accommodation cost per active resident (rate x 30)
SELECT r.first_name || ' ' || r.last_name AS resident,
       rm.room_type, rm.daily_rate, rm.daily_rate * 30 AS monthly_cost
FROM resident r
JOIN room rm ON rm.room_no = r.room_no
WHERE r.status = 'Active'
ORDER BY monthly_cost DESC;

-- Q11. Emergency contacts for hospitalized residents
SELECT r.first_name || ' ' || r.last_name AS resident,
       ec.contact_name, ec.relationship, ec.phone
FROM resident r
JOIN emergency_contact ec ON ec.resident_id = r.resident_id
WHERE r.status = 'Hospitalized';

-- Q12. Staff earning more than the average salary of their role
SELECT s.first_name || ' ' || s.last_name AS staff, s.role, s.salary
FROM staff s
WHERE s.salary > (SELECT AVG(s2.salary) FROM staff s2 WHERE s2.role = s.role);
