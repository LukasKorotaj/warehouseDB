USE WarehouseDB;
-- This file is an overview of how this
-- database functions
--
--
-- A warehouse needs workers!
-- We hired Piotr but in order
-- to add him as a worker we
-- first need to register him as a person.
-- Since Worker holds no personal information.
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
) VALUES ([id], 'PPT', '2026-08-24')
-- We give him an alias 'PPT' and set his start date
/
-- Now we can check if he is in our list of workers!
-- Our admin created a view to make his life easier.
USE WarehouseDB;
SELECT * FROM v_Worker_Info AS q
WHERE q.full_name LIKE 'Piotr%'
-- Nice! Piotr is our [w_id]th worker. Hope he is lucky.
/
-- Piotr needs an emergecy contact!
-- We need to know why he is late to work!
-- Luckily, Piotr lives with his roomate, Ivan Horvat
USE WarehouseDB;
INSERT INTO Person (
       full_name,
       phone_number,
       email_address
) VALUES ('Ivan Horvat', '+365 111222333', 'ivanhorvat1911@example.com')
/
-- Lets find Ivans id.
USE WarehouseDB;
SELECT * FROM Person
WHERE full_name LIKE 'ivan%'
/
-- Ivan is now in our register so we can add
-- him as an emergecy contact.
-- His person_id is [id]
INSERT INTO EmergencyContact (
       worker_id,
       person_id,
       relationship
) VALUES (
  [w_id],
  [id],
  'roommate'
);
/
-- Lets see if we can see Ivan with
-- our v_Emergency_contacts^TM
USE WarehouseDB;
SELECT * FROM v_Emergency_contacts;
/
