"""
setup.py — One-command setup for Part 1.

    python setup.py

Installs Flask, initializes the database, and loads timetable.json.
"""
import subprocess
import sys
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)


def main():
    print()
    print("  ╔══════════════════════════════════════╗")
    print("  ║  LGU Smart Campus — Setup (Part 1)   ║")
    print("  ╚══════════════════════════════════════╝")

    print("\n  [1/3] Installing Flask...")
    subprocess.run([sys.executable, "-m", "pip", "install", "flask", "-q"], check=False)

    print("\n  [2/3] Initializing database...")
    from database import init_db
    init_db()

    print("\n  [3/3] Loading timetable...")
    if os.path.exists("timetable.json"):
        from import_timetable import main as imp
        imp()
    else:
        print("  WARNING: timetable.json not found")

    print()
    print("  ╔══════════════════════════════════════╗")
    print("  ║          Setup Complete              ║")
    print("  ╠══════════════════════════════════════╣")
    print("  ║  Next steps:                         ║")
    print("  ║  1. Export your SVG from Figma to:   ║")
    print("  ║     static/maps/Basement.svg         ║")
    print("  ║  2. Add 360° photos to:              ║")
    print("  ║     static/pano/Photo_Node_*.jpg     ║")
    print("  ║  3. Run:  python app.py              ║")
    print("  ║  4. Open: http://localhost:5000      ║")
    print("  ╚══════════════════════════════════════╝")
    print()


if __name__ == "__main__":
    main()
