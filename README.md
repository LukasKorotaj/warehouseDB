# WarehouseDB
Database a warehouse could have. This project was inspired by [electro:kit](https://www.electrokit.com/) where I have 
my part time job.

## ER Diagram
This ER diagram shows the relations between the different tables. 
It also shows the types and properties of the tables.

Note that the table names are in a different style than the table 
names in the database. This is due to mermaid diagram limitations.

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
            date deactivated_at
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

## Run
Clone and `cd` into the repo:

```
git clone https://github.com/LukasKorotaj/warehouseDB.git && cd warehouseDB
```

Run the server:

```
docker compose up warehouseDB --detach --wait
```

This may take some time as the data is loaded, for me it takes about 40 seconds. 
Using the `--wait` flag is recommended to see if the server passes the health check.

Create the virtual python environment:

```
python3 -m venv .venv

source .venv/bin/activate # Use the activation script appropriate for your shell
```

When in the virtual environment, install the required pacakges:

```
pip install .

# OR, depending on pip version

pip install -r requirements.txt
```

Run FastAPI command from the virtual environment: 

```
fastapi run --host 127.0.0.1 --port 8000 src/warehousedb/main.py # Port 8000 is the default
```

## LLM Usage
The idea, tables, relationships, views, queries are all completely written by me. That being said, 
almost all of the FastAPI and HTML code are written by LLMs. As well as the "sub-projects": seeder, 
generator and scraper. Which were used in generating and inserting data that was used in the database.

A lot of db.py was also written by LLMs. This was not planned. It was a result of poor planning on my side. 
The generated functions are based on the views and queries I had written myself in SQL.

## Notes
I enjoyed writing this project and I want to finish it. There is a lot more functionality I wanted to 
implement that I did not have time for. For example, I added the 'waiting' status for requests with 
plans to make some kind of worker statistic that was more accurate. WorkerClock is never mentioned 
in the code as well. 
