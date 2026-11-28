"""Serial-number device history (lookup and records)."""

from __future__ import annotations

from shared.db import _now, _row_to_dict, get_conn


def ensure_device_tables() -> None:
    conn = get_conn()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                serial_number TEXT UNIQUE NOT NULL,
                category TEXT DEFAULT '',
                brand_model TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS device_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id INTEGER NOT NULL,
                event_type TEXT NOT NULL,
                condition TEXT DEFAULT '',
                note TEXT DEFAULT '',
                recorded_by TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (device_id) REFERENCES devices(id)
            );
            """
        )
        conn.commit()
        seed_demo_devices(conn)
    finally:
        conn.close()


def normalize_serial(serial: str) -> str:
    return " ".join((serial or "").upper().replace("—", "-").split())


def seed_demo_devices(conn) -> None:
    count = conn.execute("SELECT COUNT(*) AS n FROM devices").fetchone()["n"]
    if count:
        return
    samples = [
        (
            "SN358791246",
            "Mobiles",
            "Redmi Note 10",
            [
                ("Registered", "", "First logged at Kothrud collection desk."),
                ("Photo check", "Usable", "Screen and battery OK. Suggested reuse."),
                ("Repair", "Better", "Charging port replaced at authorised shop."),
            ],
        ),
        (
            "LPT-A92-4410",
            "Laptops",
            "Dell Latitude 3490",
            [
                ("Registered", "", "Office return from Kothrud IT Park."),
                ("Photo check", "Trash", "Motherboard damage. Recycle only."),
                ("Pickup", "Trash", "Listed for dealer pickup."),
                ("Collected", "Trash", "Collected by Suresh Scrap."),
            ],
        ),
        (
            "TV-SAM-8821",
            "TVs",
            "Samsung 32-inch LED",
            [
                ("Registered", "", "Household drop-off, Market Yard."),
                ("Photo check", "Better", "No display; panel may have salvage value."),
            ],
        ),
    ]
    now = _now()
    for serial, category, brand, events in samples:
        cur = conn.execute(
            """INSERT INTO devices (serial_number, category, brand_model, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?)""",
            (serial, category, brand, now, now),
        )
        device_id = cur.lastrowid
        for event_type, condition, note in events:
            conn.execute(
                """INSERT INTO device_records
                   (device_id, event_type, condition, note, recorded_by, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (device_id, event_type, condition, note, "Demo desk", now),
            )
    conn.commit()


def get_device(serial: str) -> dict | None:
    sn = normalize_serial(serial)
    if not sn:
        return None
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM devices WHERE serial_number = ?", (sn,)
        ).fetchone()
        return _row_to_dict(row)
    finally:
        conn.close()


def get_or_create_device(serial: str, category: str = "", brand_model: str = "") -> dict:
    sn = normalize_serial(serial)
    existing = get_device(sn)
    if existing:
        return existing
    conn = get_conn()
    try:
        now = _now()
        conn.execute(
            """INSERT INTO devices (serial_number, category, brand_model, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?)""",
            (sn, category or "", brand_model or "", now, now),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM devices WHERE serial_number = ?", (sn,)).fetchone()
        return _row_to_dict(row)
    finally:
        conn.close()


def list_device_records(serial: str) -> list[dict]:
    device = get_device(serial)
    if not device:
        return []
    conn = get_conn()
    try:
        rows = conn.execute(
            """SELECT * FROM device_records WHERE device_id = ? ORDER BY created_at DESC, id DESC""",
            (device["id"],),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def add_device_record(
    serial: str,
    event_type: str,
    condition: str = "",
    note: str = "",
    recorded_by: str = "",
    category: str = "",
    brand_model: str = "",
) -> tuple[dict | None, str | None]:
    sn = normalize_serial(serial)
    if not sn:
        return None, "Enter a serial number first."
    device = get_or_create_device(sn, category=category, brand_model=brand_model)
    conn = get_conn()
    try:
        now = _now()
        if category or brand_model:
            conn.execute(
                """UPDATE devices SET category = COALESCE(NULLIF(?, ''), category),
                   brand_model = COALESCE(NULLIF(?, ''), brand_model), updated_at = ?
                   WHERE id = ?""",
                (category, brand_model, now, device["id"]),
            )
        else:
            conn.execute("UPDATE devices SET updated_at = ? WHERE id = ?", (now, device["id"]))
        conn.execute(
            """INSERT INTO device_records
               (device_id, event_type, condition, note, recorded_by, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (device["id"], event_type, condition or "", note or "", recorded_by or "", now),
        )
        conn.commit()
        return get_device(sn), None
    finally:
        conn.close()
