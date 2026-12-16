"""Generate a self-contained ``02_data.sql`` file that seeds the WarehouseDB.

Reads CSV files from ``generator/data/`` and ``scraper/data/`` and writes every
INSERT statement to a single SQL file (``02_data.sql`` by default) that can be
piped into MySQL independently — no connector library needed at run time.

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
NUM_PRODUCTS = 1000          # subset of the ~4000 scraped products
ORG_REQUEST_RATIO = 0.30      # ~30 % of requests come from organizations
MAX_ITEMS_PER_REQUEST = 20
UNASSIGNED_REQUEST_RATIO = 0.10   # ~10 % of requests have no worker yet
UNHANDLED_REQUEST_RATIO = 0.08    # ~8 % of requests are not fully handled

# How far back requests can go (days before today, working days)
REQUEST_WINDOW_DAYS = 7
# How far back clock records go (two working weeks)
CLOCK_WINDOW_DAYS = 14

# Normal status flow for requests: debited → queue → assigned → handled.
# "waiting" is an edge-case injected rarely; it should never appear in the
# normal chain because it would distort worker-speed stats.
STATUS_FLOW = ["debited", "queue", "assigned", "handled"]
WAITING_CHANCE = 0.03  # 3 % of requests get a "waiting" blip somewhere

# Delivery statuses
DELIVERY_STATUSES = ["placed", "debited", "in_transit", "delivered", "handled"]

# Emergency-contact relationship values
RELATIONSHIPS = ["Partner", "Parent", "Sibling", "Friend"]

# Warehouse aisle letters and bin codes
AISLE_LETTERS = list("ABCDEFGH")
BIN_CODES = ["AA", "AB", "AC", "AD", "BA", "BB", "BC", "BD",
             "CA", "CB", "CC", "CD", "DA", "DB", "DC", "DD"]

OUTPUT_FILE = ROOT / "02_data.sql"


# ---------------------------------------------------------------------------
# SQL-value formatters
# ---------------------------------------------------------------------------

def _esc(s: str) -> str:
    """Escape a string for a MySQL quoted literal and wrap in single quotes."""
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _lit(v: object) -> str:
    """Convert a Python value to a SQL literal."""
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return f"{v:.2f}"
    if isinstance(v, datetime):
        return _esc(v.strftime("%Y-%m-%d %H:%M:%S"))
    if isinstance(v, date):
        return _esc(v.isoformat())
    return _esc(str(v))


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
# SQL-generation helpers  (each returns a list of INSERT strings)
# ---------------------------------------------------------------------------

def gen_people(people_data: list[dict[str, str]]) -> tuple[list[str], int]:
    """Generate INSERTs for Person. Returns (lines, next_id)."""
    lines: list[str] = []
    for i, row in enumerate(people_data, start=1):
        vals = f"{i}, {_esc(row['full_name'])}, {_esc(row['phone_number'])}, {_esc(row['email_address'])}"
        lines.append(f"INSERT INTO Person (person_id, full_name, phone_number, email_address) VALUES ({vals});")
    return lines, len(people_data) + 1


def gen_organizations(org_data: list[dict[str, str]]) -> tuple[list[str], int]:
    """Generate INSERTs for Organization. Returns (lines, next_id)."""
    lines: list[str] = []
    for i, row in enumerate(org_data, start=1):
        lines.append(f"INSERT INTO Organization (organization_id, organization_name) VALUES ({i}, {_esc(row['organization_name'])});")
    return lines, len(org_data) + 1


def gen_org_contacts(org_ids: list[int], person_ids: list[int]) -> list[str]:
    """Assign 1–3 random people as contacts for each organization."""
    lines: list[str] = []
    cid = 1
    for oid in org_ids:
        num_contacts = random.randint(1, min(3, len(person_ids)))
        chosen = random.sample(person_ids, num_contacts)
        for pid in chosen:
            lines.append(f"INSERT INTO OrganizationContacts (organization_contact_id, organization_id, person_id) VALUES ({cid}, {oid}, {pid});")
            cid += 1
    return lines


def gen_workers(person_ids: list[int], people_data: list[dict[str, str]]) -> tuple[list[str], list[int], set[int]]:
    """Pick NUM_WORKERS people as workers.

    Returns (lines, worker_ids, worker_person_ids).
    """
    worker_person_ids = random.sample(person_ids, NUM_WORKERS)
    # Build a name lookup from people_data (CSV order matches person_id)
    idx_to_name: dict[int, str] = {}
    for i, row in enumerate(people_data, start=1):
        idx_to_name[i] = row["full_name"]

    lines: list[str] = []
    worker_ids: list[int] = []
    today = date.today()
    for wid, pid in enumerate(worker_person_ids, start=1):
        alias = alias_from_name(idx_to_name[pid])
        contract = rand_date(today - timedelta(days=365 * 3), today - timedelta(days=30))
        lines.append(f"INSERT INTO Worker (worker_id, person_id, alias, contract_start) VALUES ({wid}, {pid}, {_esc(alias)}, {_lit(contract)});")
        worker_ids.append(wid)
    return lines, worker_ids, set(worker_person_ids)


def gen_emergency_contacts(worker_ids: list[int], person_ids: list[int],
                           worker_person_ids: set[int]) -> list[str]:
    """Add 1–2 emergency contacts per worker."""
    available = [p for p in person_ids if p not in worker_person_ids]
    if not available:
        return []
    lines: list[str] = []
    eid = 1
    for wid in worker_ids:
        for _ in range(random.randint(1, 2)):
            pid = random.choice(available)
            rel = random.choice(RELATIONSHIPS)
            lines.append(f"INSERT INTO EmergencyContact (emergency_contact_id, worker_id, person_id, relationship) VALUES ({eid}, {wid}, {pid}, {_esc(rel)});")
            eid += 1
    return lines


def gen_worker_clocks(worker_ids: list[int]) -> list[str]:
    """Generate clock-in/out records for the last CLOCK_WINDOW_DAYS."""
    today = date.today()
    start = today - timedelta(days=CLOCK_WINDOW_DAYS)
    lines: list[str] = []
    cid = 1
    for wid in worker_ids:
        current = start
        while current <= today:
            if current.weekday() < 5 and random.random() < 0.75:
                in_h = random.randint(6, 9)
                in_m = random.randint(0, 59)
                clock_in = datetime(current.year, current.month, current.day, in_h, in_m, 0)
                shift = timedelta(hours=random.randint(5, 10),
                                  minutes=random.randint(0, 59))
                clock_out = clock_in + shift
                lines.append(f"INSERT INTO WorkerClock (worker_clock_id, worker_id, clock_in, clock_out) VALUES ({cid}, {wid}, {_lit(clock_in)}, {_lit(clock_out)});")
                cid += 1
            current += timedelta(days=1)
    return lines


def gen_products(product_data: list[dict[str, str]]) -> tuple[list[str], list[int], list[int]]:
    """Generate INSERTs for Product (subset of NUM_PRODUCTS).

    Returns (lines, all_product_ids, in_stock_product_ids).
    Only products with stock > 0 are eligible for customer orders.
    """
    chosen = random.sample(product_data, NUM_PRODUCTS)
    lines: list[str] = []
    all_ids: list[int] = []
    in_stock_ids: list[int] = []
    for pid, row in enumerate(chosen, start=1):
        name = row["product_name"]
        price = float(row["price"])
        stock = int(row["stock"])
        location = make_location()
        lines.append(f"INSERT INTO Product (product_id, product_name, location, price, stock) VALUES ({pid}, {_esc(name)}, {_esc(location)}, {_lit(price)}, {stock});")
        all_ids.append(pid)
        if stock > 0:
            in_stock_ids.append(pid)
    return lines, all_ids, in_stock_ids


def gen_stock_deliveries(product_ids: list[int]) -> list[str]:
    """Place stock-delivery orders for ~5 % of products."""
    today = date.today()
    num_deliveries = max(1, len(product_ids) // 20)
    chosen = random.sample(product_ids, num_deliveries)
    lines: list[str] = []
    for did, pid in enumerate(chosen, start=1):
        qty = random.randint(10, 200)
        ordered = rand_date(today - timedelta(days=60), today)
        expected = ordered + timedelta(days=random.randint(2, 14))
        status = random.choice(DELIVERY_STATUSES)
        lines.append(f"INSERT INTO StockDelivery (delivery_id, product_id, quantity, order_placed, expected_delivery_time, status) VALUES ({did}, {pid}, {qty}, {_lit(ordered)}, {_lit(expected)}, {_esc(status)});")
    return lines


def gen_requests(org_ids: list[int], person_ids: list[int],
                 worker_ids: list[int]) -> tuple[list[str], list[dict]]:
    """Generate INSERTs for Request.

    Returns (lines, request_meta) where each meta dict has keys:
      request_id, is_org, org_id, person_id
    (needed later by target generation).
    """
    lines: list[str] = []
    meta: list[dict] = []
    for rid in range(1, NUM_REQUESTS + 1):
        is_org = random.random() < ORG_REQUEST_RATIO
        org_id = random.choice(org_ids) if is_org else None
        pid = random.choice(person_ids) if not is_org else None

        has_worker = random.random() >= UNASSIGNED_REQUEST_RATIO
        worker_id = random.choice(worker_ids) if has_worker else None

        oid_lit = _lit(org_id)
        pid_lit = _lit(pid)
        wid_lit = _lit(worker_id)
        lines.append(f"INSERT INTO Request (request_id, organization_id, person_id, worker_id) VALUES ({rid}, {oid_lit}, {pid_lit}, {wid_lit});")
        meta.append({"request_id": rid, "is_org": is_org, "org_id": org_id, "person_id": pid, "has_worker": has_worker})
    return lines, meta


def gen_request_items(request_ids: list[int], in_stock_ids: list[int]) -> list[str]:
    """Add 1–MAX_ITEMS_PER_REQUEST items to each request.

    Only products with stock > 0 are eligible — a customer cannot order
    something that is out of stock.
    """
    if not in_stock_ids:
        return []
    max_items = min(MAX_ITEMS_PER_REQUEST, len(in_stock_ids))
    lines: list[str] = []
    riid = 1
    for rid in request_ids:
        num_items = random.randint(1, max(1, max_items))
        chosen = random.sample(in_stock_ids, num_items)
        for pid in chosen:
            qty = random.randint(1, 25)
            lines.append(f"INSERT INTO RequestItem (request_item_id, request_id, product_id, num_items) VALUES ({riid}, {rid}, {pid}, {qty});")
            riid += 1
    return lines


def gen_request_status_history(request_meta: list[dict]) -> list[str]:
    """Generate a monotonically-increasing status chain for each request.

    Normal flow:  debited → queue → assigned → handled
    Unassigned requests (worker_id IS NULL) can never pass "queue" — they have
    no worker to assign to.
    ~3 % of assigned requests get a "waiting" blip after "assigned" (edge case).
    ~8 % of the most recent requests stop before "handled" (still in progress).

    Timestamps are strictly increasing — each step adds a random gap to the
    previous one, mirroring how NOW() would behave in production.
    """
    today = date.today()
    lines: list[str] = []
    shid = 1

    for idx, rm in enumerate(request_meta):
        rid = rm["request_id"]
        has_worker = rm["has_worker"]

        # Build the status list for this request.
        is_recent = idx > len(request_meta) * (1 - UNHANDLED_REQUEST_RATIO)
        incomplete = is_recent and random.random() < 0.5

        if not has_worker:
            # Unassigned — can only be debited → queue (or just debited).
            cut = random.randint(1, 2)  # 1 = stop at debited, 2 = stop at queue
            statuses = list(STATUS_FLOW[:cut])
        elif incomplete:
            cut = random.randint(1, len(STATUS_FLOW) - 2)
            statuses = list(STATUS_FLOW[:cut])
        else:
            statuses = list(STATUS_FLOW)

        # Rare edge case: inject "waiting" after "assigned" (only when assigned exists)
        if has_worker and not incomplete and random.random() < WAITING_CHANCE:
            try:
                pos = statuses.index("assigned")
                statuses.insert(pos + 1, "waiting")
            except ValueError:
                pass

        # Random day within the window, random start time 06:00–18:00 (business hours).
        day = rand_date(today - timedelta(days=REQUEST_WINDOW_DAYS), today)
        h = random.randint(6, 18)
        m = random.randint(0, 59)
        s = random.randint(0, 59)
        current = datetime(day.year, day.month, day.day, h, m, s)

        for status in statuses:
            lines.append(
                f"INSERT INTO RequestStatusHistory "
                f"(request_status_history_id, request_id, status, status_time) "
                f"VALUES ({shid}, {rid}, {_esc(status)}, {_lit(current)});"
            )
            shid += 1
            # Advance by 5–120 minutes for the next status
            gap = timedelta(minutes=random.randint(5, 120))
            if status == "waiting":
                gap = timedelta(hours=random.randint(2, 48))  # longer hold
            current += gap

    return lines


def gen_targets(request_meta: list[dict],
                people_data: list[dict[str, str]],
                addresses_data: list[dict[str, str]]) -> list[str]:
    """For each request, insert either an IndividualTarget or OrganizationTarget."""
    lines: list[str] = []
    it_id = 1
    ot_id = 1
    for rm in request_meta:
        addr = random.choice(addresses_data)
        if rm["is_org"]:
            lines.append(f"INSERT INTO OrganizationTarget (organization_target_id, organization_id, address, post_number, city) VALUES ({ot_id}, {rm['org_id']}, {_esc(addr['house_address'])}, {int(addr['post_number'])}, {_esc(addr['city'])});")
            ot_id += 1
        else:
            person_row = random.choice(people_data)
            lines.append(f"INSERT INTO IndividualTarget (individual_target_id, person_id, full_name, email_address, address, post_number, city) VALUES ({it_id}, {rm['person_id']}, {_esc(person_row['full_name'])}, {_esc(person_row['email_address'])}, {_esc(addr['house_address'])}, {int(addr['post_number'])}, {_esc(addr['city'])});")
            it_id += 1
    return lines


# ---------------------------------------------------------------------------
# SQL-file writer
# ---------------------------------------------------------------------------

class SqlFile:
    """Accumulate SQL lines and write them to a file with section headers."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._sections: list[tuple[str, list[str]]] = []

    def section(self, heading: str, lines: list[str]) -> None:
        self._sections.append((heading, lines))

    def write(self) -> int:
        total = 0
        with self._path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write("-- ============================================================\n")
            fh.write("--  WarehouseDB seed data  (generated by seeder/seed_db.py)\n")
            fh.write("-- ============================================================\n")
            fh.write("USE WarehouseDB;\n\n")
            for heading, lines in self._sections:
                fh.write(f"-- {heading}\n")
                for line in lines:
                    fh.write(line + "\n")
                fh.write("\n")
                total += len(lines)
        return total


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seed", type=int, default=None,
                        help="seed the RNG for reproducible output")
    parser.add_argument("-o", "--out", type=Path, default=OUTPUT_FILE,
                        help=f"output SQL file (default: {OUTPUT_FILE.name})")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.seed is not None:
        random.seed(args.seed)

    print("=" * 60)
    print("  WarehouseDB SQL Generator")
    if args.seed is not None:
        print(f"  RNG seed: {args.seed}")
    print("=" * 60)

    # 1. Read all CSV data ------------------------------------------------
    print("\n[1/3] Reading CSV files …")
    people_data = read_csv(PEOPLE_CSV)
    org_data = read_csv(ORGANIZATIONS_CSV)
    addresses_data = read_csv(ADDRESSES_CSV)
    product_data = read_csv(PRODUCTS_CSV)
    print(f"       people  : {len(people_data):>5,}")
    print(f"       orgs    : {len(org_data):>5,}")
    print(f"       addresses: {len(addresses_data):>5,}")
    print(f"       products: {len(product_data):>5,}  (will use {NUM_PRODUCTS:,})")

    # 2. Generate SQL -----------------------------------------------------
    print("\n[2/3] Generating SQL statements …")
    sql = SqlFile(args.out)

    person_lines, _ = gen_people(people_data)
    sql.section("Person", person_lines)
    print(f"       Person            : {len(person_lines):>6,} rows")

    org_lines, _ = gen_organizations(org_data)
    sql.section("Organization", org_lines)
    print(f"       Organization      : {len(org_lines):>6,} rows")

    # Build ID lists from what we know (CSV order = insert order, 1-based)
    person_ids = list(range(1, len(people_data) + 1))
    org_ids = list(range(1, len(org_data) + 1))

    oc_lines = gen_org_contacts(org_ids, person_ids)
    sql.section("OrganizationContacts", oc_lines)
    print(f"       OrganizationContacts: {len(oc_lines):>6,} rows")

    worker_lines, worker_ids, worker_person_ids = gen_workers(person_ids, people_data)
    sql.section("Worker", worker_lines)
    print(f"       Worker            : {len(worker_lines):>6,} rows")

    ec_lines = gen_emergency_contacts(worker_ids, person_ids, worker_person_ids)
    sql.section("EmergencyContact", ec_lines)
    print(f"       EmergencyContact  : {len(ec_lines):>6,} rows")

    wc_lines = gen_worker_clocks(worker_ids)
    sql.section("WorkerClock", wc_lines)
    print(f"       WorkerClock       : {len(wc_lines):>6,} rows")

    prod_lines, product_ids, in_stock_ids = gen_products(product_data)
    sql.section("Product", prod_lines)
    print(f"       Product           : {len(prod_lines):>6,} rows  ({len(in_stock_ids):,} in stock)")

    sd_lines = gen_stock_deliveries(product_ids)
    sql.section("StockDelivery", sd_lines)
    print(f"       StockDelivery     : {len(sd_lines):>6,} rows")

    req_lines, request_meta = gen_requests(org_ids, person_ids, worker_ids)
    sql.section("Request", req_lines)
    print(f"       Request           : {len(req_lines):>6,} rows")

    request_ids = list(range(1, NUM_REQUESTS + 1))

    ri_lines = gen_request_items(request_ids, in_stock_ids)
    sql.section("RequestItem", ri_lines)
    print(f"       RequestItem       : {len(ri_lines):>6,} rows")

    rsh_lines = gen_request_status_history(request_meta)
    sql.section("RequestStatusHistory", rsh_lines)
    print(f"       RequestStatusHistory: {len(rsh_lines):>6,} rows")

    tgt_lines = gen_targets(request_meta, people_data, addresses_data)
    sql.section("IndividualTarget / OrganizationTarget", tgt_lines)
    print(f"       Targets           : {len(tgt_lines):>6,} rows")

    # 3. Write file -------------------------------------------------------
    print(f"\n[3/3] Writing {args.out} …")
    total = sql.write()
    file_size = args.out.stat().st_size
    print(f"       {total:,} statements  ({file_size / 1024:.0f} KiB)")

    # Summary ------------------------------------------------------------
    print("\n" + "=" * 60)
    print(f"  Done → {args.out}")
    print("=" * 60)
    print(f"  {len(person_ids):>5,} people")
    print(f"  {len(org_ids):>5,} organizations")
    print(f"  {len(worker_ids):>5,} workers")
    print(f"  {len(product_ids):>5,} products")
    print(f"  {len(request_ids):>5,} requests")
    print()


if __name__ == "__main__":
    main()
