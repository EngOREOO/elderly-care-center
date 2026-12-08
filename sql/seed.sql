-- =====================================================================
--  Elderly Care Center — Sample Data (DML)
--  Run after schema.sql. All people below are fictional.
-- =====================================================================

PRAGMA foreign_keys = ON;

INSERT INTO room (room_no, floor, room_type, capacity, daily_rate) VALUES
 (101, 1, 'Single',  1, 350.00),
 (102, 1, 'Single',  1, 350.00),
 (103, 1, 'Double',  2, 250.00),
 (104, 1, 'Double',  2, 250.00),
 (201, 2, 'Medical', 1, 600.00),
 (202, 2, 'Medical', 1, 600.00),
 (203, 2, 'Double',  2, 250.00),
 (204, 2, 'Single',  1, 350.00);

-- Supervisors first (recursive FK)
INSERT INTO staff (staff_id, first_name, last_name, role, hire_date, salary, supervisor_id) VALUES
 (1, 'Khalid',  'Al-Harbi',   'Admin',     '2015-03-01', 18000.00, NULL),
 (2, 'Mona',    'Saleh',      'Doctor',    '2016-06-15', 22000.00, 1),
 (3, 'Omar',    'Farouk',     'Doctor',    '2019-01-10', 19500.00, 2),
 (4, 'Sara',    'Al-Qahtani', 'Nurse',     '2018-09-01',  9500.00, 2),
 (5, 'Layla',   'Hassan',     'Nurse',     '2020-02-20',  9000.00, 4),
 (6, 'Yousef',  'Nasser',     'Caregiver', '2021-05-05',  6000.00, 4),
 (7, 'Huda',    'Mahmoud',    'Caregiver', '2022-11-12',  5800.00, 4),
 (8, 'Tariq',   'Ibrahim',    'Therapist', '2019-07-07', 11000.00, 1);

INSERT INTO staff_phone (staff_id, phone) VALUES
 (1, '0501110001'), (1, '0111234567'),
 (2, '0502220002'),
 (3, '0503330003'),
 (4, '0504440004'), (4, '0554440004'),
 (5, '0505550005'),
 (6, '0506660006'),
 (7, '0507770007'),
 (8, '0508880008');

INSERT INTO resident (resident_id, first_name, last_name, national_id, birth_date, gender, admission_date, status, room_no) VALUES
 (1,  'Abdullah', 'Al-Otaibi',  '1012345678', '1941-04-12', 'M', '2021-01-15', 'Active',       101),
 (2,  'Fatimah',  'Al-Zahrani', '1023456789', '1945-08-30', 'F', '2021-06-01', 'Active',       102),
 (3,  'Ahmed',    'Kamal',      '1034567890', '1938-12-05', 'M', '2020-03-20', 'Active',       103),
 (4,  'Mohammed', 'Rashid',     '1045678901', '1943-02-17', 'M', '2022-09-10', 'Active',       103),
 (5,  'Aisha',    'Bakr',       '1056789012', '1947-07-22', 'F', '2023-02-01', 'Active',       104),
 (6,  'Zainab',   'Al-Shehri',  '1067890123', '1936-11-03', 'F', '2019-10-11', 'Hospitalized', 201),
 (7,  'Hassan',   'Youssef',    '1078901234', '1940-05-09', 'M', '2024-04-04', 'Active',       202),
 (8,  'Nora',     'Al-Dossary', '1089012345', '1949-01-28', 'F', '2024-08-18', 'Active',       203),
 (9,  'Ibrahim',  'Saeed',      '1090123456', '1944-09-14', 'M', '2018-05-05', 'Discharged',   204),
 (10, 'Maryam',   'Fahad',      '1101234567', '1946-03-03', 'F', '2025-01-20', 'Active',       204);

INSERT INTO resident_allergy (resident_id, allergy) VALUES
 (1, 'Penicillin'), (1, 'Peanuts'),
 (3, 'Aspirin'),
 (5, 'Latex'),
 (6, 'Sulfa drugs'), (6, 'Shellfish'),
 (8, 'Lactose');

INSERT INTO emergency_contact (resident_id, contact_name, relationship, phone, street, city) VALUES
 (1,  'Faisal Al-Otaibi',  'Son',      '0551000001', 'King Fahd Rd 12',  'Riyadh'),
 (1,  'Reem Al-Otaibi',    'Daughter', '0551000002', 'Olaya St 40',      'Riyadh'),
 (2,  'Sami Al-Zahrani',   'Son',      '0552000001', 'Tahlia St 7',      'Jeddah'),
 (3,  'Hala Kamal',        'Daughter', '0553000001', 'Prince Sultan 3',  'Riyadh'),
 (4,  'Adel Rashid',       'Brother',  '0554000001', NULL,               'Dammam'),
 (5,  'Lina Bakr',         'Niece',    '0555000001', 'Corniche Rd 88',   'Khobar'),
 (6,  'Majed Al-Shehri',   'Son',      '0556000001', 'Al-Nahda 15',      'Abha'),
 (7,  'Yara Youssef',      'Daughter', '0557000001', 'Makkah Rd 21',     'Riyadh'),
 (8,  'Bandar Al-Dossary', 'Son',      '0558000001', 'Al-Malqa 9',       'Riyadh'),
 (10, 'Huda Fahad',        'Sister',   '0550000010', 'Al-Rawdah 5',      'Jeddah');

INSERT INTO medication (med_id, med_name, form, strength) VALUES
 (1, 'Metformin',     'Tablet',    '500 mg'),
 (2, 'Amlodipine',    'Tablet',    '5 mg'),
 (3, 'Atorvastatin',  'Tablet',    '20 mg'),
 (4, 'Insulin Glargine', 'Injection', '100 U/mL'),
 (5, 'Salbutamol',    'Inhaler',   '100 mcg'),
 (6, 'Donepezil',     'Tablet',    '10 mg'),
 (7, 'Vitamin D3',    'Capsule',   '1000 IU'),
 (8, 'Lactulose',     'Syrup',     '10 g/15 mL');

INSERT INTO resident_medication (resident_id, med_id, dosage, frequency, start_date) VALUES
 (1, 1, '1 tablet',  'Twice daily',     '2021-01-20'),
 (1, 2, '1 tablet',  'Once daily',      '2021-01-20'),
 (2, 3, '1 tablet',  'At night',        '2021-06-05'),
 (3, 6, '1 tablet',  'At night',        '2020-04-01'),
 (3, 7, '1 capsule', 'Once daily',      '2020-04-01'),
 (4, 2, '1 tablet',  'Once daily',      '2022-09-12'),
 (5, 5, '2 puffs',   'As needed',       '2023-02-03'),
 (6, 4, '10 units',  'Once daily',      '2019-10-15'),
 (6, 1, '1 tablet',  'Twice daily',     '2019-10-15'),
 (7, 3, '1 tablet',  'At night',        '2024-04-06'),
 (8, 8, '15 mL',     'Once daily',      '2024-08-20'),
 (10, 7, '1 capsule', 'Once daily',     '2025-01-22');

INSERT INTO care_assignment (staff_id, resident_id, shift) VALUES
 (4, 1, 'Morning'), (4, 2, 'Morning'), (4, 3, 'Morning'),
 (5, 4, 'Evening'), (5, 5, 'Evening'), (5, 6, 'Evening'),
 (6, 1, 'Night'),   (6, 3, 'Night'),   (6, 7, 'Morning'),
 (7, 8, 'Morning'), (7, 10, 'Evening'), (7, 6, 'Night');

INSERT INTO activity (activity_id, title, activity_date, start_time, location, leader_id) VALUES
 (1, 'Morning Stretching',   '2026-12-01', '08:30', 'Garden',       8),
 (2, 'Memory Games',         '2026-12-02', '10:00', 'Activity Hall', 8),
 (3, 'Quran Circle',         '2026-12-03', '16:00', 'Prayer Room',  6),
 (4, 'Art Therapy',          '2026-12-05', '11:00', 'Activity Hall', 7),
 (5, 'Blood Pressure Talk',  '2026-12-08', '17:00', 'Lounge',       2);

INSERT INTO activity_participation (resident_id, activity_id) VALUES
 (1, 1), (2, 1), (3, 1), (5, 1), (8, 1),
 (3, 2), (4, 2), (7, 2),
 (1, 3), (4, 3), (7, 3), (10, 3),
 (2, 4), (5, 4), (8, 4), (10, 4),
 (1, 5), (4, 5), (7, 5);

INSERT INTO visit (visit_id, resident_id, visitor_name, visit_date, time_in, time_out, purpose) VALUES
 (1, 1, 'Faisal Al-Otaibi',  '2026-11-28', '17:00', '18:30', 'Family visit'),
 (2, 2, 'Sami Al-Zahrani',   '2026-11-29', '16:15', '17:00', 'Family visit'),
 (3, 6, 'Majed Al-Shehri',   '2026-11-30', '10:00', '11:00', 'Hospital follow-up'),
 (4, 1, 'Reem Al-Otaibi',    '2026-12-02', '18:00', '19:15', 'Family visit'),
 (5, 8, 'Bandar Al-Dossary', '2026-12-04', '15:30', NULL,    'Birthday'),
 (6, 3, 'Hala Kamal',        '2026-12-06', '17:45', '18:45', 'Family visit'),
 (7, 7, 'Dr. Waleed Amin',   '2026-12-07', '09:00', '09:40', 'External consultation');

INSERT INTO checkup (checkup_id, resident_id, doctor_id, checkup_date, blood_pressure, heart_rate, notes) VALUES
 (1, 1, 2, '2026-11-01', '135/85', 74, 'Stable, continue Metformin'),
 (2, 2, 3, '2026-11-02', '120/80', 70, 'Routine'),
 (3, 3, 2, '2026-11-03', '140/90', 78, 'Mild hypertension, monitor weekly'),
 (4, 6, 2, '2026-11-10', '150/95', 88, 'Referred to hospital'),
 (5, 7, 3, '2026-11-12', '128/82', 72, NULL),
 (6, 1, 3, '2026-12-01', '130/84', 72, 'Improved'),
 (7, 8, 3, '2026-12-03', '118/76', 68, 'Routine'),
 (8, 10, 2, '2026-12-05', '125/80', 71, 'New admission baseline');
