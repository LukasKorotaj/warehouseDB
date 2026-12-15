import json
import os
from pathlib import Path
import mysql.connector

ROOT = Path(__file__).resolve().parent

def connect(database="WarehouseDB"):
    path = ROOT / "config.json"
    if not path.exists():
        raise RuntimeError("No config.json file!")
    config = json.loads(path.read_text(encoding="utf-8"))
    user_key, password_key = ("user", "password")
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", config["host"]),
        port=int(os.getenv("DB_PORT", config["port"])),
        user=os.getenv("DB_USER", config[user_key]),
        password=os.getenv("DB_PASSWORD", config[password_key]),
        database=database,
        autocommit=False,
        connection_timeout=5,
    )
