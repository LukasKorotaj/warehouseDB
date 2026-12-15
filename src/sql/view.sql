USE WarehouseDB;
CREATE VIEW v_Emergency_contacts AS
SELECT eme.emergency_contact_id, p.full_name, wp.full_name AS worker_name, eme.relationship FROM EmergencyContact AS eme
       INNER JOIN Person AS p
            ON eme.person_id = p.person_id
       INNER JOIN Worker AS w
            ON eme.worker_id = w.worker_id
       INNER JOIN Person AS wp
            ON w.person_id = wp.person_id;
/
USE WarehouseDB;
CREATE VIEW v_Worker_Info AS
SELECT w.worker_id, w.alias, p.full_name, p.phone_number, p.email_address FROM Worker AS w
       INNER JOIN Person AS p
             ON w.person_id = p.person_id;
/
USE WarehouseDB;
SELECT * FROM v_Worker_Info
