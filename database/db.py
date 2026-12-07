import sqlite3
from contextlib import contextmanager
import config

@contextmanager
def get_connection():
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db():
    with get_connection() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY, name TEXT NOT NULL,
            whatsapp_number TEXT UNIQUE, birthday_month INTEGER, birthday_day INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP, last_visit_at TEXT,
            total_visits INTEGER NOT NULL DEFAULT 0,
            marketing_consent INTEGER NOT NULL DEFAULT 0 CHECK(marketing_consent IN (0,1)));
        CREATE TABLE IF NOT EXISTS restaurant_tables (id INTEGER PRIMARY KEY, capacity INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS reservations (
            id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
            table_id INTEGER NOT NULL REFERENCES restaurant_tables(id), party_size INTEGER NOT NULL,
            start_time TEXT NOT NULL, end_time TEXT NOT NULL, status TEXT DEFAULT 'confirmed',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS coupons (
            id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
            code TEXT UNIQUE NOT NULL, kind TEXT NOT NULL, expires_at TEXT NOT NULL, redeemed INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS pending_bookings (
            customer_id INTEGER PRIMARY KEY REFERENCES customers(id), token TEXT NOT NULL,
            party_size INTEGER NOT NULL, date TEXT NOT NULL, time TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
            body TEXT NOT NULL, kind TEXT NOT NULL, delivery TEXT NOT NULL DEFAULT 'simulated',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS staff_requests (
            id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
            kind TEXT NOT NULL, detail TEXT NOT NULL, draft TEXT, status TEXT DEFAULT 'pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS campaigns (
            id INTEGER PRIMARY KEY, body TEXT NOT NULL, status TEXT DEFAULT 'draft',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS demo_activity (
            id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
            event TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS automation_events (
            customer_id INTEGER NOT NULL REFERENCES customers(id), kind TEXT NOT NULL, event_key TEXT NOT NULL,
            PRIMARY KEY(customer_id,kind,event_key));
        ''')
        c.executemany('INSERT OR IGNORE INTO restaurant_tables VALUES (?,?)', [(1,2),(2,2),(3,2),(4,4),(5,4),(6,4),(7,4),(8,6),(9,6),(10,8)])
