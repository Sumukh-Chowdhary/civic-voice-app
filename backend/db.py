"""SQLite persistence layer for CivicVoice.

Two tables:
  * complaints - submitted civic complaints with a unique reference id
  * sessions   - per-session conversation state (stage + draft) so the
                 dialogue survives process/container restarts

Database location comes from SQLITE_DB_PATH (docker-compose sets it to
/data/civic.db). Defaults to ./civic.db locally. Parent directories are
created automatically.
"""

import json
import os
import secrets
import sqlite3
import threading
from datetime import datetime, timedelta, timezone

DEFAULT_DB_PATH = os.getenv("SQLITE_DB_PATH", "./civic.db")

# Civic categories (exact labels) and automatic department mapping.
CATEGORIES = {
    "Garbage Collection": "Sanitation Department",
    "Blocked Drainage": "Stormwater & Drainage Wing",
    "Damaged Road": "Roads & Buildings Dept",
    "Broken Streetlight": "Electrical & Streetlight Wing",
    "Water Supply": "Municipal Water Works",
    "Other": "General Civic Cell",
}

COMPLAINT_STATUSES = ["Submitted", "Assigned", "In Progress", "Resolved"]
REFERENCE_PREFIX = "CIV-2026-"

CONVERSATION_STAGES = [
    "START",
    "CONFIRM_ISSUE",
    "ASK_LOCATION",
    "ASK_DURATION",
    "ASK_DETAILS",
    "CONFIRM_SUBMIT",
    "SUBMITTED",
]

EMPTY_DRAFT = {
    "category": None,
    "department": None,
    "location": None,
    "duration": None,
    "details": None,
}

_lock = threading.RLock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE,
    mobile TEXT UNIQUE,
    password_hash TEXT NOT NULL DEFAULT '',
    role TEXT NOT NULL DEFAULT 'citizen',
    display_lang TEXT NOT NULL DEFAULT 'en',
    voice_langs_json TEXT NOT NULL DEFAULT '["en"]',
    global_voice_lang INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS auth_tokens (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS complaints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reference_id TEXT UNIQUE NOT NULL,
    category TEXT NOT NULL,
    department TEXT NOT NULL,
    location TEXT,
    duration TEXT,
    details TEXT,
    language TEXT NOT NULL DEFAULT 'en',
    status TEXT NOT NULL DEFAULT 'Submitted',
    user_id INTEGER,
    meta_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    user_id INTEGER,
    stage TEXT NOT NULL DEFAULT 'START',
    language TEXT NOT NULL DEFAULT 'en',
    draft_json TEXT NOT NULL DEFAULT '{}',
    updated_at TEXT NOT NULL
);
"""

# Realistic Indian civic demo complaints (Guntur / Vijayawada / Hyderabad wards).
SEED_COMPLAINTS = [
    {
        "reference_id": REFERENCE_PREFIX + "0001",
        "category": "Blocked Drainage",
        "department": CATEGORIES["Blocked Drainage"],
        "location": "Ring Road, Guntur Ward 12",
        "duration": "since last week",
        "details": "Drain water overflowing onto the main road after rain; foul smell.",
        "language": "en",
        "status": "In Progress",
        "created_at": "2026-01-10T09:30:00+00:00",
    },
    {
        "reference_id": REFERENCE_PREFIX + "0002",
        "category": "Broken Streetlight",
        "department": CATEGORIES["Broken Streetlight"],
        "location": "MG Road junction, Vijayawada",
        "duration": "4 days",
        "details": "Two streetlight poles not working; area is dark at night.",
        "language": "en",
        "status": "Assigned",
        "created_at": "2026-01-12T18:45:00+00:00",
    },
    {
        "reference_id": REFERENCE_PREFIX + "0003",
        "category": "Damaged Road",
        "department": CATEGORIES["Damaged Road"],
        "location": "Banjara Hills Road No. 12, Hyderabad",
        "duration": "3 weeks",
        "details": "Large potholes damaging vehicles; speed breaker broken.",
        "language": "en",
        "status": "Resolved",
        "created_at": "2026-01-05T07:50:00+00:00",
    },
]


def db_path():
    return os.getenv("SQLITE_DB_PATH", DEFAULT_DB_PATH)


def _connect():
    path = db_path()
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _utcnow():
    return datetime.now(timezone.utc).isoformat()


def _ensure_columns(conn, table, col_defs):
    existing = {r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}
    for col, ddl in col_defs.items():
        if col not in existing:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}")


def init_db():
    """Create schema, apply flexible migrations, and seed demo records."""
    with _lock, _connect() as conn:
        conn.executescript(SCHEMA)
        _ensure_columns(conn, "users", {
            "display_lang": "TEXT NOT NULL DEFAULT 'en'",
            "voice_langs_json": "TEXT NOT NULL DEFAULT '[\"en\"]'",
            "global_voice_lang": "INTEGER NOT NULL DEFAULT 0",
            "updated_at": "TEXT NOT NULL DEFAULT ''",
        })
        _ensure_columns(conn, "complaints", {
            "user_id": "INTEGER",
            "meta_json": "TEXT NOT NULL DEFAULT '{}'",
            "updated_at": "TEXT NOT NULL DEFAULT ''",
        })
        _ensure_columns(conn, "sessions", {
            "user_id": "INTEGER",
        })
        now = _utcnow()
        # Ensure default citizen user Sumukh exists (10-digit mobile)
        existing_sumukh = conn.execute(
            "SELECT id FROM users WHERE mobile = ?", ("7382452220",)
        ).fetchone()
        if not existing_sumukh:
            conn.execute(
                """
                INSERT INTO users (name, email, mobile, password_hash, role, created_at, updated_at)
                VALUES (?, ?, ?, ?, 'citizen', ?, ?)
                """,
                ("Sumukh", None, "7382452220", "vmts2006", now, now),
            )
        else:
            conn.execute(
                "UPDATE users SET name = ?, password_hash = ?, updated_at = ? WHERE mobile = ?",
                ("Sumukh", "vmts2006", now, "7382452220"),
            )
        count = conn.execute("SELECT COUNT(*) FROM complaints").fetchone()[0]
        if count == 0:
            conn.executemany(
                """
                INSERT INTO complaints
                    (reference_id, category, department, location, duration,
                     details, language, status, created_at)
                VALUES
                    (:reference_id, :category, :department, :location, :duration,
                     :details, :language, :status, :created_at)
                """,
                SEED_COMPLAINTS,
            )
        conn.commit()


# --------------------------------------------------------------------------
# Complaints
# --------------------------------------------------------------------------

def _complaint_row_to_dict(row):
    return {
        "id": row["id"],
        "reference_id": row["reference_id"],
        "category": row["category"],
        "department": row["department"],
        "location": row["location"],
        "duration": row["duration"],
        "details": row["details"],
        "language": row["language"],
        "status": row["status"],
        "user_id": row["user_id"],
        "created_at": row["created_at"],
    }


def _next_reference_id(conn):
    """Next unique CIV-2026-XXXX reference (4-digit number)."""
    rows = conn.execute(
        "SELECT reference_id FROM complaints WHERE reference_id LIKE ?",
        (REFERENCE_PREFIX + "%",),
    ).fetchall()
    highest = 0
    for row in rows:
        suffix = row["reference_id"][len(REFERENCE_PREFIX):]
        if suffix.isdigit():
            highest = max(highest, int(suffix))
    return REFERENCE_PREFIX + str(highest + 1).zfill(4)


def create_complaint(category, department, location, duration, details,
                     language="en", status="Submitted", user_id=None):
    """Insert a complaint and return the saved record."""
    if category not in CATEGORIES:
        category = "Other"
    if department not in CATEGORIES.values():
        department = CATEGORIES[category]
    with _lock, _connect() as conn:
        # Retry in the (unlikely) event two inserts race for the same id.
        for _ in range(5):
            reference_id = _next_reference_id(conn)
            try:
                conn.execute(
                    """
                    INSERT INTO complaints
                        (reference_id, category, department, location, duration,
                         details, language, status, user_id, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        reference_id,
                        category,
                        department,
                        location,
                        duration,
                        details,
                        language or "en",
                        status or "Submitted",
                        user_id,
                        _utcnow(),
                    ),
                )
                conn.commit()
                break
            except sqlite3.IntegrityError:
                conn.rollback()
        row = conn.execute(
            "SELECT * FROM complaints WHERE reference_id = ?", (reference_id,)
        ).fetchone()
        return _complaint_row_to_dict(row)


def list_complaints(user_id=None, active_only=False):
    """List complaints newest first, optionally filtered by user_id or active status."""
    clauses = []
    params = []
    if user_id is not None:
        clauses.append("user_id = ?")
        params.append(user_id)
    if active_only:
        clauses.append("status != 'Resolved'")
    where_sql = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    with _lock, _connect() as conn:
        rows = conn.execute(
            f"SELECT * FROM complaints {where_sql} ORDER BY created_at DESC, id DESC",
            tuple(params),
        ).fetchall()
    return [_complaint_row_to_dict(r) for r in rows]


def get_complaint(reference_id):
    """Case-insensitive lookup by reference id; None if missing."""
    if not reference_id:
        return None
    with _lock, _connect() as conn:
        row = conn.execute(
            "SELECT * FROM complaints WHERE UPPER(reference_id) = UPPER(?)",
            (reference_id.strip(),),
        ).fetchone()
    return _complaint_row_to_dict(row) if row else None


def latest_complaint():
    """Most recently created complaint (used for voice status lookup)."""
    with _lock, _connect() as conn:
        row = conn.execute(
            "SELECT * FROM complaints ORDER BY created_at DESC, id DESC LIMIT 1"
        ).fetchone()
    return _complaint_row_to_dict(row) if row else None


def update_complaint_status(reference_id, status):
    """Update status; returns updated record or None if not found."""
    if status not in COMPLAINT_STATUSES:
        raise ValueError(
            "Invalid status. Must be one of: " + ", ".join(COMPLAINT_STATUSES)
        )
    with _lock, _connect() as conn:
        cur = conn.execute(
            "UPDATE complaints SET status = ? WHERE UPPER(reference_id) = UPPER(?)",
            (status, reference_id.strip()),
        )
        conn.commit()
        if cur.rowcount == 0:
            return None
        row = conn.execute(
            "SELECT * FROM complaints WHERE UPPER(reference_id) = UPPER(?)",
            (reference_id.strip(),),
        ).fetchone()
    return _complaint_row_to_dict(row)


# --------------------------------------------------------------------------
# Sessions
# --------------------------------------------------------------------------

def get_session(session_id):
    """Return session dict; creates a fresh START session if unknown."""
    with _lock, _connect() as conn:
        row = conn.execute(
            "SELECT * FROM sessions WHERE session_id = ?", (session_id,)
        ).fetchone()
        if row is None:
            session = {
                "session_id": session_id,
                "stage": "START",
                "language": "en",
                "draft": dict(EMPTY_DRAFT),
            }
            _save_session_conn(conn, session)
            conn.commit()
            return session
        try:
            draft = json.loads(row["draft_json"] or "{}")
        except (ValueError, TypeError):
            draft = {}
        merged = dict(EMPTY_DRAFT)
        merged.update(draft)
        return {
            "session_id": row["session_id"],
            "stage": row["stage"] or "START",
            "language": row["language"] or "en",
            "draft": merged,
        }


def _save_session_conn(conn, session):
    conn.execute(
        """
        INSERT INTO sessions (session_id, stage, language, draft_json, updated_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(session_id) DO UPDATE SET
            stage = excluded.stage,
            language = excluded.language,
            draft_json = excluded.draft_json,
            updated_at = excluded.updated_at
        """,
        (
            session["session_id"],
            session["stage"],
            session["language"],
            json.dumps(session["draft"], ensure_ascii=False),
            _utcnow(),
        ),
    )


def save_session(session):
    with _lock, _connect() as conn:
        _save_session_conn(conn, session)
        conn.commit()


def reset_session(session_id):
    """Reset session back to START with an empty draft."""
    session = {
        "session_id": session_id,
        "stage": "START",
        "language": "en",
        "draft": dict(EMPTY_DRAFT),
    }
    save_session(session)
    return session


# --------------------------------------------------------------------------
# Users & Auth Tokens (normal citizen users)
# --------------------------------------------------------------------------

def _user_row_to_dict(row):
    keys = row.keys() if hasattr(row, "keys") else []
    try:
        voice_langs = json.loads(row["voice_langs_json"]) if "voice_langs_json" in keys else ["en"]
    except (ValueError, TypeError):
        voice_langs = ["en"]
    return {
        "id": row["id"],
        "name": row["name"],
        "email": row["email"],
        "mobile": row["mobile"],
        "role": row["role"],
        "display_lang": row["display_lang"] if "display_lang" in keys else "en",
        "voice_langs": voice_langs,
        "global_voice_lang": bool(row["global_voice_lang"]) if "global_voice_lang" in keys else False,
        "created_at": row["created_at"],
    }


def create_user(name, password_hash="", email=None, mobile=None):
    """Register a normal citizen user with unique email and/or 10-digit mobile."""
    if not email and not mobile:
        raise ValueError("Either a 10-digit mobile number or an email address is required.")
    now = _utcnow()
    with _lock, _connect() as conn:
        if email:
            existing = conn.execute(
                "SELECT id FROM users WHERE LOWER(email) = LOWER(?)", (email,)
            ).fetchone()
            if existing:
                raise FileExistsError("An account with this email already exists.")
        if mobile:
            existing = conn.execute(
                "SELECT id FROM users WHERE mobile = ?", (mobile,)
            ).fetchone()
            if existing:
                raise FileExistsError("An account with this mobile number already exists.")
        try:
            cur = conn.execute(
                """
                INSERT INTO users (name, email, mobile, password_hash, role, created_at, updated_at)
                VALUES (?, ?, ?, ?, 'citizen', ?, ?)
                """,
                (name, email, mobile, password_hash or "", now, now),
            )
            conn.commit()
        except sqlite3.IntegrityError as exc:
            conn.rollback()
            raise FileExistsError("An account with this email or mobile already exists.") from exc
        row = conn.execute(
            "SELECT * FROM users WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
        return _user_row_to_dict(row)


def find_user_by_identifier(kind, value):
    """Return full user row (including password_hash) by email or mobile."""
    with _lock, _connect() as conn:
        if kind == "email":
            row = conn.execute(
                "SELECT * FROM users WHERE LOWER(email) = LOWER(?)", (value,)
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT * FROM users WHERE mobile = ?", (value,)
            ).fetchone()
    return dict(row) if row else None


def create_auth_token(user_id, ttl_days=7):
    """Issue a bearer token valid for ttl_days."""
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    expires = now + timedelta(days=ttl_days)
    with _lock, _connect() as conn:
        conn.execute(
            """
            INSERT INTO auth_tokens (token, user_id, created_at, expires_at)
            VALUES (?, ?, ?, ?)
            """,
            (token, user_id, now.isoformat(), expires.isoformat()),
        )
        conn.commit()
    return token


def get_user_by_token(token):
    """Return sanitized user dict for a valid, non-expired token, else None."""
    if not token:
        return None
    with _lock, _connect() as conn:
        row = conn.execute(
            """
            SELECT u.*, t.expires_at
            FROM auth_tokens t
            JOIN users u ON u.id = t.user_id
            WHERE t.token = ?
            """,
            (token,),
        ).fetchone()
        if row is None:
            return None
        try:
            expires_at = datetime.fromisoformat(row["expires_at"])
        except (ValueError, TypeError):
            expires_at = None
        if expires_at is None or expires_at <= datetime.now(timezone.utc):
            conn.execute("DELETE FROM auth_tokens WHERE token = ?", (token,))
            conn.commit()
            return None
        return _user_row_to_dict(row)


def revoke_auth_token(token):
    if not token:
        return
    with _lock, _connect() as conn:
        conn.execute("DELETE FROM auth_tokens WHERE token = ?", (token,))
        conn.commit()
