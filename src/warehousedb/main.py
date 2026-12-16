"""
A tiny FastAPI front-end for the warehouse app.

How to run it (from the project root, where pyproject.toml lives):

    uv run fastapi dev src/warehousedb/main.py

Then open the URL it prints, usually http://127.0.0.1:8000

The `fastapi dev` command reloads automatically when you save this file, which
makes experimenting very fast.

The page itself lives in the templates/ folder (templates/index.html) and is
rendered with Jinja2, so HTML stays out of this Python file.

The actual MySQL queries live in db.py, which connects through config.py /
config.json using the mysql-connector-python package. This file only deals
with HTTP.
"""

# `Path` lets us find the templates/ folder relative to this file, so the app
# works no matter where you run it from.
from datetime import date
from pathlib import Path

# FastAPI is the web framework: it turns Python functions into HTTP endpoints.
from fastapi import FastAPI, HTTPException, Request

# HTMLResponse lets a route return an HTML document instead of JSON.
from fastapi.responses import HTMLResponse

# Jinja2Templates renders the .html files in the templates/ folder.
from fastapi.templating import Jinja2Templates

# BaseModel lets FastAPI read/validate JSON that the browser sends us.
from pydantic import BaseModel

# All MySQL access lives in db.py, which uses the connection from config.py.
# Importing the query functions keeps these routes short and readable.
from .db import *

# ---------------------------------------------------------------------------
# THE APP OBJECT
# ---------------------------------------------------------------------------
app = FastAPI(title="Warehouse Projekt")


# ---------------------------------------------------------------------------
# REQUEST BODY MODELS
# ---------------------------------------------------------------------------
# These describe the JSON the browser sends us. FastAPI validates it and
# returns an error automatically if a field is missing or the wrong type.

class PromptRequest(BaseModel):
    """The single text box used by most buttons."""

    prompt: str


class PersonRequest(BaseModel):
    full_name: str
    email_address: str
    phone_number: str | None = None


class WorkerRequest(BaseModel):
    person_id: int
    alias: str
    contract_start: date


class AssignRequest(BaseModel):
    request_id: int
    worker_id: int


# ---------------------------------------------------------------------------
# TEMPLATES
# ---------------------------------------------------------------------------
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

# The menu is defined here as DATA, not as HTML. Each entry is one top-level
# menu, and its "items" are the buttons grouped under it -- that group is the
# submenu.
#
# An item may also have a "prompt" key. If present, the template renders a text
# box next to the button and sends whatever is typed as {"prompt": ...}.
MENU = [
    {
        "title": "People",
        "items": [
            {
                "label": "Add person",
                "endpoint": "/api/add-person",
                "fields": [
                    {"name": "full_name", "placeholder": "Full name"},
                    {"name": "email_address", "placeholder": "Email"},
                    {"name": "phone_number", "placeholder": "Phone (optional)"},
                ],
            },
            {"label": "Find person", "endpoint": "/api/find-person", "prompt": "name"},
        ],
    },
    {
        "title": "Workers",
        "items": [
            {
                "label": "Add worker",
                "endpoint": "/api/add-worker",
                "fields": [
                    {"name": "person_id", "placeholder": "Person id"},
                    {"name": "alias", "placeholder": "Alias (max 10)"},
                    {"name": "contract_start", "placeholder": "Start date (YYYY-MM-DD)"},
                ],
            },
            {"label": "List workers", "endpoint": "/api/list-workers"},
            {"label": "Worker days", "endpoint": "/api/worker-days", "prompt": "worker id"},
            {"label": "Deactivate", "endpoint": "/api/deactivate-worker", "prompt": "worker id"},
            {"label": "Anonymize", "endpoint": "/api/anonymize-worker", "prompt": "worker id"},
        ],
    },
    {
        "title": "Requests",
        "items": [
            {"label": "Queued requests", "endpoint": "/api/queued-requests"},
            {"label": "Requests by worker", "endpoint": "/api/worker-requests", "prompt": "worker id"},
        ],
    },
    {
        "title": "Products",
        "items": [
            {"label": "Stock & deliveries", "endpoint": "/api/products-with-deliveries"},
            {"label": "Delete product", "endpoint": "/api/delete-product", "prompt": "product id"},
        ],
    },
]


# ---------------------------------------------------------------------------
# ROUTES
# ---------------------------------------------------------------------------
@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    """Render templates/index.html with the data it needs."""
    return templates.TemplateResponse(
        request,
        "index.html",
        {"title": "Warehouse Control Panel", "menu": MENU},
    )


def _int(prompt: str, field: str) -> int:
    """Turn a text box value into an int, with a clean 400 on bad input."""
    try:
        return int(prompt)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"{field} must be a number")


# Pagination defaults. `page` is 1-based and both values can be overridden via
# the query string, e.g. POST /api/list-workers?page=2&page_size=20
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


def _page(page: int, page_size: int) -> tuple[int, int, int]:
    """Clamp the requested page and turn it into (page, page_size, offset)."""
    page = max(1, page)
    page_size = min(max(1, page_size), MAX_PAGE_SIZE)
    return page, page_size, (page - 1) * page_size


def _paged(rows: list[dict], page: int, page_size: int) -> dict:
    """Wrap a page of rows with paging metadata.

    The query fetches one extra row (page_size + 1) as a look-ahead so we know
    whether a next page exists without a second COUNT query.
    """
    return {
        "page": page,
        "page_size": page_size,
        "has_more": len(rows) > page_size,
        "rows": rows[:page_size],
    }


# --- People -----------------------------------------------------------------

@app.post("/api/add-person")
def add_person_route(body: PersonRequest):
    """Insert a Person and return the new row's id."""
    person_id = add_person(
        full_name=body.full_name,
        email_address=body.email_address,
        phone_number=body.phone_number,
    )
    return {"action": "add-person", "person_id": person_id}


@app.post("/api/find-person")
def find_person_route(
    body: PromptRequest,
    page: int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
):
    """Find people whose name matches the typed text (paged)."""
    page, page_size, offset = _page(page, page_size)
    rows = find_person(full_name=body.prompt, limit=page_size + 1, offset=offset)
    return {
        "action": "find-person",
        "term": body.prompt,
        **_paged(rows, page, page_size),
    }


# --- Workers ----------------------------------------------------------------

@app.post("/api/add-worker")
def add_worker_route(body: WorkerRequest):
    """Promote a Person (by id) to a Worker."""
    worker_id = add_worker(
        person_id=body.person_id,
        alias=body.alias,
        contract_start=body.contract_start,
    )
    return {"action": "add-worker", "worker_id": worker_id}


@app.post("/api/list-workers")
def list_workers_route(
    page: int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
):
    """List workers from v_Worker_Info (paged)."""
    page, page_size, offset = _page(page, page_size)
    rows = list_workers(limit=page_size + 1, offset=offset)
    return {"action": "list-workers", **_paged(rows, page, page_size)}


@app.post("/api/worker-days")
def worker_days_route(body: PromptRequest):
    """How many days a worker has been with us."""
    worker_id = _int(body.prompt, "worker id")
    days = worker_days(worker_id)
    return {"action": "worker-days", "worker_id": worker_id, "days": days}


@app.post("/api/deactivate-worker")
def deactivate_worker_route(body: PromptRequest):
    """Set deactivated_at (today) for a worker."""
    worker_id = _int(body.prompt, "worker id")
    changed = deactivate_worker(worker_id)
    return {"action": "deactivate-worker", "worker_id": worker_id, "changed": changed}


@app.post("/api/anonymize-worker")
def anonymize_worker_route(body: PromptRequest):
    """Unlink a worker from their Person, keeping their orders."""
    worker_id = _int(body.prompt, "worker id")
    changed = anonymize_worker(worker_id)
    return {"action": "anonymize-worker", "worker_id": worker_id, "changed": changed}


# --- Requests ---------------------------------------------------------------

@app.post("/api/queued-requests")
def queued_requests_route(
    page: int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
):
    """List requests currently in the 'queue' status, oldest first (paged)."""
    page, page_size, offset = _page(page, page_size)
    rows = list_requests_by_status(limit=page_size + 1, offset=offset)
    return {"action": "queued-requests", **_paged(rows, page, page_size)}


@app.post("/api/assign-request")
def assign_request_route(body: AssignRequest):
    """Give a request to a worker."""
    changed = assign_request(body.request_id, body.worker_id)
    return {
        "action": "assign-request",
        "request_id": body.request_id,
        "worker_id": body.worker_id,
        "changed": changed,
    }


@app.post("/api/worker-requests")
def worker_requests_route(
    body: PromptRequest,
    page: int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
):
    """List the requests assigned to a worker (paged)."""
    worker_id = _int(body.prompt, "worker id")
    page, page_size, offset = _page(page, page_size)
    rows = list_requests_by_worker(worker_id, limit=page_size + 1, offset=offset)
    return {
        "action": "worker-requests",
        "worker_id": worker_id,
        **_paged(rows, page, page_size),
    }


# --- Products ---------------------------------------------------------------

@app.post("/api/products-with-deliveries")
def products_with_deliveries_route(
    page: int = 1,
    page_size: int = DEFAULT_PAGE_SIZE,
):
    """Products with stock and planned delivery count, lowest stock first (paged)."""
    page, page_size, offset = _page(page, page_size)
    rows = list_products_with_deliveries(limit=page_size + 1, offset=offset)
    return {"action": "products-with-deliveries", **_paged(rows, page, page_size)}


@app.post("/api/delete-product")
def delete_product_route(body: PromptRequest):
    """Delete a product by id."""
    product_id = _int(body.prompt, "product id")
    deleted = delete_product(product_id)
    return {"action": "delete-product", "product_id": product_id, "deleted": deleted}
