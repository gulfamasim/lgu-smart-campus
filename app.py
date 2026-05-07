"""
app.py — LGU Smart Campus Flask Server (Full build)

Serves:
  - Landing page                    /
  - Main navigation dashboard       /dashboard
  - Parking dashboard               /parking
  - Admin panel                     /admin  (password: lgusc380450)
  - All REST APIs

Run:  python app.py
"""
from flask import Flask, jsonify, request, send_from_directory, redirect, session, Response, abort
from room_logic import check_room_status, get_all_rooms_status, get_room_day_schedule
from database import get_db
from datetime import datetime
from functools import wraps
import sqlite3
import json
import os
import io

app = Flask(__name__, static_folder="static")
app.secret_key = "lgu-smart-campus-secret-2026-CHANGE-IN-PRODUCTION"

# ═══════════════════════════════════════════════════════════════════
#  CONFIG
# ═══════════════════════════════════════════════════════════════════
ADMIN_PASSWORD = "lgusc380450"   # Change this in production
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
ROOT = os.path.dirname(os.path.abspath(__file__))
CAMERAS_CONFIG = os.path.join(ROOT, "config", "cameras.json")

FLOOR_ROOMS = {
    "basement": [f"Room_{i:02d}_NB" for i in range(1, 9)],
    "ground":   [f"Room_{i:02d}_NB" for i in range(9, 17)],
    "first":    [f"Room_{i:02d}_NB" for i in range(17, 25)],
    "second":   [f"Room_{i:02d}_NB" for i in range(25, 33)],
    "third":    [],
    "fourth":   [],
}


@app.after_request
def add_headers(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Cache-Control"] = "no-cache"
    return resp


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect("/admin/login")
        return f(*args, **kwargs)
    return decorated


# ═══════════════════════════════════════════════════════════════════
#  PAGES
# ═══════════════════════════════════════════════════════════════════
@app.route("/")
def landing():
    return send_from_directory("static", "LandingPage.html")


@app.route("/dashboard")
def dashboard():
    return send_from_directory("static", "index.html")


@app.route("/parking")
def parking_page():
    return send_from_directory("static", "parking.html")


@app.route("/admin/login")
def admin_login_page():
    return send_from_directory("static", "admin_login.html")


@app.route("/admin/login", methods=["POST"])
def admin_login_submit():
    data = request.get_json(silent=True) or request.form
    if data.get("password") == ADMIN_PASSWORD:
        session["is_admin"] = True
        return jsonify({"ok": True})
    return jsonify({"ok": False, "error": "Invalid password"}), 401


@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.clear()
    return jsonify({"ok": True})


@app.route("/admin")
@admin_required
def admin_page():
    return send_from_directory("static", "admin.html")


# ═══════════════════════════════════════════════════════════════════
#  ROOM APIs (Navigation)
# ═══════════════════════════════════════════════════════════════════
@app.route("/api/rooms")
def api_rooms():
    floor = request.args.get("floor", "").lower()
    result = get_all_rooms_status()
    if floor in FLOOR_ROOMS:
        allowed = set(FLOOR_ROOMS[floor])
        result = [r for r in result if r["room_id"] in allowed]
    return jsonify(result)


@app.route("/api/room/<path:room_id>")
def api_room(room_id):
    return jsonify(check_room_status(room_id))


@app.route("/api/room/<path:room_id>/schedule")
def api_room_schedule(room_id):
    day = request.args.get("day", DAYS[datetime.now().weekday()])
    return jsonify(get_room_day_schedule(room_id, day))


@app.route("/api/stats")
def api_stats():
    conn = get_db()
    now = datetime.now()
    day, t = DAYS[now.weekday()], now.strftime("%H:%M")
    total = conn.execute("SELECT COUNT(DISTINCT room_id) FROM timetable").fetchone()[0]
    occ = conn.execute(
        "SELECT COUNT(DISTINCT room_id) FROM timetable WHERE day_of_week=? AND start_time<=? AND end_time>?",
        (day, t, t),
    ).fetchone()[0]
    conn.close()
    return jsonify({
        "total_rooms": total, "occupied_rooms": occ, "free_rooms": total - occ,
        "current_day": day, "current_time": t,
    })


@app.route("/api/panoramas")
def api_panoramas():
    pano_dir = os.path.join(ROOT, "static", "pano")
    if not os.path.exists(pano_dir):
        return jsonify([])
    files = [f for f in os.listdir(pano_dir) if f.lower().endswith((".jpg", ".jpeg", ".png"))]
    return jsonify(sorted([os.path.splitext(f)[0] for f in files]))


# ── Teacher Search API ───────────────────────────
@app.route("/api/teachers/search")
def api_teacher_search():
    """Search teachers by name. Returns ONLY classes happening RIGHT NOW.
    Empty query → returns all currently-teaching faculty."""
    q = request.args.get("q", "").strip().lower()
    now = datetime.now()
    day, t = DAYS[now.weekday()], now.strftime("%H:%M")

    conn = get_db()
    rows = conn.execute(
        """SELECT DISTINCT teacher, room_id, subject, section, program, start_time, end_time
           FROM timetable
           WHERE day_of_week = ?
             AND start_time <= ?
             AND end_time   >  ?
             AND teacher    IS NOT NULL
             AND teacher    != ''""",
        (day, t, t),
    ).fetchall()
    conn.close()

    results = []
    seen = set()
    for r in rows:
        teacher = r[0] or ""
        if q and q not in teacher.lower():
            continue
        # De-duplicate combined sections (same teacher + room + time + subject)
        key = (teacher, r[1], r[2], r[5], r[6])
        if key in seen:
            continue
        seen.add(key)
        results.append({
            "teacher":    teacher,
            "room_id":    r[1],
            "subject":    r[2],
            "section":    r[3],
            "program":    r[4],
            "start_time": r[5],
            "end_time":   r[6],
        })

    # Sort alphabetically by teacher
    results.sort(key=lambda x: x["teacher"].lower())
    return jsonify(results)


# ═══════════════════════════════════════════════════════════════════
#  PARKING APIs
# ═══════════════════════════════════════════════════════════════════
@app.route("/api/parking/status")
def api_parking_status():
    """Returns {spot_id: 'free'|'occupied'|'unknown'} for all 42 spots."""
    conn = sqlite3.connect(os.path.join(ROOT, "smart_campus.db"))
    rows = conn.execute("SELECT spot_id, is_occupied FROM parking_status").fetchall()
    conn.close()

    result = {}
    for sid, occ in rows:
        if occ == "1":
            result[sid] = "occupied"
        elif occ == "0":
            result[sid] = "free"
        else:
            result[sid] = "unknown"
    return jsonify(result)


@app.route("/api/parking/summary")
def api_parking_summary():
    """Counts for each status category."""
    conn = sqlite3.connect(os.path.join(ROOT, "smart_campus.db"))
    rows = conn.execute("SELECT is_occupied FROM parking_status").fetchall()
    conn.close()

    total = len(rows)
    occupied = sum(1 for r in rows if r[0] == "1")
    free = sum(1 for r in rows if r[0] == "0")
    unknown = total - occupied - free
    return jsonify({
        "total": total, "occupied": occupied, "free": free, "unknown": unknown,
    })


@app.route("/api/cameras")
def api_cameras():
    """Returns the camera configuration."""
    if not os.path.exists(CAMERAS_CONFIG):
        return jsonify({})
    with open(CAMERAS_CONFIG) as f:
        data = json.load(f)
    # Strip comment keys
    return jsonify({k: v for k, v in data.items() if not k.startswith("_")})


# ═══════════════════════════════════════════════════════════════════
#  ADMIN: Frame grabbing for calibration
# ═══════════════════════════════════════════════════════════════════
@app.route("/api/admin/camera_frame/<cam_id>")
@admin_required
def admin_camera_frame(cam_id):
    """Grab a frame from a camera source for calibration."""
    try:
        import cv2
    except ImportError:
        return "OpenCV not installed. Run: pip install opencv-python-headless", 500

    if not os.path.exists(CAMERAS_CONFIG):
        return "No camera config", 404

    with open(CAMERAS_CONFIG) as f:
        cams = json.load(f)

    if cam_id not in cams:
        return f"Camera {cam_id} not found", 404

    cfg = cams[cam_id]
    source = cfg["source"]
    if cfg["type"] == "file" and not os.path.isabs(source):
        source = os.path.join(ROOT, source)

    if not os.path.exists(source) and cfg["type"] == "file":
        return f"Video file not found: {source}", 404

    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        return f"Cannot open {source}", 500

    # Jump to a random-ish point in the file for variety
    if cfg["type"] == "file":
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        if total > 100:
            import random
            cap.set(cv2.CAP_PROP_POS_FRAMES, random.randint(0, total - 10))

    ret, frame = cap.read()
    cap.release()

    if not ret:
        return "Cannot read frame", 500

    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
    if not ok:
        return "Encode failed", 500

    return Response(buf.tobytes(), mimetype="image/jpeg")


# ═══════════════════════════════════════════════════════════════════
#  ADMIN: Virtual Spots CRUD
# ═══════════════════════════════════════════════════════════════════
@app.route("/api/admin/virtual_spots")
@admin_required
def admin_list_spots():
    """List all virtual spots, optionally filtered by camera."""
    cam = request.args.get("camera")
    conn = sqlite3.connect(os.path.join(ROOT, "smart_campus.db"))
    conn.row_factory = sqlite3.Row
    if cam:
        rows = conn.execute(
            "SELECT * FROM virtual_spots WHERE camera_id = ? ORDER BY spot_id", (cam,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM virtual_spots ORDER BY camera_id, spot_id").fetchall()
    conn.close()

    return jsonify([{
        "spot_id": r["spot_id"],
        "camera_id": r["camera_id"],
        "polygon": json.loads(r["polygon"]),
        "is_primary": bool(r["is_primary"]),
        "created_at": r["created_at"],
    } for r in rows])


@app.route("/api/admin/virtual_spots", methods=["POST"])
@admin_required
def admin_save_spot():
    """Create or update a virtual spot."""
    data = request.get_json()
    spot_id   = data.get("spot_id")
    camera_id = data.get("camera_id")
    polygon   = data.get("polygon")
    is_primary = 1 if data.get("is_primary", True) else 0

    if not spot_id or not camera_id or not polygon:
        return jsonify({"ok": False, "error": "Missing fields"}), 400

    conn = sqlite3.connect(os.path.join(ROOT, "smart_campus.db"))
    conn.execute(
        """INSERT INTO virtual_spots (spot_id, camera_id, polygon, is_primary, created_at)
           VALUES (?, ?, ?, ?, ?)
           ON CONFLICT(spot_id) DO UPDATE SET
             camera_id = excluded.camera_id,
             polygon = excluded.polygon,
             is_primary = excluded.is_primary""",
        (spot_id, camera_id, json.dumps(polygon), is_primary, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.route("/api/admin/virtual_spots/<spot_id>", methods=["DELETE"])
@admin_required
def admin_delete_spot(spot_id):
    conn = sqlite3.connect(os.path.join(ROOT, "smart_campus.db"))
    conn.execute("DELETE FROM virtual_spots WHERE spot_id = ?", (spot_id,))
    # Reset status to unknown
    conn.execute(
        "UPDATE parking_status SET is_occupied = 'unknown', last_seen_by = NULL WHERE spot_id = ?",
        (spot_id,)
    )
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


# ═══════════════════════════════════════════════════════════════════
#  ADMIN: Timetable Upload
# ═══════════════════════════════════════════════════════════════════
@app.route("/api/admin/upload_timetable", methods=["POST"])
@admin_required
def admin_upload_timetable():
    """Receive new timetable.json, save it, re-import to DB."""
    if "file" not in request.files:
        return jsonify({"ok": False, "error": "No file provided"}), 400

    f = request.files["file"]
    if not f.filename.endswith(".json"):
        return jsonify({"ok": False, "error": "Must be .json file"}), 400

    content = f.read().decode("utf-8")
    try:
        data = json.loads(content)
        if not isinstance(data, list) or not data:
            raise ValueError("Expected non-empty JSON array")
    except Exception as e:
        return jsonify({"ok": False, "error": f"Invalid JSON: {e}"}), 400

    # Save to disk
    target = os.path.join(ROOT, "timetable.json")
    with open(target, "w", encoding="utf-8") as fp:
        fp.write(content)

    # Re-import via the existing importer
    try:
        import import_timetable
        import_timetable.main()
    except Exception as e:
        return jsonify({"ok": False, "error": f"Import failed: {e}"}), 500

    return jsonify({"ok": True, "entries": len(data)})


# ═══════════════════════════════════════════════════════════════════
#  STATIC FILES
# ═══════════════════════════════════════════════════════════════════
@app.route("/config/<path:path>")
def config_files(path):
    return send_from_directory("config", path)


@app.route("/<path:path>")
def static_files(path):
    return send_from_directory("static", path)


# ═══════════════════════════════════════════════════════════════════
#  BOOT
# ═══════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    # Ensure parking tables exist
    try:
        from parking_engine import init_parking_tables
        init_parking_tables()
    except Exception as e:
        print(f"  WARNING: Could not init parking tables: {e}")

    print()
    print("  ╔════════════════════════════════════════════╗")
    print("  ║   LGU Smart Campus Server                  ║")
    print("  ╠════════════════════════════════════════════╣")
    print("  ║  Landing    : http://localhost:5000        ║")
    print("  ║  Dashboard  : http://localhost:5000/dashboard ║")
    print("  ║  Parking    : http://localhost:5000/parking ║")
    print("  ║  Admin      : http://localhost:5000/admin  ║")
    print("  ║  Password   : lgusc380450                  ║")
    print("  ╚════════════════════════════════════════════╝")
    print()
    app.run(host="0.0.0.0", port=5000, debug=False)
