"""
import_timetable.py — Load a clean timetable.json into the database.
The new JSON uses proper Figma-compatible IDs (Room_01_NB, Lab_54_OB, etc.)
No regex cleanup needed — just direct import.

Usage:  python import_timetable.py
"""
import sqlite3
import json
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "smart_campus.db")
JSON_PATH = os.path.join(os.path.dirname(__file__), "timetable.json")


def main():
    if not os.path.exists(JSON_PATH):
        print(f"  ERROR: {JSON_PATH} not found.")
        return

    with open(JSON_PATH, encoding="utf-8") as f:
        entries = json.load(f)

    print(f"  Loading {len(entries)} entries...")

    conn = sqlite3.connect(DB_PATH)
    conn.execute("DROP TABLE IF EXISTS timetable")
    conn.execute("""
        CREATE TABLE timetable (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_id TEXT, subject TEXT, teacher TEXT, section TEXT,
            program TEXT, day_of_week TEXT, start_time TEXT, end_time TEXT
        )
    """)
    conn.executemany(
        """INSERT INTO timetable
           (room_id, subject, teacher, section, program, day_of_week, start_time, end_time)
           VALUES (?,?,?,?,?,?,?,?)""",
        [(e.get("room_id"), e.get("subject"), e.get("teacher"), e.get("section"),
          e.get("program"), e.get("day_of_week"), e.get("start_time"), e.get("end_time"))
         for e in entries]
    )

    # Ensure parking table exists (for Part 2)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS parking_spots (
            spot_id INTEGER PRIMARY KEY,
            floor_level INTEGER,
            is_occupied TEXT DEFAULT '0',
            is_reserved TEXT DEFAULT '0',
            coordinates TEXT
        )
    """)
    existing = conn.execute("SELECT COUNT(*) FROM parking_spots").fetchone()[0]
    if existing == 0:
        for floor in [-1, -2]:
            for i in range(1, 21):
                sid = (abs(floor) - 1) * 20 + i
                conn.execute("INSERT INTO parking_spots (spot_id, floor_level) VALUES (?,?)", (sid, floor))

    conn.commit()

    total = conn.execute("SELECT COUNT(*) FROM timetable").fetchone()[0]
    rooms = conn.execute("SELECT COUNT(DISTINCT room_id) FROM timetable").fetchone()[0]
    conn.close()

    print(f"  Done: {total} entries, {rooms} unique rooms")


if __name__ == "__main__":
    main()
