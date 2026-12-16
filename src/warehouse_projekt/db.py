from typing import Any
import sys
from collections.abc import Generator
from contextlib import contextmanager
from datetime import date
from pathlib import Path

# ``config.py`` lives at the project root, two levels above this file
# (src/warehouse_projekt/db.py -> src -> project root). We put the root on
# sys.path so ``import config`` works no matter which directory the app is
# launched from.
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import connect


# ---------------------------------------------------------------------------
# Connection helper
# ---------------------------------------------------------------------------
@contextmanager
def cursor(*, commit: bool = False) -> Generator[Any, None, None]:
    conn = connect()
    cur = conn.cursor(dictionary=True)
    try:
        yield cur
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def add_person(
    *,
    full_name: str,
    email_address: str,
    phone_number: str | None = None,
) -> int:
    with cursor(commit=True) as cur:
        cur.execute(
            "INSERT INTO Person (full_name, phone_number, email_address) "
            "VALUES (%s, %s, %s)",
            (full_name, phone_number, email_address),
        )
        return cur.lastrowid


def find_person(
    *,
    full_name: str | None = None,
    email_address: str | None = None,
    phone_number: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[dict]:
    conditions: list[str] = []
    parameters: list[Any] = []

    if full_name is not None:
        conditions.append("full_name LIKE %s")
        parameters.append(f"%{full_name}%")
    if email_address is not None:
        conditions.append("email_address LIKE %s")
        parameters.append(f"%{email_address}%")
    if phone_number is not None:
        conditions.append("phone_number LIKE %s")
        parameters.append(f"%{phone_number}%")

    sql = "SELECT person_id, full_name, phone_number, email_address FROM Person"
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY person_id LIMIT %s OFFSET %s"
    parameters += [limit, offset]

    with cursor() as cur:
        cur.execute(sql, parameters)
        return cur.fetchall()


def add_worker(
    *,
    person_email: str,
    alias: str,
    contract_start: date | str,
) -> int:
    with cursor(commit=True) as cur:
        cur.execute(
            "INSERT INTO Worker (person_id, alias, contract_start) "
            "SELECT person_id, %s, %s FROM Person WHERE email_address = %s",
            (alias, contract_start, person_email),
        )
        return cur.lastrowid


def list_workers(
    full_name: str | None = None,
    *,
    limit: int = 20,
    offset: int = 0,
) -> list[dict]:
    sql = "SELECT * FROM v_Worker_Info"
    parameters: list[Any] = []
    if full_name is not None:
        sql += " WHERE full_name LIKE %s"
        parameters.append(f"%{full_name}%")
    sql += " ORDER BY worker_id LIMIT %s OFFSET %s"
    parameters += [limit, offset]

    with cursor() as cur:
        cur.execute(sql, parameters)
        return cur.fetchall()


def worker_days(worker_id: int, on_date: date | str | None = None) -> int | None:
    if on_date is None:
        on_date = date.today()
    with cursor() as cur:
        cur.execute(
            "SELECT DATEDIFF(%s, w.contract_start) AS days FROM Worker AS w "
            "WHERE w.worker_id = %s",
            (on_date, worker_id),
        )
        row = cur.fetchone()
        return row["days"] if row else None


def deactivate_worker(worker_id: int, deactivated_at: date | str | None = None) -> int:
    if deactivated_at is None:
        deactivated_at = date.today()
    with cursor(commit=True) as cur:
        cur.execute(
            "UPDATE Worker AS w SET w.deactivated_at = %s WHERE w.worker_id = %s",
            (deactivated_at, worker_id),
        )
        return cur.rowcount


def anonymize_worker(worker_id: int) -> int:
    with cursor(commit=True) as cur:
        cur.execute(
            "UPDATE Worker AS w SET w.person_id = NULL WHERE w.worker_id = %s",
            (worker_id,),
        )
        return cur.rowcount


def list_requests_by_status(
    status: str = "queue",
    *,
    limit: int = 20,
    offset: int = 0,
) -> list[dict]:
    with cursor() as cur:
        cur.execute(
            "SELECT request_id, num_items, party_name, status_time "
            "FROM v_Request_Info AS q "
            "WHERE q.status = %s "
            "ORDER BY q.status_time "
            "LIMIT %s OFFSET %s",
            (status, limit, offset),
        )
        return cur.fetchall()


def assign_request(request_id: int, worker_id: int) -> int:
    with cursor(commit=True) as cur:
        cur.execute(
            "UPDATE Request AS req SET req.worker_id = %s "
            "WHERE req.request_id = %s",
            (worker_id, request_id),
        )
        return cur.rowcount


def list_requests_by_worker(
    worker_id: int,
    *,
    limit: int = 20,
    offset: int = 0,
) -> list[dict]:
    with cursor() as cur:
        cur.execute(
            "SELECT request_id, worker_id FROM Request AS req "
            "WHERE req.worker_id = %s "
            "ORDER BY req.request_id "
            "LIMIT %s OFFSET %s",
            (worker_id, limit, offset),
        )
        return cur.fetchall()


def list_products_with_deliveries(*, limit: int = 20, offset: int = 0) -> list[dict]:
    with cursor() as cur:
        cur.execute(
            "SELECT p.product_id, p.product_name, p.stock, "
            "       COUNT(sd.delivery_id) AS num_del "
            "FROM Product AS p "
            "LEFT JOIN StockDelivery AS sd ON sd.product_id = p.product_id "
            "GROUP BY p.product_id, p.product_name, p.stock "
            "ORDER BY p.stock "
            "LIMIT %s OFFSET %s",
            (limit, offset),
        )
        return cur.fetchall()


def delete_product(product_id: int) -> int:
    with cursor(commit=True) as cur:
        cur.execute(
            "DELETE FROM Product WHERE product_id = %s",
            (product_id,),
        )
        return cur.rowcount
