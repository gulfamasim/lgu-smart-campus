"""
room_logic.py — Room occupancy engine.
Checks the timetable against the current system time to determine
whether each room is free or occupied.
"""
import sqlite3
from datetime import datetime
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "smart_campus.db")
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def check_room_status(room_id, now=None):
    if not now:
        now = datetime.now()
    day = DAYS[now.weekday()]
    t = now.strftime("%H:%M")

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    row = conn.execute(
        """SELECT subject, teacher, section, program, start_time, end_time
           FROM timetable
           WHERE room_id = ? AND day_of_week = ?
           AND start_time <= ? AND end_time > ?""",
        (room_id, day, t, t),
    ).fetchone()
    conn.close()

    if row:
        return {
            "room_id": room_id,
            "status": "occupied",
            "subject": row["subject"],
            "teacher": row["teacher"],
            "section": row["section"],
            "program": row["program"],
            "until": row["end_time"],
        }
    return {"room_id": room_id, "status": "free"}


def get_all_rooms_status():
    conn = sqlite3.connect(DB_PATH)
    rooms = conn.execute(
        "SELECT DISTINCT room_id FROM timetable ORDER BY room_id"
    ).fetchall()
    conn.close()
    return [check_room_status(r[0]) for r in rooms]


def get_room_day_schedule(room_id, day=None):
    if not day:
        day = DAYS[datetime.now().weekday()]
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """SELECT start_time, end_time, subject, teacher, section, program
           FROM timetable WHERE room_id = ? AND day_of_week = ?
           ORDER BY start_time""",
        (room_id, day),
    ).fetchall()
    conn.close()

    # Deduplicate combined-section lectures.
    # If the SAME teacher teaches the SAME subject in the SAME room
    # at the SAME time, it's one lecture for multiple sections —
    # merge the sections into a comma-separated list.
    merged = {}
    order = []
    for r in rows:
        key = (r["start_time"], r["end_time"], r["subject"], r["teacher"], r["program"])
        if key not in merged:
            merged[key] = {
                "start_time": r["start_time"],
                "end_time":   r["end_time"],
                "subject":    r["subject"],
                "teacher":    r["teacher"],
                "section":    r["section"],
                "program":    r["program"],
                "_sections":  set([r["section"]]) if r["section"] else set(),
            }
            order.append(key)
        else:
            if r["section"]:
                merged[key]["_sections"].add(r["section"])

    schedule = []
    for k in order:
        e = merged[k]
        # Build the merged section label (e.g. "Sec A, Sec B")
        secs = sorted(e["_sections"])
        e["section"] = ", ".join(secs) if secs else e["section"]
        del e["_sections"]
        schedule.append(e)

    return {"room_id": room_id, "day": day, "schedule": schedule}
