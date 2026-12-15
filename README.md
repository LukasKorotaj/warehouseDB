# Warehouse Database Project

NOT FINISHED!
NOT FINISHED!
NOT FINISHED!
NOT FINISHED!
NOT FINISHED!
NOT FINISHED!
NOT FINISHED!
NOT FINISHED!
NOT FINISHED!
NOT FINISHED!
NOT FINISHED!
NOT FINISHED!
NOT FINISHED!
NOT FINISHED!
NOT FINISHED!

If you see this text this means it is still not morning. It will be done before 09:00. pls.


This is a project for DEV26M_DTB. I am planning on simulating a warehouse 
with a MySQL database. The warehouse is inspired by a warehouse I work out 
that specializes in small electronics (capacitors, resistors, microcontrollers, ...).

The warehouse is part of an online store. To remove some complications I removed 
the shipping part. It does not introduce any new concepts and just makes the 
project larger than it needs to be.

I will expand the description after making the ER diagram as describing parts I 
potentially will not add just adds extra work.

```mermaid
erDiagram
    PERSON {
        int person_id PK
        varchar(100) full_name
        varchar(20) phone_number
        varchar(100) email_address
    }

    subgraph Organization
        ORGANIZATION {
            int organization_id PK
            varchar(100) organization_name
        }

        ORGANIZATION_CONTACTS {
            int organization_contact_id PK
            int organization_id FK
            int person_id FK
        }

        ORGANIZATION ||--o{ ORGANIZATION_CONTACTS : has
    end

    ORGANIZATION_CONTACTS o{--|| PERSON : has


    subgraph Worker
        WORKER {
            int worker_id PK
            int person_id FK
            varchar(10) alias
            date contract_start
        }

        WORKER_CLOCK {
            int worker_clock_id PK
            int worker_id FK
            datetime clock_in
            datetime clock_out
        }

        EMERGENCY_CONTACT {
            int emergency_contact_id PK
            int worker_id FK
            int person_id FK
            varchar(100) relationship
        }

        WORKER ||--o{ WORKER_CLOCK : has

        EMERGENCY_CONTACT o{--|| WORKER : has
    end

    EMERGENCY_CONTACT o{--|| PERSON : has
    WORKER o|--|| PERSON : has

    subgraph Request
        REQUEST {
            int request_id PK
            int organization_id FK
            int person_id FK
            int worker_id FK
        }

        REQUEST_STATUS_HISTORY {
            int request_status_history_id PK
            int request_id FK
            enum status
            datetime status_time
        }

        INDIVIDUAL_TARGET {
            int individual_target_id PK
            int person_id FK
            varchar(120) full_name
            varchar(120) email_address
            varchar(255) address
            int post_number
            varchar(255) city
        }

        ORGANIZATION_TARGET {
            int organization_target_id PK
            int organization_id FK
            varchar(255) address
            int post_number
            varchar(255) city
        }

        REQUEST_ITEM {
            int request_item_id PK
            int request_id FK
            int product_id FK
            int num_items
        }

        REQUEST ||--|{ REQUEST_ITEM : has
        REQUEST ||--o{ REQUEST_STATUS_HISTORY : has
        REQUEST ||--o| INDIVIDUAL_TARGET : has
        REQUEST ||--o| ORGANIZATION_TARGET : has
    end

    REQUEST_ITEM o{--|| PRODUCT : has
    REQUEST o{--o| WORKER : handles

    subgraph Product
        PRODUCT {
            int product_id PK
            varchar(255) product_name
            varchar(16) location
            decimal(10,2) price
            int stock
        }

        STOCK_DELIVERY {
            int delivery_id PK
            int product_id FK
            int quantity
            date order_placed
            date expected_delivery_time
            enum status
        }

        PRODUCT ||--o{ STOCK_DELIVERY : has
    end

    PERSON o|--o{ REQUEST : places
    ORGANIZATION o|--o{ REQUEST : places
```

Diagram above gives a very high level look on the desired flow of the warehouse. 
Customer can place one or more orders which are then handled by exactly one worker. 
The worker can have as many orders as they want. Even zero is allowed in case the worker 
is doing something else. Every order has a status that can be one of: Unhandled, 
Pending, Done or On Hold. An order contains one or more items. Every item has a single location 
in the warehouse. An item has a stock that is more than zero, otherwise the customer 
is not able to order the item. In case a delivery is present for an item, the customer 
is able to place an order, but that order will be put on hold until the Delivery status is 
"Handled". Other statuses for the delivery can be Placed, In Transit, Delivered and Handled.
