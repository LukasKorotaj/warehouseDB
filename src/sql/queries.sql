USE WarehouseDB;
/* This file is an overview of how this
database functions
This assumes the code was run fresh with
seed 70. Some ids depend on it.

A warehouse needs workers!
We hired Piotr but in order
to add him as a worker we
first need to register him as a person.
Since Worker holds no personal information.*/
INSERT INTO Person (
       full_name,
       phone_number,
       email_address
)
VALUES (
       'Piotr Nowak',
       '+48 123 555 777',
       'Piotrrrr@example.com'
);
/
-- Lets see if he is in the database as
-- a Person.
USE WarehouseDB;
SELECT p.person_id, p.full_name FROM Person as p
WHERE p.full_name LIKE 'piotr%'

-- Success! He is in with a person_id [id]
/
-- With him as a Person we can now "promote"
-- him to a Worker.
USE WarehouseDB;
INSERT INTO Worker (
       person_id,
       alias,
       contract_start
) SELECT person_id, 'PPT', '2026-08-24' FROM Person AS p
  WHERE p.email_address = 'Piotrrrr@example.com';
-- We give him an alias 'PPT' and set his start date
/
-- Now we can check if he is in our list of workers!
-- Our admin created a view to make his life easier.
USE WarehouseDB;
SELECT * FROM v_Worker_Info AS q
WHERE q.full_name LIKE 'Piotr%'
-- Nice! Piotr is our [w_id]th worker. Hope he is lucky.
-- Lets get him started with some requests
/
USE WarehouseDB;

-- Maybe we should spare him and give him some small order first.
-- Luckily our admin stayed awake yesterday so we have this
-- cool view!
-- It sorts the orders by their time, so the oldest ones come first.

SELECT q.request_id, q.num_items, q.party_name, q.status_time FROM v_Request_Info AS q
WHERE q.status = 'queue';
/
/* Piotr! It's time to get to work!
We will give you a small request to get you going.
NOTE: run with --seed 70 this should be the same */
USE WarehouseDB;
UPDATE Request AS req
SET req.worker_id = 13
WHERE req.request_id = 443;
/
-- Look at him go! Piors first request.
USE WarehouseDB;
SELECT req.request_id, req.worker_id FROM Request AS req
WHERE req.worker_id = 13;
/
/* Now to tackle the Selma problem.
She has been with us for:*/

USE WarehouseDB;
SELECT DATEDIFF('2026-08-24', w.contract_start) AS days FROM Worker AS w
WHERE w.worker_id = 11;
/
/* 368 days!
Wow! How did we manage?
We caught her forgetting 5.50 SEK
worth of resistors in her pocket,
so we are forced to let her go.*/
/
/* She has some requests, let's see
what happens to her when she no longer
exists in the database.*/

USE WarehouseDB;

SELECT * FROM Request as req
WHERE req.worker_id = 11;

/* Let's deactivate her contract so
that we don't accidentally pay her */
UPDATE Worker AS w
SET w.deactivated_at = '2026-08-24'
WHERE w.worker_id = 11;
/
/* We are not actually deleting her as
   a worker, that would cause problems.
   We are removing the link between her
   as a worker and her as a person. So we
   don't hold her personal data. We are doing
   this because we still want to see her orders.
*/

USE WarehouseDB;
UPDATE Worker AS w
SET w.person_id = NULL
WHERE w.worker_id = 11;
/
/* As you can see, her
id is still tied to orders
but she does not appear in the worker
list.
*/
USE WarehouseDB;

SELECT * FROM Request as req
WHERE req.worker_id = 11;

SELECT * FROM v_Worker_Info;
/
/* I guess it is time now to clean up
our system from products we no longer sell.
Lets find items that we have 0 in stock and
0 deliveries planned.*/

USE WarehouseDB;
SELECT p.product_id, p.product_name, p.stock,
       COUNT(sd.delivery_id) AS num_del
FROM Product AS p
LEFT JOIN StockDelivery AS sd ON sd.product_id = p.product_id
GROUP BY p.product_id, p.product_name, p.stock
ORDER BY p.stock
LIMIT 20 OFFSET 0;

-- The tent with id 142 looks useless.
-- Lets delete it.
/
USE WarehouseDB;
DELETE FROM Product p
WHERE p.product_id = 142;
/
-- If we run the query above we can see that
-- it is gone!
