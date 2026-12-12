# Warehouse Database Project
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
      varchar(128) full_name
      varchar(16) phone_number
      varchar(128) email_adress
    }

    subgraph Organization
        ORGANIZATION {
          int organization_id PK
          varchar(128) organization_name
        }

        ORGANIZATION_CONTACTS {
            int org_contact PK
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
            varchar(5) alias
            int total_orders
            DATETIME contract_start
        }

        WORKER_CLOCK {
            int worker_clock_id PK
            int worker_id FK
            DATETIME clock_in
            DATETIME clock_out
        }

        EMERGENCY_CONTACT {
            int emergecy_id PK
            int worker_id FK
            int person_id FK
            varchar(100) relationship
        }

        WORKER ||--o{ WORKER_CLOCK : has

        EMERGENCY_CONTACT o{--|| WORKER : has
    end

    EMERGENCY_CONTACT o{--|| PERSON : has
    WORKER o|--|| PERSON : has

    subgraph Order
        ORDER {
            int order_id PK
            int link_id FK "organization_id OR person_id"
            int worker_id FK
            varchar(16) status
            DATETIME order_placed_time
            DATETIME assignment_time
            DATETIME order_handled_time
        }
        
       DELIVERY_ADRESS {
           int order_id FK
           int link_id FK "organization_id OR person_id"
           varchar(128) full_name
           varchar(128) email_adress
           varchar(16) phone_number
           varchar(255) house_adress
           varchar(16) post_number
           varchar(255) city

       } 

        ORDER_ITEM {
            int order_item PK
            int order_id FK
            int product_id FK
            int num_items
        }

        ORDER ||--|{ ORDER_ITEM : has
        ORDER |{--|| DELIVERY_ADRESS : has
    end

    ORDER_ITEM o{--|| PRODUCT : has
    ORDER o{--|| WORKER : handles

    subgraph Product
        PRODUCT {
            int product_id PK
            varchar(255) product_name
            varchar(16) location
            int stock
        }

        DELIVERY {
            int delivery_id PK
            int product_id FK
            DATETIME order_placed_time
            DATETIME expected_delivery_time
            varchar(16) status
        }

        PRODUCT ||--o{ DELIVERY : has
    end

    PERSON ||--o{ ORDER : places
    ORGANIZATION ||--o{ ORDER : places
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
