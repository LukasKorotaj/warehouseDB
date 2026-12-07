"""
A tiny FastAPI skeleton for a warehouse app.

The goal of this file is to show you the smallest possible "web page with
buttons that talk to a backend" so you can copy the patterns into your own code.

How to run it (from the project root, where pyproject.toml lives):

    uv run fastapi dev src/warehouse_projekt/main.py

Then open the URL it prints, usually http://127.0.0.1:8000

The `fastapi dev` command reloads automatically when you save this file, which
makes experimenting very fast.

The page itself lives in the templates/ folder (templates/index.html) and is
rendered with Jinja2, so HTML stays out of this Python file.

NOTE: There is NO database code here. Every function in the "DATABASE LAYER"
section just returns fake data. Those are the exact places where you will later
paste your own mysqlx-connector queries. I left TODO comments to mark them.
"""

# `Path` lets us find the templates/ folder relative to this file, so the app
# works no matter where you run it from.
from pathlib import Path

# FastAPI is the web framework: it turns Python functions into HTTP endpoints.
from fastapi import FastAPI, Request

# HTMLResponse lets a route return an HTML document instead of JSON.
from fastapi.responses import HTMLResponse

# Jinja2Templates renders the .html files in the templates/ folder.
from fastapi.templating import Jinja2Templates

# BaseModel lets FastAPI read/validate JSON that the browser sends us.
# When a button sends {"prompt": "..."} we receive it as an object with
# a `.prompt` attribute.
from pydantic import BaseModel

# ---------------------------------------------------------------------------
# THE APP OBJECT
# ---------------------------------------------------------------------------
# `app` is the single object that ties everything together. It is what the
# `fastapi dev` command looks for. Keep the name `app`.
#
# `title` only shows up in the auto-generated docs at /docs.
app = FastAPI(title="Warehouse Projekt")


# ---------------------------------------------------------------------------
# DATABASE LAYER  (placeholders -- replace the bodies with your mysqlx code)
# ---------------------------------------------------------------------------
# Keeping database access in separate functions keeps your routes short and
# readable, and gives you exactly one place to add your real queries later.
#
# A typical real version would look something like (pseudo-code, do it yourself):
#
#     import mysqlx
#     session = mysqlx.get_session({...})
#     return session.sql("SELECT * FROM products").execute().fetch_all()
#
# For now these return hard-coded values so the example runs with zero setup.

def db_list_products() -> list[dict]:
    """Return all products from the warehouse."""
    # TODO: replace with your real mysqlx query.
    return [
        {"id": 1, "name": "Widget", "quantity": 10},
        {"id": 2, "name": "Gadget", "quantity": 0},
        {"id": 3, "name": "Sprocket", "quantity": 3},
    ]


def db_count_low_stock() -> int:
    """Count products whose quantity is low (e.g. below 5)."""
    # TODO: replace with "SELECT COUNT(*) ... WHERE quantity < 5".
    return 2


def db_search(term: str) -> list[dict]:
    """Find products whose name matches a search term."""
    # TODO: replace with a real query using a parameterised LIKE, e.g.
    #       "SELECT ... WHERE name LIKE %s" with a "%term%" parameter.
    return [{"id": 99, "name": f"Match for {term!r}", "quantity": 7}]


# ---------------------------------------------------------------------------
# REQUEST BODY MODEL
# ---------------------------------------------------------------------------
# This describes the JSON a "prompt" button sends to us.
# FastAPI automatically checks that the incoming JSON has a "prompt" field,
# and will return an error automatically if it is missing or not a string.

class PromptRequest(BaseModel):
    prompt: str


# ---------------------------------------------------------------------------
# TEMPLATES
# ---------------------------------------------------------------------------
# Instead of embedding a big HTML string in Python (awkward to read, and easy
# to break with a stray quote), the page now lives in templates/index.html and
# is rendered with Jinja2, which already ships with FastAPI.
#
# Jinja2Templates just points at the folder. We build the path from __file__
# so it works no matter which directory you launch the app from.
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

# The menu is defined here as DATA, not as HTML. Each entry is one top-level
# menu, and its "items" are the buttons grouped under it -- that group is the
# submenu. Adding a menu, or a button inside one, is just another dict here, so
# you never retype an endpoint in the HTML (and cannot mistype it).
#
# An item may also have a "prompt" key. If present, the template renders a text
# box next to the button and sends whatever is typed as {"prompt": ...}.
MENU = [
    {
        "title": "Products",
        "items": [
            {"label": "List products", "endpoint": "/api/list-products"},
            {"label": "Search", "endpoint": "/api/search", "prompt": "search term"},
        ],
    },
    {
        "title": "Stock",
        "items": [
            {"label": "Count low stock", "endpoint": "/api/low-stock-count"},
        ],
    },
]


# ---------------------------------------------------------------------------
# ROUTES
# ---------------------------------------------------------------------------
# A "route" is a URL + an HTTP method (GET, POST, ...) mapped to a function.
#   @app.get("/")            -> browser visiting "/" runs the function
#   @app.post("/api/...")    -> our JavaScript fetch() runs the function
#
# Returning a dict makes FastAPI automatically send it back as JSON.


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    """Render templates/index.html with the data it needs."""
    # `request` is required as the first argument to TemplateResponse.
    # The dict is the "context": the variables the template can use with {{ }}.
    return templates.TemplateResponse(
        request,
        "index.html",
        {"title": "Warehouse Control Panel", "menu": MENU},
    )


# --- Click-only endpoints ---------------------------------------------------
# These need no input: pressing the button is enough. They just run a query.

@app.post("/api/list-products")
def list_products():
    """Button: List products -> returns all rows."""
    rows = db_list_products()
    return {"action": "list-products", "rows": rows}


@app.post("/api/low-stock-count")
def low_stock_count():
    """Button: Count low stock -> returns a single number."""
    count = db_count_low_stock()
    return {"action": "low-stock-count", "count": count}


# --- Prompt endpoint --------------------------------------------------------
# This one receives the JSON body we declared in PromptRequest.
# FastAPI validates it and hands it to us as the `body` argument.

@app.post("/api/search")
def search(body: PromptRequest):
    """Button: Search -> uses the typed text as a query parameter."""
    rows = db_search(body.prompt)
    return {"action": "search", "term": body.prompt, "rows": rows}
