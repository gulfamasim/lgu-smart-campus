Place your exported Figma SVG files here:

  Basement.svg        (Rooms 01-08)
  Ground_Floor.svg    (Rooms 09-16, Admission Office)
  First_Floor.svg     (Rooms 17-24, Seminar Hall 1)
  Second_Floor.svg    (Rooms 25-32, Seminar Hall 2)
  Third_Floor.svg     (Seminar Hall 3)
  Fourth_Floor.svg    (Seminar Hall 4, Jinnah Auditorium)

EXPORT INSTRUCTIONS (from Figma):
1. Select the frame/page you want to export
2. Open the Export panel (right sidebar)
3. Set format to SVG
4. CHECK the box: "Include 'id' attribute"
5. CHECK the box: "Ignore overlapping layers"
6. Click Export

FILENAME RULES:
The filename MUST match exactly what's in app.py's FLOORS dict:
  - Basement.svg
  - Ground_Floor.svg    (underscore, not space)
  - First_Floor.svg
  - Second_Floor.svg
  - Third_Floor.svg
  - Fourth_Floor.svg

LAYER NAMING RULES (inside each SVG):
  - Classrooms:     Room_01_NB, Room_02_NB, ... Room_32_NB
  - Labs:           Lab_54_OB, Lab_59_OB, ...
  - Seminar halls:  S-01_NB, S-02_NB (or whatever your timetable uses)
  - Photo nodes:    Photo_Node_1, Photo_Node_2, ...
  - Corridor path:  StreetView_Line

Rooms in your SVG whose IDs don't appear in the timetable will simply 
not be colorized. Rooms in the timetable but not in the SVG are harmless
(no errors) - they just don't appear on the map.
