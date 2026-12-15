# Database Seeder

Populates the WarehouseDB MySQL database with data from the CSV files produced
by the **generator** and **scraper** components, then layers on organic-looking
relational data: workers, clock records, emergency contacts, stock deliveries,
requests with status histories, and delivery targets.

## What it does

| Step | What gets inserted |
|------|-------------------|
| People & Orgs | Loads `generator/data/{people,organizations}.csv` into `Person` and `Organization`. |
| OrganizationContacts | Links 1–3 random people to each organization. |
| Workers | Picks 12 random people as warehouse workers with aliases and contract dates. |
| EmergencyContacts | 1–2 emergency contacts per worker (random people + relationship). |
| WorkerClock | Clock-in/out records for the last 14 days (weekdays, ~75 % attendance, 5–10 h shifts). |
| Products | Loads `scraper/data/electrokit_products.csv` with generated warehouse locations (`A04-CD` style). |
| StockDelivery | ~5 % of products get a stock delivery order with random status. |
| Requests | 300 requests (70 % from orgs, 30 % from individuals) spread over 7 working days. ~10 % unassigned. |
| RequestItems | 1–8 random products per request. |
| RequestStatusHistory | Status chain (`debited → queue → waiting → assigned → handled`), 5–90 min between steps; ~8 % incomplete. |
| Targets | `IndividualTarget` / `OrganizationTarget` with addresses from `addresses.csv`. |

## Running

From the project root (where `pyproject.toml` lives):

```sh
# Make sure MySQL is up first:
docker compose up -d

# Run the seeder:
uv run python seeder/seed_db.py

# Reproducible run (same random choices every time):
uv run python seeder/seed_db.py --seed 42
```

The script is **not idempotent** — each run inserts new rows on top of whatever
is already in the database.

## Dependencies

`mysql-connector-python` (already in `pyproject.toml`).

## Tuning

Edit the constants at the top of `seed_db.py` to change how much data is
generated:

```python
NUM_WORKERS = 12
NUM_REQUESTS = 300
ORG_REQUEST_RATIO = 0.70
UNASSIGNED_REQUEST_RATIO = 0.10
UNHANDLED_REQUEST_RATIO = 0.08
REQUEST_WINDOW_DAYS = 7
CLOCK_WINDOW_DAYS = 14
```

Or pass `--seed 42` for a fully reproducible run (same workers picked, same
requests, same clock records — everything deterministic given the same CSV
inputs and seed).
```
