"""Seed the WarehouseDB database with product, person, org, and organic request data.

Reads CSV files from ``generator/data/`` and ``scraper/data/`` and inserts them
into the MySQL database configured in ``config.json``, creating workers,
requests, clock records, emergency contacts, deliveries, and targets along the
way.

Run from the project root (where pyproject.toml lives):

    uv run python seeder/seed_db.py
    uv run python seeder/seed_db.py --seed 42   # reproducible run

Use ``--help`` to see every option.
"""

from __future__ import annotations

import argparse
import csv
import random
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths – everything relative to the project root
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from config import connect  # type: ignore[import-untyped]  # noqa: E402
GENERATOR_DATA = ROOT / "generator" / "data"
SCRAPER_DATA = ROOT / "scraper" / "data"

PEOPLE_CSV = GENERATOR_DATA / "people.csv"
ORGANIZATIONS_CSV = GENERATOR_DATA / "organizations.csv"
ADDRESSES_CSV = GENERATOR_DATA / "addresses.csv"
PRODUCTS_CSV = SCRAPER_DATA / "electrokit_products.csv"

# ---------------------------------------------------------------------------
# Constants / tunables
# ---------------------------------------------------------------------------
NUM_WORKERS = 12
NUM_REQUESTS = 450
ORG_REQUEST_RATIO = 0.30          # ~70 % of requests come from organizations
MAX_ITEMS_PER_REQUEST = 20
UNASSIGNED_REQUEST_RATIO = 0.10   # ~10 % of requests have no worker yet
UNHANDLED_REQUEST_RATIO = 0.08    # ~8 % of requests are not fully handled

# How far back requests can go (days before today, working days)
# Small electronics → fast turnaround: one week of activity.
REQUEST_WINDOW_DAYS = 7
# How far back clock records go (two working weeks)
CLOCK_WINDOW_DAYS = 14

# Status progression for requests (order matters)
STATUS_ORDER = ["debited", "queue", "waiting", "assigned", "handled"]

# Delivery statuses
DELIVERY_STATUSES = ["placed", "debited", "in_transit", "delivered", "handled"]

# Emergency-contact relationship values
RELATIONSHIPS = ["Partner", "Parent", "Sibling", "Friend"]

# Warehouse aisle letters and bin codes
AISLE_LETTERS = list("ABCDEFGH")
BIN_CODES = ["AA", "AB", "AC", "AD", "BA", "BB", "BC", "BD",
             "CA", "CB", "CC", "CD", "DA", "DB", "DC", "DD"]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def read_csv(path: Path) -> list[dict[str, str]]:
    """Read a CSV file and return rows as dicts (header → value)."""
    rows: list[dict[str, str]] = []
    with path.open("r", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            rows.append(row)
    return rows


def rand_date(start: date, end: date) -> date:
    """Return a random date between *start* and *end* (inclusive)."""
    delta = (end - start).days
    return start + timedelta(days=random.randint(0, delta))


def alias_from_name(full_name: str) -> str:
    """Derive a short alias (≤10 chars) from a full name, e.g. 'Eva Vesterlund' → 'evav'."""
    parts = full_name.split()
    if len(parts) >= 2:
        return (parts[0][0] + parts[1][:3]).lower()
    return full_name[:4].lower()


def make_location() -> str:
    """Generate a compact warehouse location like 'A04-CD'."""
    aisle = random.choice(AISLE_LETTERS)
    shelf = f"{random.randint(1, 20):02d}"
    bin_code = random.choice(BIN_CODES)
    return f"{aisle}{shelf}-{bin_code}"


# ---------------------------------------------------------------------------
# Insertion helpers (all use the same connection, commit at the end)
# ---------------------------------------------------------------------------

def insert_people(cur, people_data: list[dict[str, str]]) -> list[int]:
    """Insert people.csv rows → Person table. Returns list of person_ids."""
    ids: list[int] = []
    sql = "INSERT INTO Person (full_name, email_address, phone_number) VALUES (%s, %s, %s)"
    for row in people_data:
        cur.execute(sql, (row["full_name"], row["email_address"], row["phone_number"]))
        ids.append(cur.lastrowid)
    return ids


def insert_organizations(cur, org_data: list[dict[str, str]]) -> list[int]:
    """Insert organizations.csv rows → Organization table. Returns list of org_ids."""
    ids: list[int] = []
    sql = "INSERT INTO Organization (organization_name) VALUES (%s)"
    for row in org_data:
        cur.execute(sql, (row["organization_name"],))
        ids.append(cur.lastrowid)
    return ids


def insert_org_contacts(cur, org_ids: list[int], person_ids: list[int]) -> None:
    """Assign 1–3 random people as contacts for each organization."""
    sql = "INSERT INTO OrganizationContacts (organization_id, person_id) VALUES (%s, %s)"
    for oid in org_ids:
        num_contacts = random.randint(1, min(3, len(person_ids)))
        chosen = random.sample(person_ids, num_contacts)
        for pid in chosen:
            cur.execute(sql, (oid, pid))


def insert_workers(cur, person_ids: list[int]) -> tuple[list[int], set[int]]:
    """Pick NUM_WORKERS people as workers, insert into Worker.

    Returns (worker_ids, worker_person_ids) — the set of person_ids that are
    now workers, so callers can exclude them when picking emergency contacts.
    """
    worker_person_ids = random.sample(person_ids, NUM_WORKERS)
    worker_ids: list[int] = []

    # We need names to generate aliases, so fetch them
    placeholders = ",".join(["%s"] * len(worker_person_ids))
    cur.execute(
        f"SELECT person_id, full_name FROM Person WHERE person_id IN ({placeholders})",
        tuple(worker_person_ids),
    )
    pid_name: dict[int, str] = {row[0]: row[1] for row in cur.fetchall()}

    today = date.today()
    sql = "INSERT INTO Worker (person_id, alias, contract_start) VALUES (%s, %s, %s)"
    for pid in worker_person_ids:
        alias = alias_from_name(pid_name[pid])
        # contract start sometime in last 3 years
        contract = rand_date(today - timedelta(days=365 * 3), today - timedelta(days=30))
        cur.execute(sql, (pid, alias, contract))
        worker_ids.append(cur.lastrowid)
    return worker_ids, set(worker_person_ids)


def insert_emergency_contacts(cur, worker_ids: list[int], person_ids: list[int],
                              worker_person_ids: set[int]) -> None:
    """Add 1–2 emergency contacts per worker (not the worker themselves)."""
    sql = ("INSERT INTO EmergencyContact (worker_id, person_id, relationship) "
           "VALUES (%s, %s, %s)")
    available = [p for p in person_ids if p not in worker_person_ids]
    if not available:
        return
    for wid in worker_ids:
        for _ in range(random.randint(1, 2)):
            pid = random.choice(available)
            rel = random.choice(RELATIONSHIPS)
            cur.execute(sql, (wid, pid, rel))


def insert_worker_clocks(cur, worker_ids: list[int]) -> None:
    """Generate realistic clock-in/out records for the last CLOCK_WINDOW_DAYS."""
    today = date.today()
    start = today - timedelta(days=CLOCK_WINDOW_DAYS)
    sql = ("INSERT INTO WorkerClock (worker_id, clock_in, clock_out) "
           "VALUES (%s, %s, %s)")

    for wid in worker_ids:
        # Each worker has ~60-80% of weekdays with a shift
        current = start
        while current <= today:
            if current.weekday() < 5 and random.random() < 0.75:  # weekday, 75% chance
                # Clock in: 06:30 – 09:00
                in_h = random.randint(6, 9)
                in_m = random.randint(0, 59)
                clock_in = datetime(current.year, current.month, current.day, in_h, in_m, 0)
                # Shift length: 5–10 hours
                shift = timedelta(hours=random.randint(5, 10),
                                  minutes=random.randint(0, 59))
                clock_out = clock_in + shift
                cur.execute(sql, (wid, clock_in, clock_out))
            current += timedelta(days=1)


def insert_products(cur, product_data: list[dict[str, str]]) -> list[int]:
    """Insert scraped products → Product table. Returns list of product_ids."""
    ids: list[int] = []
    sql = ("INSERT INTO Product (product_name, location, price, stock) "
           "VALUES (%s, %s, %s, %s)")
    for row in product_data:
        name = row["product_name"]
        price = float(row["price"])
        stock = int(row["stock"])
        location = make_location()
        cur.execute(sql, (name, location, price, stock))
        ids.append(cur.lastrowid)
    return ids


def insert_stock_deliveries(cur, product_ids: list[int]) -> None:
    """Place some stock-delivery orders for ~5 % of products."""
    today = date.today()
    sql = ("INSERT INTO StockDelivery "
           "(product_id, quantity, order_placed, expected_delivery_time, status) "
           "VALUES (%s, %s, %s, %s, %s)")
    num_deliveries = max(1, len(product_ids) // 20)  # ~5%
    chosen = random.sample(product_ids, num_deliveries)
    for pid in chosen:
        qty = random.randint(10, 200)
        ordered = rand_date(today - timedelta(days=60), today)
        expected = ordered + timedelta(days=random.randint(2, 14))
        status = random.choice(DELIVERY_STATUSES)
        cur.execute(sql, (pid, qty, ordered, expected, status))


def insert_requests(cur, org_ids: list[int], person_ids: list[int],
                    worker_ids: list[int]) -> list[int]:
    """Insert ~NUM_REQUESTS requests with organic spread over time.

    Returns list of request_ids."""
    today = date.today()
    request_ids: list[int] = []
    sql = ("INSERT INTO Request (organization_id, person_id, worker_id) "
           "VALUES (%s, %s, %s)")

    for _ in range(NUM_REQUESTS):
        is_org = random.random() < ORG_REQUEST_RATIO
        org_id = random.choice(org_ids) if is_org else None
        pid = random.choice(person_ids) if not is_org else None

        # ~10 % unassigned
        worker_id = None
        if random.random() >= UNASSIGNED_REQUEST_RATIO:
            worker_id = random.choice(worker_ids)

        cur.execute(sql, (org_id, pid, worker_id))
        request_ids.append(cur.lastrowid)
    return request_ids


def insert_request_items(cur, request_ids: list[int], product_ids: list[int]) -> None:
    """Add 1–MAX_ITEMS_PER_REQUEST items to each request."""
    sql = ("INSERT INTO RequestItem (request_id, product_id, num_items) "
           "VALUES (%s, %s, %s)")
    for rid in request_ids:
        num_items = random.randint(1, MAX_ITEMS_PER_REQUEST)
        chosen = random.sample(product_ids, num_items)
        for pid in chosen:
            qty = random.randint(1, 25)
            cur.execute(sql, (rid, pid, qty))


def insert_request_status_history(cur, request_ids: list[int]) -> None:
    """Generate a status-progression chain for each request.

    Most requests reach 'handled'; ~8 % of the most recent ones stop earlier
    (still in progress). Earlier requests are more likely to be fully handled.
    """
    today = datetime.now()
    sql = ("INSERT INTO RequestStatusHistory (request_id, status, status_time) "
           "VALUES (%s, %s, %s)")

    # Sort by their natural order (roughly chrono, since we inserted them in a loop)
    for idx, rid in enumerate(request_ids):
        # Determine how far this request goes in the status chain.
        # Recent requests (higher idx) have a chance of being incomplete.
        is_recent = idx > len(request_ids) * (1 - UNHANDLED_REQUEST_RATIO)
        if is_recent and random.random() < 0.5:
            # Stop somewhere before 'handled'
            last_status_idx = random.randint(1, len(STATUS_ORDER) - 2)
        else:
            last_status_idx = len(STATUS_ORDER) - 1  # 'handled'

        # The request's first status roughly corresponds to its position in time.
        # Spread the status times with increasing gaps.
        base_time = today - timedelta(days=random.randint(0, REQUEST_WINDOW_DAYS))

        for si in range(last_status_idx + 1):
            status = STATUS_ORDER[si]
            # Small items → fast flow. 5–90 minutes between status steps.
            offset_minutes = si * random.randint(5, 90)
            status_time = base_time + timedelta(minutes=offset_minutes)
            cur.execute(sql, (rid, status, status_time))


def insert_targets(cur, request_ids: list[int],
                   people_data: list[dict[str, str]],
                   addresses_data: list[dict[str, str]]) -> None:
    """For each request, insert either an IndividualTarget or OrganizationTarget.

    We fetch the org_id/person_id from Request to decide which.
    """
    ind_sql = ("INSERT INTO IndividualTarget "
               "(person_id, full_name, email_address, address, post_number, city) "
               "VALUES (%s, %s, %s, %s, %s, %s)")
    org_sql = ("INSERT INTO OrganizationTarget "
               "(organization_id, address, post_number, city) "
               "VALUES (%s, %s, %s, %s)")

    for rid in request_ids:
        cur.execute(
            "SELECT organization_id, person_id FROM Request WHERE request_id = %s",
            (rid,),
        )
        row = cur.fetchone()
        if row is None:
            continue
        org_id, pid = row

        addr = random.choice(addresses_data)

        if org_id is not None:
            cur.execute(org_sql, (
                org_id,
                addr["house_address"],
                int(addr["post_number"]),
                addr["city"],
            ))
        else:
            # Use a random person from the CSV for the target's name/email,
            # since delivery addresses can differ from the billing contact.
            person_row = random.choice(people_data)
            cur.execute(ind_sql, (
                pid,
                person_row["full_name"],
                person_row["email_address"],
                addr["house_address"],
                int(addr["post_number"]),
                addr["city"],
            ))


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=None,
                        help="seed the RNG for reproducible output")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.seed is not None:
        random.seed(args.seed)

    print("=" * 60)
    print("  WarehouseDB Seeder")
    if args.seed is not None:
        print(f"  RNG seed: {args.seed}")
    print("=" * 60)

    # 1. Read all CSV data ------------------------------------------------
    print("\n[1/4] Reading CSV files …")
    people_data = read_csv(PEOPLE_CSV)
    org_data = read_csv(ORGANIZATIONS_CSV)
    addresses_data = read_csv(ADDRESSES_CSV)
    product_data = read_csv(PRODUCTS_CSV)
    print(f"       people  : {len(people_data):>5,}")
    print(f"       orgs    : {len(org_data):>5,}")
    print(f"       addresses: {len(addresses_data):>5,}")
    print(f"       products: {len(product_data):>5,}")

    # 2. Connect to MySQL ------------------------------------------------
    print("\n[2/4] Connecting to MySQL …")
    conn = connect()
    cur = conn.cursor()
    print("       connected ✓")

    try:
        # 3. Insert base entities ----------------------------------------
        print("\n[3/4] Inserting data …")

        print("       → Person …")
        person_ids = insert_people(cur, people_data)
        print(f"         {len(person_ids)} rows")

        print("       → Organization …")
        org_ids = insert_organizations(cur, org_data)
        print(f"         {len(org_ids)} rows")

        print("       → OrganizationContacts …")
        insert_org_contacts(cur, org_ids, person_ids)
        print("         done")

        print("       → Worker …")
        worker_ids, worker_person_ids = insert_workers(cur, person_ids)
        print(f"         {len(worker_ids)} workers")

        print("       → EmergencyContact …")
        insert_emergency_contacts(cur, worker_ids, person_ids, worker_person_ids)
        print("         done")

        print("       → WorkerClock …")
        insert_worker_clocks(cur, worker_ids)
        print("         done")

        print("       → Product …")
        product_ids = insert_products(cur, product_data)
        print(f"         {len(product_ids)} rows")

        print("       → StockDelivery …")
        insert_stock_deliveries(cur, product_ids)
        print("         done")

        print("       → Request …")
        request_ids = insert_requests(cur, org_ids, person_ids, worker_ids)
        print(f"         {len(request_ids)} requests")

        print("       → RequestItem …")
        insert_request_items(cur, request_ids, product_ids)
        print("         done")

        print("       → RequestStatusHistory …")
        insert_request_status_history(cur, request_ids)
        print("         done")

        print("       → IndividualTarget / OrganizationTarget …")
        insert_targets(cur, request_ids, people_data, addresses_data)
        print("         done")

        # 4. Commit ------------------------------------------------------
        print("\n[4/4] Committing …")
        conn.commit()
        print("       committed ✓")

    except Exception:
        conn.rollback()
        print("\n!!! An error occurred, rolled back !!!", file=sys.stderr)
        raise
    finally:
        cur.close()
        conn.close()

    # Summary ------------------------------------------------------------
    print("\n" + "=" * 60)
    print("  Seeding complete!")
    print("=" * 60)
    print(f"  {len(person_ids):>5,} people")
    print(f"  {len(org_ids):>5,} organizations")
    print(f"  {len(worker_ids):>5,} workers")
    print(f"  {len(product_ids):>5,} products")
    print(f"  {len(request_ids):>5,} requests")
    print()


if __name__ == "__main__":
    main()
