USE WarehouseDB;

CREATE TABLE IF NOT EXISTS Person (
       person_id INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
       full_name VARCHAR(100) NOT NULL,
       -- For values that can be NULL
       -- I decided to just skip NULL
       -- (default)
       phone_number VARCHAR(20),
       email_address VARCHAR(100) NOT NULL
)ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Organization (
       organization_id INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
       organization_name VARCHAR(100) NOT NULL
)ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS OrganizationContacts (
       organization_contact_id INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
       organization_id INT NOT NULL,
       person_id INT NOT NULL,
       -- On delete holds no information
       FOREIGN KEY (organization_id)
               REFERENCES Organization(organization_id)
               ON DELETE CASCADE,
       -- On delete person stays but no longer contact
       FOREIGN KEY (person_id)
               REFERENCES Person(person_id)
               ON DELETE CASCADE
)ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Worker (
       worker_id INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
       person_id INT NULL,
       -- Human readable alias instead of full name
       -- for signatures, etc.
       alias VARCHAR(10) NOT NULL DEFAULT 'TODO',
       -- TODO: change datetime to date in diagram
       contract_start DATE NOT NULL,
       deactivated_at DATE NULL DEFAULT NULL,
       -- This makes sense, in the
       -- case a worker needs to be removed
       -- we can just delete the person
       -- and the worker still remains without
       -- personal info in the system. Stops
       -- requests from not having an assigned worker.
       FOREIGN KEY (person_id)
               REFERENCES Person(person_id)
               ON DELETE SET NULL
)ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS EmergencyContact (
       emergency_contact_id INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
       worker_id INT NOT NULL,
       person_id INT NOT NULL,
       relationship VARCHAR(100),
       FOREIGN KEY (worker_id)
               REFERENCES Worker(worker_id)
               ON DELETE CASCADE,
       FOREIGN KEY (person_id)
               REFERENCES Person(person_id)
               ON DELETE CASCADE
)ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS WorkerClock (
       worker_clock_id INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
       worker_id INT NULL,
       clock_in DATETIME NOT NULL,
       -- NULL while the worker is still clocked in
       clock_out DATETIME,
       -- Not really sure in which scenario
       -- the worker is deleted but fine.
       -- If it is and there are work hour troubles
       -- then this should at least make it possible
       -- even without the worker_id to solve.
       FOREIGN KEY (worker_id)
               REFERENCES Worker(worker_id)
               ON DELETE SET NULL
)ENGINE=InnoDB;

-- TODO: update price to DECIMAL in diagram
CREATE TABLE IF NOT EXISTS Product (
       product_id INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
       product_name VARCHAR(255) NOT NULL,
       location VARCHAR(16) NOT NULL DEFAULT 'unallocated',
       price DECIMAL(10,2) NOT NULL,
       stock int NOT NULL DEFAULT 0
)ENGINE=InnoDB;

-- TODO: update deliver to stock delivery in diagram
-- for clarity
CREATE TABLE IF NOT EXISTS StockDelivery (
       delivery_id INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
       product_id INT NOT NULL,
       quantity INT NOT NULL,
       order_placed DATE NOT NULL,
       expected_delivery_time DATE,
       -- Enum type for this
       -- alternative is to check every time
       -- but this is better
       status ENUM('placed', 'debited', 'in_transit', 'delivered', 'handled')
              NOT NULL DEFAULT 'placed',
       FOREIGN KEY (product_id)
               REFERENCES Product(product_id)
)ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Request (
       request_id INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
       -- Constraint is the simplest solution i found
       -- to XOR values
       -- I decided not to make the same table
       -- as it gives nothing, this works.
       organization_id INT NULL,
       person_id INT NULL,
       CONSTRAINT party_id CHECK (
            (organization_id IS NOT NULL)
            XOR (person_id IS NOT NULL)
       ),
       worker_id INT,
       FOREIGN KEY (organization_id)
               REFERENCES Organization(organization_id),
       FOREIGN KEY (person_id)
               REFERENCES Person(person_id),
       FOREIGN KEY (worker_id)
               REFERENCES Worker(worker_id)
)ENGINE=InnoDB;

-- Decided for this as without any status history
-- the worker stats can get broken. If a request is
-- waiting for a week after being assigned, for example.
CREATE TABLE IF NOT EXISTS RequestStatusHistory (
       request_status_history_id INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
       request_id INT NOT NULL,
       status ENUM('debited', 'queue', 'waiting', 'assigned', 'handled')
            NOT NULL DEFAULT 'debited',
       status_time DATETIME NOT NULL DEFAULT NOW(),
       FOREIGN KEY (request_id)
               REFERENCES Request(request_id)
               ON DELETE CASCADE
)ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS RequestItem (
       request_item_id INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
       request_id INT NOT NULL,
       product_id INT NULL,
       num_items INT NOT NULL,
       FOREIGN KEY (request_id)
               REFERENCES Request(request_id),
       FOREIGN KEY (product_id)
               REFERENCES Product(product_id)
               ON DELETE SET NULL
) ENGINE=InnoDB;

-- In the context of requests, Person
-- is the one PLACING the request. Thats
-- why the table still requres the information
-- that is available in the Person table.
CREATE TABLE IF NOT EXISTS IndividualTarget (
       individual_target_id INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
       -- Will explain below
       person_id INT NULL,
       full_name VARCHAR(120) NOT NULL,
       email_address VARCHAR(120) NOT NULL,
       address VARCHAR(255) NOT NULL,
       -- TODO: Update diagram VARCHAR -> INT
       post_number INT NOT NULL,
       city VARCHAR(255) NOT NULL,
       -- Set null because person
       -- is not inherently tied to the
       -- delivery.
       FOREIGN KEY (person_id)
               REFERENCES Person(person_id)
               ON DELETE SET NULL
)ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS OrganizationTarget (
       organization_target_id INT NOT NULL PRIMARY KEY AUTO_INCREMENT,
       organization_id INT NULL,
       address VARCHAR(255) NOT NULL,
       -- TODO: Update diagram VARCHAR -> INT
       post_number INT NOT NULL,
       city VARCHAR(255) NOT NULL,
       FOREIGN KEY (organization_id)
               REFERENCES Organization(organization_id)
               ON DELETE SET NULL
)ENGINE=InnoDB;
