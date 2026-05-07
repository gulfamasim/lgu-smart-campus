"""
database.py — Database setup, seeding, and helpers.
Run standalone to initialize a fresh database:  python database.py
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "smart_campus.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS timetable (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id     TEXT,
            subject     TEXT,
            teacher     TEXT,
            section     TEXT,
            program     TEXT,
            day_of_week TEXT,
            start_time  TEXT,
            end_time    TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS parking_spots (
            spot_id     INTEGER PRIMARY KEY,
            floor_level INTEGER,
            is_occupied TEXT DEFAULT '0',
            is_reserved TEXT DEFAULT '0',
            coordinates TEXT
        )
    """)

    # Seed parking spots if empty (20 per basement floor × 2 floors)
    existing = c.execute("SELECT COUNT(*) FROM parking_spots").fetchone()[0]
    if existing == 0:
        for floor in [-1, -2]:
            for i in range(1, 21):
                sid = (abs(floor) - 1) * 20 + i
                c.execute(
                    "INSERT INTO parking_spots (spot_id, floor_level) VALUES (?,?)",
                    (sid, floor),
                )
        print(f"  Seeded 40 parking spots (20 × B1, 20 × B2)")

    conn.commit()
    conn.close()
    print(f"  Database ready at: {DB_PATH}")


def update_spot(spot_id, is_occupied):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "UPDATE parking_spots SET is_occupied = ? WHERE spot_id = ?",
        (str(is_occupied), spot_id),
    )
    conn.commit()
    conn.close()


if __name__ == "__main__":
    print("\n  Initializing database...")
    init_db()
