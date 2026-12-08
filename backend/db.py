"""SQLite helpers shared by the CLI script (backend.py) and the web API (app.py)."""

import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "database" / "safehouse.db"


def connect():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"{DB_PATH} not found. Create it first: cd database && python init_db.py"
        )
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def find_vehicle(conn, plate_text):
    return conn.execute(
        "SELECT id, license_plate, brand_model, status FROM vehicles WHERE license_plate = ?",
        (plate_text,),
    ).fetchone()


def log_detection(conn, plate_text, img_path, direction="in", checkpoint_id=None, user_id=None):
    """Store one pass in detection_logs and return a summary of the decision."""
    vehicle = find_vehicle(conn, plate_text) if plate_text else None

    if not plate_text:
        match_status = "unreadable"
    elif vehicle:
        match_status = "registered"
    else:
        match_status = "unregistered"

    access_granted = bool(vehicle) and vehicle["status"] == "active"

    cursor = conn.execute(
        """
        INSERT INTO detection_logs
        (checkpoint_id, user_id, direction, recognized_plate, vehicle_id, match_status, photo_path)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (checkpoint_id, user_id, direction, plate_text, vehicle["id"] if vehicle else None,
         match_status, str(img_path)),
    )
    conn.commit()

    return {
        "log_id": cursor.lastrowid,
        "plate": plate_text,
        "match_status": match_status,
        "vehicle_status": vehicle["status"] if vehicle else None,
        "brand_model": vehicle["brand_model"] if vehicle else None,
        "access_granted": access_granted,
    }


def recent_logs(conn, limit=20):
    rows = conn.execute(
        """
        SELECT l.id, l.timestamp, l.direction, l.recognized_plate, l.match_status,
               v.brand_model, v.status AS vehicle_status
        FROM detection_logs l
        LEFT JOIN vehicles v ON v.id = l.vehicle_id
        ORDER BY l.id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    return [dict(r) for r in rows]


def add_vehicle(conn, plate_text, brand_model=None, status="active"):
    cursor = conn.execute(
        "INSERT INTO vehicles (license_plate, brand_model, status) VALUES (?, ?, ?)",
        (plate_text, brand_model, status),
    )
    conn.commit()
    return cursor.lastrowid


def list_vehicles(conn):
    rows = conn.execute(
        "SELECT id, license_plate, brand_model, status FROM vehicles ORDER BY license_plate"
    ).fetchall()
    return [dict(r) for r in rows]
