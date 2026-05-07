"""
parking_engine.py — Multi-camera parking detection with YOLOv8s.

Runs 3 camera streams simultaneously in background threads, detects cars using
YOLOv8s, and checks each detection against virtual spot polygons stored in
the SQLite database. Updates parking_spots table every INTERVAL_SECONDS.

Primary/Backup logic (Option B):
  - Each spot has a "primary" camera that always reports for it.
  - Overlapping spots (e.g. Spot_3-7 seen by both Cam2 and Cam3) use the
    primary camera. The backup camera only reports if the primary is offline.

Usage:
  python parking_engine.py              # Use video files from config/cameras.json
  python parking_engine.py --mock       # Random occupancy simulation (no video needed)

To enable live RTSP streams: edit config/cameras.json and set type: "rtsp".
"""
import sqlite3
import json
import os
import sys
import time
import threading
import random
import argparse
from datetime import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(ROOT, "smart_campus.db")
CAMERAS_CONFIG = os.path.join(ROOT, "config", "cameras.json")

# Detection tuning
CONFIDENCE_THRESHOLD = 0.45
OVERLAP_THRESHOLD = 0.15     # % of spot polygon covered by a car bbox to mark occupied
INTERVAL_SECONDS = 5          # How often each camera runs detection
YOLO_CLASSES = [2, 5, 7]      # COCO: car, bus, truck

# Shared state across threads
camera_status = {}            # {cam_id: {"online": bool, "last_seen": timestamp}}
detection_lock = threading.Lock()


# ═══════════════════════════════════════════════════════════════════
#  DATABASE
# ═══════════════════════════════════════════════════════════════════
def init_parking_tables():
    """Create virtual_spots table if missing. Idempotent."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS virtual_spots (
            spot_id      TEXT PRIMARY KEY,
            camera_id    TEXT,
            polygon      TEXT,
            is_primary   INTEGER DEFAULT 1,
            created_at   TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS parking_status (
            spot_id     TEXT PRIMARY KEY,
            is_occupied TEXT DEFAULT 'unknown',
            last_seen_by TEXT,
            updated_at  TEXT
        )
    """)
    # Seed all 42 spots as "unknown" (gray) so map has entries from day 1
    for i in range(1, 43):
        sid = f"Spot_{i}"
        conn.execute(
            "INSERT OR IGNORE INTO parking_status (spot_id, is_occupied) VALUES (?, 'unknown')",
            (sid,),
        )
    conn.commit()
    conn.close()


def update_spot_status(spot_id, is_occupied, cam_id):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """INSERT INTO parking_status (spot_id, is_occupied, last_seen_by, updated_at)
           VALUES (?, ?, ?, ?)
           ON CONFLICT(spot_id) DO UPDATE SET
             is_occupied = excluded.is_occupied,
             last_seen_by = excluded.last_seen_by,
             updated_at = excluded.updated_at""",
        (spot_id, "1" if is_occupied else "0", cam_id, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def load_virtual_spots_for_camera(cam_id):
    """Return list of (spot_id, polygon_points, is_primary) for this camera."""
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT spot_id, polygon, is_primary FROM virtual_spots WHERE camera_id = ?",
        (cam_id,),
    ).fetchall()
    conn.close()
    return [(r[0], json.loads(r[1]), r[2]) for r in rows]


# ═══════════════════════════════════════════════════════════════════
#  DETECTION MATH
# ═══════════════════════════════════════════════════════════════════
def bbox_polygon_overlap(bbox, polygon):
    """Return what % of the polygon's bounding box is covered by bbox.
    polygon = list of [x,y] points. bbox = (x1,y1,x2,y2)."""
    xs = [p[0] for p in polygon]
    ys = [p[1] for p in polygon]
    px1, py1, px2, py2 = min(xs), min(ys), max(xs), max(ys)

    bx1, by1, bx2, by2 = bbox

    # Intersection rectangle
    ix1 = max(bx1, px1)
    iy1 = max(by1, py1)
    ix2 = min(bx2, px2)
    iy2 = min(by2, py2)

    if ix2 <= ix1 or iy2 <= iy1:
        return 0.0

    inter_area = (ix2 - ix1) * (iy2 - iy1)
    spot_area = (px2 - px1) * (py2 - py1)
    return inter_area / spot_area if spot_area > 0 else 0.0


# ═══════════════════════════════════════════════════════════════════
#  CAMERA WORKER (runs in its own thread)
# ═══════════════════════════════════════════════════════════════════
def camera_worker(cam_id, config, model):
    """Continuously detects cars on one camera stream."""
    import cv2

    source = config["source"]
    source_type = config.get("type", "file")
    is_file = source_type == "file"

    # Resolve relative file paths
    if is_file and not os.path.isabs(source):
        source = os.path.join(ROOT, source)

    cap = None
    if is_file:
        if not os.path.exists(source):
            print(f"  [{cam_id}] NO VIDEO: {source} not found")
            print(f"  [{cam_id}] Waiting for file to appear...")
            camera_status[cam_id] = {"online": False, "error": "file not found"}
            while not os.path.exists(source):
                time.sleep(10)
            print(f"  [{cam_id}] File found! Starting detection.")
        cap = cv2.VideoCapture(source)
    else:
        # ═══════════════════════════════════════════════════════
        # RTSP LIVE STREAM MODE (uncomment when ready)
        # ═══════════════════════════════════════════════════════
        # cap = cv2.VideoCapture(source, cv2.CAP_FFMPEG)
        # cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        print(f"  [{cam_id}] RTSP mode not yet enabled. Edit parking_engine.py line ~120")
        camera_status[cam_id] = {"online": False, "error": "rtsp disabled"}
        return

    print(f"  [{cam_id}] Started. Source: {os.path.basename(source)}")
    camera_status[cam_id] = {"online": True, "last_seen": time.time()}

    frame_count = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            if is_file:
                # Loop file from beginning
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                continue
            else:
                print(f"  [{cam_id}] Stream lost. Reconnecting in 5s...")
                camera_status[cam_id] = {"online": False, "error": "stream lost"}
                time.sleep(5)
                cap = cv2.VideoCapture(source)
                continue

        frame_count += 1

        # Only run detection every INTERVAL_SECONDS (skip frames in between)
        fps = cap.get(cv2.CAP_PROP_FPS) or 25
        frames_to_skip = int(fps * INTERVAL_SECONDS)
        if frame_count % frames_to_skip != 0:
            continue

        # Run YOLOv8s detection
        results = model(frame, conf=CONFIDENCE_THRESHOLD, verbose=False, classes=YOLO_CLASSES)

        car_bboxes = []
        for result in results:
            if result.boxes is None:
                continue
            for box in result.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                car_bboxes.append((x1, y1, x2, y2))

        # Check each virtual spot assigned to this camera
        spots = load_virtual_spots_for_camera(cam_id)
        with detection_lock:
            for spot_id, polygon, is_primary in spots:
                # Backup cameras only report if the PRIMARY camera for this
                # specific spot is offline. Check the DB for another camera
                # that owns this spot as primary.
                if not is_primary:
                    conn = sqlite3.connect(DB_PATH)
                    prim_row = conn.execute(
                        "SELECT camera_id FROM virtual_spots WHERE spot_id=? AND is_primary=1",
                        (spot_id,)
                    ).fetchone()
                    conn.close()
                    if prim_row:
                        primary_cam = prim_row[0]
                        if camera_status.get(primary_cam, {}).get("online", False):
                            continue  # Primary is alive, skip backup

                occupied = False
                for bbox in car_bboxes:
                    if bbox_polygon_overlap(bbox, polygon) >= OVERLAP_THRESHOLD:
                        occupied = True
                        break

                update_spot_status(spot_id, occupied, cam_id)

        camera_status[cam_id] = {"online": True, "last_seen": time.time()}

        if frame_count % (frames_to_skip * 10) == 0:
            # Periodic status log every 10 cycles
            n_cars = len(car_bboxes)
            n_spots = len(spots)
            occ = sum(1 for s, p, _ in spots
                      for b in car_bboxes
                      if bbox_polygon_overlap(b, p) >= OVERLAP_THRESHOLD)
            print(f"  [{cam_id}] Cycle {frame_count//frames_to_skip}: "
                  f"{n_cars} cars detected, {occ}/{n_spots} spots occupied")


# ═══════════════════════════════════════════════════════════════════
#  MOCK MODE (no video needed, random occupancy for UI testing)
# ═══════════════════════════════════════════════════════════════════
def run_mock():
    """Toggle random monitored spots to simulate cameras.
    Uncovered spots stay 'unknown' (gray)."""
    print("\n  MOCK MODE — Simulating parking activity")
    print("  Press Ctrl+C to stop\n")

    with open(CAMERAS_CONFIG) as f:
        cams = json.load(f)

    monitored = set()
    for cam_id, cfg in cams.items():
        if cam_id.startswith("_"):
            continue
        monitored.update(cfg.get("primary_spots", []))

    monitored = sorted(monitored, key=lambda x: int(x.replace("Spot_", "")))
    print(f"  Monitored spots: {len(monitored)}")

    # Initial random state: ~60% occupied
    for sid in monitored:
        update_spot_status(sid, random.random() < 0.6, "mock")

    cycle = 0
    while True:
        cycle += 1
        for _ in range(random.randint(1, 3)):
            sid = random.choice(monitored)
            conn = sqlite3.connect(DB_PATH)
            cur = conn.execute("SELECT is_occupied FROM parking_status WHERE spot_id=?", (sid,)).fetchone()
            conn.close()
            new_val = "0" if cur and cur[0] == "1" else "1"
            update_spot_status(sid, new_val == "1", "mock")
            act = "ARRIVED" if new_val == "1" else "LEFT"
            print(f"  [{cycle:04d}] {sid}: car {act}")

        time.sleep(INTERVAL_SECONDS)


# ═══════════════════════════════════════════════════════════════════
#  MAIN ORCHESTRATOR
# ═══════════════════════════════════════════════════════════════════
def run_live():
    """Load YOLO model once, spawn one thread per camera."""
    try:
        from ultralytics import YOLO
    except ImportError:
        print("  ERROR: ultralytics not installed.")
        print("  Run:  pip install ultralytics opencv-python-headless")
        sys.exit(1)

    if not os.path.exists(CAMERAS_CONFIG):
        print(f"  ERROR: {CAMERAS_CONFIG} not found.")
        sys.exit(1)

    with open(CAMERAS_CONFIG) as f:
        cameras = json.load(f)

    # Filter out _README and other comment keys
    cameras = {k: v for k, v in cameras.items() if not k.startswith("_")}

    if not cameras:
        print("  ERROR: No cameras configured.")
        sys.exit(1)

    print(f"\n  Loading YOLOv8s model... (first run downloads ~22MB)")

    # Handle PyTorch 2.6+ weights_only change. Ultralytics models are trusted
    # checkpoints shipped by the official repo, so we allowlist them.
    try:
        import torch
        try:
            from ultralytics.nn.tasks import DetectionModel
            torch.serialization.add_safe_globals([DetectionModel])
        except Exception:
            pass
        # Force-allow full-pickle loading (needed for torch>=2.6)
        _orig_load = torch.load
        def _patched_load(*args, **kwargs):
            kwargs.setdefault("weights_only", False)
            return _orig_load(*args, **kwargs)
        torch.load = _patched_load
    except ImportError:
        pass

    model = YOLO("yolov8s.pt")
    print(f"  Model loaded.")
    print(f"  Starting {len(cameras)} camera threads\n")

    threads = []
    for cam_id, config in cameras.items():
        t = threading.Thread(target=camera_worker, args=(cam_id, config, model), daemon=True)
        t.start()
        threads.append(t)
        time.sleep(1)  # Stagger startup

    # Keep main thread alive
    try:
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        print("\n  Shutting down...")


if __name__ == "__main__":
    init_parking_tables()

    parser = argparse.ArgumentParser()
    parser.add_argument("--mock", action="store_true", help="Random occupancy simulation (no video needed)")
    args = parser.parse_args()

    print()
    print("  ╔══════════════════════════════════════╗")
    print("  ║   LGU Parking Detection Engine       ║")
    print("  ╚══════════════════════════════════════╝")

    if args.mock:
        run_mock()
    else:
        run_live()
