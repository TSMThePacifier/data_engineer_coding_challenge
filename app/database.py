"""
Database configuration and initialization.
Sets up SQLite and creates tables if they don't exist.
"""
import sqlite3
import os
from contextlib import contextmanager

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'app.db')

# Ensure data directory exists
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

# Allow overriding database path for testing
_test_db_path = None

def set_db_path(path):
    """Override the database path (used for testing)."""
    global _test_db_path
    _test_db_path = path

def get_db_path():
    """Get the current database path."""
    return _test_db_path or DB_PATH


def get_connection():
    """Get a database connection with row factory for dict-like access."""
    db_path = get_db_path()
    conn = sqlite3.connect(db_path, timeout=10.0)  # 10 second timeout for locks
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def get_db():
    """Context manager for database connections."""
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Create tables if they don't exist."""
    db_path = get_db_path()
    conn = get_connection()
    cursor = conn.cursor()

    # Create trips table - stores raw trip data from CSV
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS trips (
            id INTEGER PRIMARY KEY,
            region TEXT NOT NULL,
            origin_lat REAL,
            origin_lon REAL,
            destination_lat REAL,
            destination_lon REAL,
            trip_datetime TEXT,
            datasource TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Create index for faster queries
    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_trips_region 
        ON trips(region)
    ''')
    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_trips_datetime 
        ON trips(trip_datetime)
    ''')

    # Create grouped_trips table - stores aggregated trips
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS grouped_trips (
            id INTEGER PRIMARY KEY,
            region TEXT,
            origin_lat REAL,
            origin_lon REAL,
            destination_lat REAL,
            destination_lon REAL,
            time_of_day TEXT,
            num_trips INTEGER,
            most_common_datasource TEXT,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Create index for grouped trips
    cursor.execute('''
        CREATE INDEX IF NOT EXISTS idx_grouped_region 
        ON grouped_trips(region)
    ''')

    # Create ingestion_log table - tracks data loading progress
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ingestion_log (
            id INTEGER PRIMARY KEY,
            task_id TEXT UNIQUE,
            status TEXT,
            total_records INTEGER,
            processed_records INTEGER DEFAULT 0,
            error_msg TEXT,
            started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            finished_at TIMESTAMP
        )
    ''')

    conn.commit()
    conn.close()
    print(f"✓ Database initialized at {db_path}")
