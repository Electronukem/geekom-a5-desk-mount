"""Pictures of the HDD sled that clips under the A5 cage (3.5" Seagate BarraCuda + Sabrent USB adapter).

Run:  C:/Projects/SuperSorter/.venv/Scripts/python.exe cad/pictures/render_hdd.py
Uses the scene helpers and meshes of render_assembly.py, plus meshes/asm_HDD_Sled.stl.
"""
from __future__ import annotations

import vtk

from render_assembly import (DESK, FRAME, HERE, KNOB, MOVE, TRAY, FL, FR, KL, KR, TR, Scene, add_pc, arrow,
                             box, desk, moved, stl)

SLED = "#5a7bd8"
DRIVE, LABEL, PLUG, CABLE = "#8b929b", "#e9ecef", "#1c1e22", "#2a2d33"
SL = stl("HDD_Sled")
# BarraCuda 3.5" (ST2000DM008: 101.85 x 146.99 x 20.2 mm) sitting on the sled floor, SATA end toward the desk edge
DRV = (-50.93, 50.93, 3.2, 150.19, -114.0, -93.8)


def tube(points, radius=2.6):
    line = vtk.vtkPolyLineSource()
    line.SetNumberOfPoints(len(points))
    for i, p in enumerate(points):
        line.SetPoint(i, *p)
    spline = vtk.vtkSplineFilter()
    spline.SetInputConnection(line.GetOutputPort())
    spline.SetNumberOfSubdivisions(80)
    tf = vtk.vtkTubeFilter()
    tf.SetInputConnection(spline.GetOutputPort())
    tf.SetRadius(radius)
    tf.SetNumberOfSides(20)
    tf.CappingOn()
    tf.Update()
    return tf.GetOutput()


def add_drive(s: Scene, dz=0.0, cables=True):
    x0, x1, y0, y1, z0, z1 = DRV
    s.add(box(x0, x1, y0, y1, z0 + dz, z1 + dz), DRIVE, specular=0.5)
    s.add(box(-42, 42, 25, 128, z1 + dz, z1 + dz + 0.4), LABEL, edges=False)          # top label
    s.add(box(-42, 42, 25, 40, z1 + dz + 0.4, z1 + dz + 0.6), "#3a9a4a", edges=False)  # green stripe
    if cables:
        # Sabrent SATA plug on the drive's connector end, USB cable and the 12 V lead running out past the desk edge
        s.add(box(-34, 10, -9, y0, z0 + dz + 1.5, z0 + dz + 10), PLUG)
        s.add(tube([(-20, -9, z0 + dz + 6), (-22, -30, z0 + dz + 4), (-30, -55, z0 + dz - 6), (-45, -80, z0 + dz - 20)]), CABLE)
        s.add(tube([(0, -9, z0 + dz + 6), (4, -28, z0 + dz + 2), (14, -50, z0 + dz - 10), (30, -70, z0 + dz - 26)], 2.2), CABLE)


def hdd_overview():
    s = Scene()
    s.add(desk(), DESK, opacity=0.28, edges=False)
    for p in (FR, FL):
        s.add(p, FRAME)
    s.add(TR, TRAY)
    s.add(KR, KNOB)
    s.add(KL, KNOB)
    add_pc(s)
    s.add(SL, SLED)
    add_drive(s)
    s.label("A5 cage (as before)", (-78, 10, 22), "l")
    s.label("HDD sled: one print,\nclips onto the frame rails", (-73, 18, -90), "l")
    s.label("Seagate BarraCuda 2 TB (3.5\")", (20, 100, -93.6), "r")
    s.label("Stops at both ends\nhold the drive", (-49.9, 1.5, -100), "l")
    s.label("Sabrent USB plug and\n12 V lead, out past the edge", (-12, -9, -104), "r")
    s.render(HERE / "09_hdd_overview.png", pos=(-470, -560, -70), focal=(0, 60, -78), zoom=1.15)


def hdd_how():
    s = Scene()
    s.add(desk(), DESK, opacity=0.2, edges=False)
    for p in (FR, FL):
        s.add(p, FRAME)
    s.add(TR, TRAY)
    s.add(KR, KNOB)
    s.add(KL, KNOB)
    add_pc(s)
    drop = -70
    s.add(moved(SL, dz=drop), SLED)
    add_drive(s, dz=drop, cables=False)
    for x in (-90, 90):
        s.add(arrow((x, 60, -175), (x, 60, -125), radius=4.5), MOVE, edges=False)
    s.label("1  Drop the drive into the sled,\n    SATA end toward the desk edge", (-40, 100, -163.6), "l")
    s.label("2  Push the sled straight up:\n    4 clips click over the rails", (90, 60, -150), "r")
    s.label("Clip", (73.3, 18, -136.5), "r")
    s.label("Front stops", (-50, 1.5, -170), "l")
    s.render(HERE / "10_hdd_how.png", pos=(-480, -560, -120), focal=(0, 60, -110), zoom=1.0)


def hdd_clip():
    s = Scene()
    s.add(FR, FRAME)
    s.add(TR, TRAY)
    s.add(SL, SLED)
    add_drive(s, cables=False)
    s.label("Clip rides up the rail's\noutside face and snaps\nover its top edge", (70.5, 18, -69.5), "r")
    s.label("Frame rail", (71, 70, -78), "r")
    s.label("Stops beside the tray's\ntab bumps, so it can't slide", (73.3, 6.5, -80), "l")
    s.render(HERE / "11_hdd_clip.png", pos=(330, -200, -40), focal=(68, 40, -88), zoom=1.7)


def hdd_clip_end():
    """Looking along the rail: the clip grips it from above (barb) and below (ledge)."""
    s = Scene()
    s.add(FR, FRAME, opacity=0.35, see_through_edges=True)
    s.add(SL, SLED)
    s.label("Flat underside rests on the rail:\nthe drive's weight can't push it off", (69.0, 18, -71.85), "l")
    s.label("Sloped top: pushes the clip\noutward as it slides up", (69.5, 18, -68.2), "r")
    s.label("Ledge under the rail\nstops it rocking", (66.0, 18, -84.3), "l")
    s.label("Frame rail (see-through)", (66.0, 18, -78), "r")
    s.render(HERE / "12_hdd_clip_end.png", pos=(78, -300, -78), focal=(70, 18, -80), zoom=4.0, parallel=True, scale=22)


if __name__ == "__main__":
    for f in (hdd_overview, hdd_how, hdd_clip, hdd_clip_end):
        f()
