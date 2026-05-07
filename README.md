# LGU Smart Campus

Complete **Intelligent Navigation & Parking System** for Lahore Garrison University.

Theme: **Charcoal & Teal** (dark slate background with soft teal accents).

---

## What's Inside

### Navigation (Part 1)
- 6-floor interactive map (Basement, Ground, 1st, 2nd, 3rd, 4th)
- Rooms colored red/green based on live timetable
- Labels shown as SVG text — scale with zoom, never fade
- Amenity labels (Cafeteria, VC Office, etc.) — names only, no color fill
- **Number-based room matching** — `Room_26_OB` in SVG matches `Room_26_NB` in timetable
- 360° street-view mode with Pannellum
- 3D Blender model viewer (`<model-viewer>` embed)
- Room search with auto-zoom
- Responsive — works on mobile

### Parking (Part 2)
- 42 parking spots on Figma SVG
- 3 cameras (extensible to any number)
- YOLOv8s multi-threaded detection
- Primary / Backup camera logic (overlapping coverage)
- Gray for unmonitored spots, green/red for live status
- Virtual spots drawn in admin survive restarts (SQLite)

### Admin Panel (password: `admin123`)
- Timetable upload (drag-drop JSON)
- Parking spot calibration (draw rectangles on live camera frames)
- "Add New Camera" guide — tells you exactly what to edit

---

## Setup

```bash
# Install everything (or just flask for Part 1 only)
pip install -r requirements.txt

# Run
python app.py
```

Open **http://localhost:5000**

---

## File Layout

```
LGU_Smart_Campus/
├── app.py                           # Flask server + admin auth + all APIs
├── parking_engine.py                # Multi-cam YOLOv8 worker
├── database.py  room_logic.py       # SQLite + timetable queries
├── import_timetable.py              # JSON → DB loader
├── setup.py                         # One-command setup
├── requirements.txt                 # Dependencies + install commands
├── config/
│   └── cameras.json                 # Camera sources + spot mappings
├── static/
│   ├── theme.css                    # Shared Charcoal & Teal theme
│   ├── LandingPage.html             # Green/admin login page
│   ├── index.html                   # Main navigation dashboard
│   ├── parking.html                 # Parking dashboard
│   ├── admin.html                   # Admin panel (3 tabs)
│   ├── admin_login.html             # Password page
│   ├── logo.png                     # LGU crest
│   ├── maps/
│   │   ├── Basement.svg
│   │   ├── Ground_Floor.svg         ← installed
│   │   ├── First_Floor.svg          ← installed
│   │   ├── Second_Floor.svg         (add later)
│   │   ├── Third_Floor.svg          (add later)
│   │   ├── Fourth_Floor.svg         (add later)
│   │   └── Parking_Basement.svg     ← installed
│   ├── parking_feeds/               # Cam1.mp4, Cam2.mp4, Cam3.mp4
│   ├── pano/                        # Photo_Node_*.jpg
│   └── 3d/
│       ├── README.txt               ← Blender export guide
│       └── campus.glb               (add after Blender export)
└── timetable.json                   # Source of truth for room schedules
```

---

## Landing Page → Flow

```
/
│
├── [Student & Faculty Login]   → /dashboard  (no password)
│                                    │
│                                    ├── 2D Map / 3D Model toggle
│                                    ├── Search bar
│                                    ├── 360° View mode
│                                    ├── Layers (floor picker)
│                                    ├── [Parking] button → /parking
│                                    └── [Logout] → /
│
└── [Admin Login]               → password modal → /admin
                                     ├── Timetable tab
                                     ├── Parking Calibration tab
                                     └── Add New Camera tab
```

---

## Running Parking Detection

### Mock mode (no videos needed)
```bash
python parking_engine.py --mock
```
Randomly toggles calibrated spots every 5 sec — good for demo.

### Real detection
```bash
python parking_engine.py
```
- Loads YOLOv8s once (~22 MB first-time download)
- Spawns one thread per camera
- Each video **starts at frame 0**, plays at natural FPS, loops on end
- Every 5 seconds per camera: YOLO → overlap check → DB update
- `/parking` page polls DB every 3 seconds → UI updates live

---

## Adding a New Camera (Cam4, Cam5, ...)

Edit `config/cameras.json`:

```json
"Cam4": {
  "source": "static/parking_feeds/Cam4.mp4",
  "type": "file",
  "primary_spots": ["Spot_29", "Spot_30", "Spot_31"],
  "backup_spots": []
}
```

Drop `Cam4.mp4` into `static/parking_feeds/`. Restart `parking_engine.py`. Go to admin → Parking Calibration → Cam4 appears in the dropdown.

For **RTSP live stream**, set `"type": "rtsp"` and `"source": "rtsp://..."`, then uncomment the RTSP block near line 120 of `parking_engine.py`.

---

## 3D Model (Blender)

Full guide: **`static/3d/README.txt`**

Quick version:
1. In Blender: `File → Export → glTF 2.0 (.glb)`
2. Format: **GLB Binary**
3. Transform: **+Y Up**
4. Geometry: Apply Modifiers ✓, Materials: Export
5. Leave **Draco compression OFF** (keeps full quality)
6. Save as `static/3d/campus.glb`
7. Refresh dashboard → click **3D Model** tab

---

## URLs

| Page        | URL                              |
|-------------|----------------------------------|
| Landing     | `/`                              |
| Navigation  | `/dashboard`                     |
| Parking     | `/parking`                       |
| Admin       | `/admin` (password: `admin123`)  |

## Key APIs

| Endpoint                              | Purpose                 |
|---------------------------------------|-------------------------|
| `GET /api/rooms?floor=basement`       | Floor rooms + status    |
| `GET /api/room/<id>/schedule`         | Room's day schedule     |
| `GET /api/parking/status`             | All 42 spots            |
| `GET /api/parking/summary`            | Counts                  |
| `GET /api/cameras`                    | Camera config           |
| `POST /admin/login`                   | Password check          |
| `GET /api/admin/virtual_spots?camera=Cam1` | List spots (auth)  |
| `POST /api/admin/virtual_spots`       | Save spot (auth)        |
| `DELETE /api/admin/virtual_spots/<id>` | Delete (auth)          |
| `POST /api/admin/upload_timetable`    | Upload JSON (auth)      |
| `GET /api/admin/camera_frame/<cam>`   | Live frame JPEG (auth)  |

---

## Troubleshooting

**YOLO error on startup** — `pip install --upgrade ultralytics` (needs 8.3+ for PyTorch 2.6)

**Admin redirects to login** — browser cookies disabled, or Flask `secret_key` changed between restarts. Clear cookies.

**Parking spots all gray** — Engine not running, or no virtual spots drawn yet.

**OB rooms not coloring** — This is fixed in the new build. Frontend matches by room number, ignoring NB/OB suffix. If it still fails, check the exact spelling of IDs in your SVG.

**Map renders blank** — Check the browser console for 404s on the SVG file. Filenames are case-sensitive.

---

## Password Change

Edit line 25 of `app.py`:
```python
ADMIN_PASSWORD = "your_new_password"
```
