# LGU Smart Campus 🎓
**Intelligent Navigation & Smart Parking System for Lahore Garrison University**

> Final Year Project — Live at **[lgusmartcampus.site](https://www.lgusmartcampus.site)**

A full-stack web platform built with Python (Flask) that provides real-time indoor navigation across 6 floors and AI-powered parking detection using YOLOv8. Designed and deployed end-to-end as a Final Year Project for Lahore Garrison University.

---

## 🚀 Features

### 🗺️ Smart Navigation
- Interactive 6-floor campus map (Basement, Ground, 1st, 2nd, 3rd, 4th)
- Rooms colored **live green/red** based on real timetable data
- Room search with auto-zoom to location
- **360° Street View** mode using Pannellum
- **3D Campus Model** viewer (Blender GLB export via `<model-viewer>`)
- SVG labels that scale with zoom — never pixelate
- Fully responsive — works on mobile

### 🚗 Smart Parking (AI-Powered)
- 42 parking spots monitored across 3 cameras
- **YOLOv8s** object detection running multi-threaded in real time
- Live green/red spot status updated every 5 seconds
- Primary/Backup camera logic for overlapping coverage zones
- Admin-drawable virtual spots that survive server restarts (SQLite)

### 🔧 Admin Panel
- Timetable upload via drag-and-drop JSON
- Live parking spot calibration (draw rectangles on camera frames)
- Camera management — add RTSP streams or video files
- Password-protected admin login

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, Flask |
| AI / Detection | YOLOv8s (Ultralytics) |
| Database | SQLite |
| Frontend | HTML, CSS, JavaScript |
| Maps | SVG (custom-drawn per floor) |
| 3D Viewer | `<model-viewer>` (Google) |
| 360° View | Pannellum.js |
| Deployment | Live at lgusmartcampus.site |

---

## 📦 Large Assets (Hosted on Google Drive)

These files are too large for GitHub and are hosted separately:

| Asset | Description | Link |
|---|---|---|
| `campus.glb` | 3D Blender model of LGU campus | [Download GLB](https://drive.google.com/file/d/1BoJEPwhPVleuELFOT1LEXxCVLG-Wr7CG/view?usp=sharing) |
| `pano/` | 29 panoramic 360° photo nodes | [Download Pano Folder](https://drive.google.com/file/d/1qxSMh0SO8HeyhBy9UtaQ3K2yXEjvbiB1/view?usp=sharing) |

After downloading, place them here:
```
static/3d/campus.glb
static/pano/Photo_Node_1.jpg  ...Photo_Node_29.jpg
```

---

## ⚙️ Setup & Run

```bash
# 1. Clone the repo
git clone https://github.com/gulfamasim/lgu-smart-campus
cd lgu-smart-campus

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the server
python app.py
```

Open **http://localhost:5000** in your browser.

> For parking detection only (no camera needed):
> ```bash
> python parking_engine.py --mock
> ```
> This randomly toggles spots every 5 seconds — good for demo purposes.

---

## 🗂️ Project Structure

```
lgu-smart-campus/
├── app.py                  # Flask server, all APIs, admin auth
├── parking_engine.py       # Multi-cam YOLOv8 detection worker
├── database.py             # SQLite queries
├── room_logic.py           # Timetable → room status logic
├── import_timetable.py     # JSON → DB loader
├── setup.py                # One-command setup script
├── requirements.txt        # All dependencies
├── config/
│   └── cameras.json        # Camera sources and spot mappings
└── static/
    ├── theme.css           # Shared Charcoal & Teal theme
    ├── index.html          # Main navigation dashboard
    ├── parking.html        # Parking dashboard
    ├── admin.html          # Admin panel (3 tabs)
    ├── LandingPage.html    # Entry point
    ├── maps/               # SVG floor maps (one per floor)
    ├── pano/               # 360° photo nodes (see Google Drive)
    └── 3d/                 # 3D GLB model (see Google Drive)
```

---

## 🌐 Pages & URLs

| Page | URL | Access |
|---|---|---|
| Landing | `/` | Public |
| Navigation Dashboard | `/dashboard` | Public |
| Parking Dashboard | `/parking` | Public |
| Admin Panel | `/admin` | Password: `admin123` |

---

## 📡 Key API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/api/rooms?floor=ground` | GET | All rooms on a floor with live status |
| `/api/room/<id>/schedule` | GET | Room's full day schedule |
| `/api/parking/status` | GET | All 42 spots (occupied/free) |
| `/api/parking/summary` | GET | Total free/occupied counts |
| `/api/cameras` | GET | Camera config |
| `/api/admin/upload_timetable` | POST | Upload new timetable JSON |
| `/api/admin/virtual_spots` | POST | Save calibrated spot |
| `/api/admin/camera_frame/<cam>` | GET | Live JPEG frame from camera |

---

## 🔧 Troubleshooting

**YOLO error on startup**
```bash
pip install --upgrade ultralytics
```

**Parking spots all gray** — Make sure `parking_engine.py` is running and virtual spots have been drawn in the admin panel.

**Rooms not coloring** — Check browser console for SVG 404 errors. Filenames are case-sensitive.

**Admin keeps redirecting to login** — Clear browser cookies, or check that Flask `secret_key` hasn't changed between restarts.

---

## 👨‍💻 Author

**Muhammad Gulfam Asim**
BS Computer Science — Lahore Garrison University (2022–Present)

[![GitHub](https://img.shields.io/badge/GitHub-gulfamasim-181717?logo=github)](https://github.com/gulfamasim)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-gulfamasim402-0A66C2?logo=linkedin)](https://linkedin.com/in/gulfamasim402)
[![Live Site](https://img.shields.io/badge/Live-lgusmartcampus.site-2BA8C4)](https://www.lgusmartcampus.site)
