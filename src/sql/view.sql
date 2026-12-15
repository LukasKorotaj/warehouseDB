USE WarehouseDB;
CREATE VIEW v_Emergency_contacts AS
SELECT eme.emergency_contact_id, p.full_name, wp.full_name AS worker_name, eme.relationship FROM EmergencyContact AS eme
       INNER JOIN Person AS p
            ON eme.person_id = p.person_id
       INNER JOIN Worker AS w
            ON eme.worker_id = w.worker_id
       INNER JOIN Person AS wp
            ON w.person_id = wp.person_id;

CREATE VIEW v_Worker_Info AS
SELECT w.worker_id, w.alias, p.full_name, p.phone_number, p.email_address FROM Worker AS w
       INNER JOIN Person AS p
             ON w.person_id = p.person_id;

/
USE WarehouseDB;

-- help me
CREATE VIEW v_Request_Info AS
WITH latest AS (
    SELECT rhi.request_id,
           MAX(rhi.request_status_history_id) AS max_history_id
    FROM RequestStatusHistory AS rhi
    GROUP BY rhi.request_id
)
SELECT req.request_id,
       COALESCE(req.person_id, req.organization_id) AS party_id,
       COALESCE(p.full_name, o.organization_name) AS party_name,
       COUNT(ri.request_item_id) AS num_items,
       SUM(prod.price * ri.num_items) AS total_price,
       CASE WHEN req.person_id IS NULL
            THEN 'Organization' ELSE 'Individual' END AS type,
       rsh.status,
       w.alias AS assigned_alias
FROM Request AS req
INNER JOIN RequestItem AS ri
        ON ri.request_id = req.request_id
INNER JOIN Product AS prod
        ON prod.product_id = ri.product_id
LEFT JOIN Person AS p
       ON p.person_id = req.person_id
LEFT JOIN Organization AS o
       ON o.organization_id = req.organization_id
LEFT JOIN latest AS l
       ON l.request_id = req.request_id
LEFT JOIN RequestStatusHistory AS rsh
       ON rsh.request_status_history_id = l.max_history_id
LEFT JOIN Worker AS w
       ON w.worker_id = req.worker_id
GROUP BY req.request_id, req.person_id, req.organization_id,
         p.full_name, o.organization_name, rsh.status, w.alias
ORDER BY req.request_id;
/
USE WarehouseDB;
SELECT * FROM v_Request_Info;
/
USE WarehouseDB;
SELECT * FROM RequestStatusHistory as rhi
       WHERE rhi.request_id = 2;
SELECT * FROM Request as req
       WHERE req.request_id = 2
