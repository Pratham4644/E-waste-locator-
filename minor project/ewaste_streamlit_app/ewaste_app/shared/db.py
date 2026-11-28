"""SQLite persistence for users and e-waste listings."""

from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
DB_PATH = APP_DIR / "data" / "ewaste.db"

CHECKLIST_ITEMS = [
    "Laptops",
    "Mobiles",
    "Wires",
    "TVs",
    "Appliances",
]
CATEGORIES = CHECKLIST_ITEMS + [
    "Batteries",
    "Cables",
    "Monitors",
    "Large appliances",
    "Other",
]

ROLES = ("resident", "dealer", "government")
STATUSES = ("available", "reserved", "collected")


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"{salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        salt, _ = stored.split("$", 1)
    except ValueError:
        return False
    return hash_password(password, salt) == stored


def get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _row_to_dict(row: sqlite3.Row | None) -> dict | None:
    if row is None:
        return None
    return dict(row)


def init_db() -> None:
    conn = get_conn()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                name TEXT NOT NULL,
                phone TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS listings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                poster_name TEXT NOT NULL,
                poster_phone TEXT DEFAULT '',
                address TEXT DEFAULT '',
                lat REAL NOT NULL,
                lon REAL NOT NULL,
                items_json TEXT NOT NULL,
                total_weight_kg REAL NOT NULL,
                primary_category TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'available',
                claimed_by INTEGER,
                created_at TEXT NOT NULL,
                claimed_at TEXT,
                collected_at TEXT,
                photo_path TEXT DEFAULT '',
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (claimed_by) REFERENCES users(id)
            );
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
        _migrate_schema(conn)
        seed_demo_data(conn)
        ensure_demo_accounts(conn)
    finally:
        conn.close()


def _migrate_schema(conn: sqlite3.Connection) -> None:
    cols = {row[1] for row in conn.execute("PRAGMA table_info(listings)").fetchall()}
    if "photo_path" not in cols:
        conn.execute("ALTER TABLE listings ADD COLUMN photo_path TEXT DEFAULT ''")
    conn.execute("UPDATE listings SET status = 'reserved' WHERE status = 'claimed'")
    conn.commit()


def seed_demo_data(conn: sqlite3.Connection) -> None:
    count = conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"]
    if count:
        return

    demo_users = [
        ("resident", "demo123", "resident", "Ananya Resident", "9876500001"),
        ("ananya", "demo123", "resident", "Ananya Shah", "9876500002"),
        ("rahul", "demo123", "resident", "Rahul Patil", "9876500003"),
        ("office", "demo123", "resident", "Kothrud IT Park", "9876500004"),
        ("dealer", "demo123", "dealer", "Suresh Scrap", "9876500099"),
        ("govt", "demo123", "government", "Municipal E-Waste Cell", "020-26000000"),
    ]
    user_ids = {}
    for username, password, role, name, phone in demo_users:
        cur = conn.execute(
            """INSERT INTO users (username, password_hash, role, name, phone, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (username, hash_password(password), role, name, phone, _now()),
        )
        user_ids[username] = cur.lastrowid

    # Clustered around Pune so heatmap + marker counts are visible.
    samples = [
        (user_ids["ananya"], "Ananya Shah", "9876500002", "Lane 3, Market Yard, Pune",
         18.5018, 73.8612, [{"category": "Monitors", "description": "Broken 24-inch monitor", "quantity": 1, "weight_kg": 4.5}]),
        (user_ids["ananya"], "Ananya Shah", "9876500002", "Gultekdi, Market Yard, Pune",
         18.5009, 73.8601, [{"category": "Mobiles", "description": "Old Android phones", "quantity": 2, "weight_kg": 0.4}]),
        (user_ids["rahul"], "Rahul Patil", "9876500003", "Market Yard Road, Pune",
         18.5026, 73.8624, [{"category": "Cables", "description": "Mixed charging cables", "quantity": 1, "weight_kg": 5.0}]),
        (user_ids["rahul"], "Rahul Patil", "9876500003", "Near Flower Market, Market Yard",
         18.5011, 73.8630, [{"category": "Batteries", "description": "Laptop + UPS batteries", "quantity": 6, "weight_kg": 8.0}]),
        (user_ids["office"], "Kothrud IT Park", "9876500004", "Office dump, Market Yard",
         18.5033, 73.8596, [{"category": "Laptops", "description": "Dead office laptops", "quantity": 4, "weight_kg": 9.0}]),
        (user_ids["resident"], "Ananya Resident", "9876500001", "Shop 12, Market Yard",
         18.5004, 73.8618, [{"category": "Large appliances", "description": "Old microwave", "quantity": 1, "weight_kg": 12.0}]),
        (user_ids["office"], "Kothrud IT Park", "9876500004", "Back gate, Market Yard",
         18.5020, 73.8641, [{"category": "Other", "description": "Keyboards and mice", "quantity": 10, "weight_kg": 3.5}]),
        (user_ids["ananya"], "Ananya Shah", "9876500002", "Woodland, Market Yard",
         18.4998, 73.8592, [{"category": "Monitors", "description": "CRT + LCD mix", "quantity": 3, "weight_kg": 18.0}]),
        (user_ids["rahul"], "Rahul Patil", "9876500003", "Paud Road, Kothrud, Pune",
         18.5074, 73.8077, [{"category": "Mobiles", "description": "2 old phones", "quantity": 2, "weight_kg": 0.5}]),
        (user_ids["office"], "Kothrud IT Park", "9876500004", "Karve Nagar, Kothrud",
         18.4966, 73.8212, [{"category": "Laptops", "description": "Broken laptop + charger", "quantity": 1, "weight_kg": 2.2}]),
        (user_ids["resident"], "Ananya Resident", "9876500001", "Kothrud Depot, Pune",
         18.5099, 73.8134, [{"category": "Cables", "description": "5 kg network cables", "quantity": 1, "weight_kg": 5.0}]),
        (user_ids["ananya"], "Ananya Shah", "9876500002", "Magarpatta Road, Hadapsar",
         18.5089, 73.9260, [{"category": "Large appliances", "description": "Old television", "quantity": 1, "weight_kg": 14.0}]),
        (user_ids["rahul"], "Rahul Patil", "9876500003", "Amanora, Hadapsar",
         18.5194, 73.9342, [{"category": "Batteries", "description": "Power bank scrap", "quantity": 8, "weight_kg": 2.5}]),
        (user_ids["office"], "Kothrud IT Park", "9876500004", "Viman Nagar, Pune",
         18.5679, 73.9143, [{"category": "Monitors", "description": "Office monitors", "quantity": 2, "weight_kg": 7.0}]),
        (user_ids["resident"], "Ananya Resident", "9876500001", "Hinjewadi Phase 1",
         18.5913, 73.7389, [{"category": "Laptops", "description": "3 dead laptops", "quantity": 3, "weight_kg": 6.5}]),
        (user_ids["ananya"], "Ananya Shah", "9876500002", "Shivajinagar, Pune",
         18.5308, 73.8472, [{"category": "Other", "description": "Printer + cartridges", "quantity": 1, "weight_kg": 8.0}]),
    ]

    for user_id, name, phone, address, lat, lon, items in samples:
        _insert_listing(conn, user_id, name, phone, address, lat, lon, items, "available")
    conn.commit()


def ensure_demo_accounts(conn: sqlite3.Connection) -> None:
    """Add newer demo roles (e.g. government) to databases created before that role existed."""
    extras = [
        ("govt", "demo123", "government", "Municipal E-Waste Cell", "020-26000000"),
    ]
    for username, password, role, name, phone in extras:
        exists = conn.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone()
        if exists:
            continue
        conn.execute(
            """INSERT INTO users (username, password_hash, role, name, phone, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (username, hash_password(password), role, name, phone, _now()),
        )
    conn.commit()


def normalize_serial(serial: str) -> str:
    return " ".join((serial or "").upper().replace("—", "-").split())


def seed_demo_devices(conn: sqlite3.Connection) -> None:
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


def listing_stats() -> dict:
    conn = get_conn()
    try:
        rows = conn.execute(
            """SELECT status, COUNT(*) AS n, COALESCE(SUM(total_weight_kg), 0) AS kg
               FROM listings GROUP BY status"""
        ).fetchall()
    finally:
        conn.close()
    out = {"available": {"n": 0, "kg": 0.0}, "reserved": {"n": 0, "kg": 0.0}, "collected": {"n": 0, "kg": 0.0}}
    for row in rows:
        key = "reserved" if row["status"] in ("claimed", "reserved") else row["status"]
        if key not in out:
            continue
        out[key] = {"n": int(row["n"]), "kg": round(float(row["kg"]), 1)}
    return out


def _insert_listing(
    conn,
    user_id,
    name,
    phone,
    address,
    lat,
    lon,
    items,
    status,
    claimed_by=None,
    total_weight_kg=None,
    photo_path="",
):
    total = round(float(total_weight_kg if total_weight_kg is not None else sum(float(i.get("weight_kg") or 0) for i in items)), 2)
    primary = items[0]["category"] if items else "Other"
    conn.execute(
        """INSERT INTO listings
           (user_id, poster_name, poster_phone, address, lat, lon, items_json,
            total_weight_kg, primary_category, status, claimed_by, created_at, photo_path)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            user_id, name, phone or "", address or "", float(lat), float(lon),
            json.dumps(items), total, primary, status, claimed_by, _now(), photo_path or "",
        ),
    )


def create_user(username: str, password: str, role: str, name: str, phone: str = "") -> tuple[dict | None, str | None]:
    username = username.strip().lower()
    name = name.strip()
    if not username or not password or not name:
        return None, "Username, password, and name are required."
    if role not in ROLES:
        return None, "Choose Seller or Scrap Dealer."
    if len(password) < 4:
        return None, "Password must be at least 4 characters."
    conn = get_conn()
    try:
        conn.execute(
            """INSERT INTO users (username, password_hash, role, name, phone, created_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (username, hash_password(password), role, name, phone.strip(), _now()),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        return public_user(_row_to_dict(row)), None
    except sqlite3.IntegrityError:
        return None, "That username is already taken."
    finally:
        conn.close()


def authenticate(username: str, password: str) -> tuple[dict | None, str | None]:
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username.strip().lower(),)
        ).fetchone()
    finally:
        conn.close()
    user = _row_to_dict(row)
    if not user or not verify_password(password, user["password_hash"]):
        return None, "Invalid username or password."
    return public_user(user), None


def public_user(user: dict | None) -> dict | None:
    if not user:
        return None
    return {
        "id": user["id"],
        "username": user["username"],
        "role": user["role"],
        "name": user["name"],
        "phone": user.get("phone") or "",
    }


def listing_from_row(row) -> dict:
    data = dict(row)
    try:
        items = json.loads(data.get("items_json") or "[]")
    except json.JSONDecodeError:
        items = []
    data["items"] = items
    data["item_count"] = sum(int(i.get("quantity") or 1) for i in items)
    data["categories"] = sorted({i.get("category", "Other") for i in items})
    data["photo_path"] = data.get("photo_path") or ""
    if data.get("status") == "claimed":
        data["status"] = "reserved"
    return data


def save_listing_photo(listing_id: int, uploaded) -> str:
    uploads = APP_DIR / "data" / "uploads"
    uploads.mkdir(parents=True, exist_ok=True)
    suffix = Path(getattr(uploaded, "name", "") or "").suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png", ".webp"}:
        suffix = ".jpg"
    dest = uploads / f"{listing_id}{suffix}"
    data = uploaded.getvalue() if hasattr(uploaded, "getvalue") else uploaded.read()
    dest.write_bytes(data)
    return str(dest.relative_to(APP_DIR)).replace("\\", "/")


def create_listing(
    user: dict,
    address: str,
    lat: float,
    lon: float,
    items: list[dict],
    total_weight_kg: float | None = None,
    photo=None,
) -> tuple[dict | None, str | None]:
    if not items:
        return None, "Select at least one item type."
    if lat is None or lon is None:
        return None, "Pin your location on the map first."
    conn = get_conn()
    try:
        _insert_listing(
            conn, user["id"], user["name"], user.get("phone") or "",
            address, lat, lon, items, "available",
            total_weight_kg=total_weight_kg,
        )
        conn.commit()
        row = conn.execute("SELECT * FROM listings WHERE id = last_insert_rowid()").fetchone()
        listing = listing_from_row(row)
        if photo is not None:
            photo_path = save_listing_photo(listing["id"], photo)
            conn.execute("UPDATE listings SET photo_path = ? WHERE id = ?", (photo_path, listing["id"]))
            conn.commit()
            listing["photo_path"] = photo_path
        return listing, None
    finally:
        conn.close()


def get_listing(listing_id: int) -> dict | None:
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM listings WHERE id = ?", (listing_id,)).fetchone()
        return listing_from_row(row) if row else None
    finally:
        conn.close()


def list_listings(
    status: str | None = "available",
    category: str | None = None,
    poster_id: int | None = None,
    claimed_by: int | None = None,
) -> list[dict]:
    sql = "SELECT * FROM listings WHERE 1=1"
    params: list = []
    if status:
        sql += " AND status = ?"
        params.append(status)
    if poster_id:
        sql += " AND user_id = ?"
        params.append(poster_id)
    if claimed_by:
        sql += " AND claimed_by = ?"
        params.append(claimed_by)
    sql += " ORDER BY created_at DESC"
    conn = get_conn()
    try:
        rows = [listing_from_row(r) for r in conn.execute(sql, params)]
    finally:
        conn.close()
    if category and category != "All":
        rows = [r for r in rows if category in r.get("categories", [])]
    return rows


def claim_listing(listing_id: int, dealer: dict) -> tuple[bool, str]:
    if dealer.get("role") != "dealer":
        return False, "Only scrap dealers can claim pickups."
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM listings WHERE id = ?", (listing_id,)).fetchone()
        if not row:
            return False, "Listing not found."
        if row["status"] != "available":
            return False, "This listing is no longer available."
        conn.execute(
            "UPDATE listings SET status = 'reserved', claimed_by = ?, claimed_at = ? WHERE id = ?",
            (dealer["id"], _now(), listing_id),
        )
        conn.commit()
        return True, "Pickup reserved. Use Get Directions, then mark it Collected when done."
    finally:
        conn.close()


def collect_listing(listing_id: int, dealer: dict) -> tuple[bool, str]:
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM listings WHERE id = ?", (listing_id,)).fetchone()
        if not row:
            return False, "Listing not found."
        if row["status"] not in ("reserved", "claimed") or row["claimed_by"] != dealer["id"]:
            return False, "You can only collect pickups you reserved."
        conn.execute(
            "UPDATE listings SET status = 'collected', collected_at = ? WHERE id = ?",
            (_now(), listing_id),
        )
        conn.commit()
        return True, "Marked as collected. This pin is now hidden from the public map."
    finally:
        conn.close()


def dealer_active_pickups(dealer_id: int) -> list[dict]:
    reserved = list_listings(status="reserved", claimed_by=dealer_id)
    legacy = list_listings(status="claimed", claimed_by=dealer_id)
    seen = {row["id"] for row in reserved}
    return reserved + [row for row in legacy if row["id"] not in seen]


def resident_listings(user_id: int) -> list[dict]:
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM listings WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,),
        ).fetchall()
        return [listing_from_row(r) for r in rows]
    finally:
        conn.close()
