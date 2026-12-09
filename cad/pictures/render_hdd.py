"""Pictures of the HDD sled that hangs under the A5 cage (3.5" Seagate BarraCuda + Sabrent USB adapter).

Run:  C:/Projects/SuperSorter/.venv/Scripts/python.exe cad/pictures/render_hdd.py
Uses the scene helpers and meshes of render_assembly.py, plus meshes/asm_HDD_Sled.stl and asm_Hanger_*.stl.

The sled hangs on two hangers. Each hanger hooks over a frame's top bar (just under the desk) with a
lip whose tip turns down behind the bar, and sits with a ledge under the frame's bottom rail. The sled
locks onto the hangers' foot plates with a bayonet: lift, push back 10 mm, lower into the notches.
"""
from __future__ import annotations

import vtk

from render_assembly import (DESK, FRAME, HERE, KNOB, MOVE, TRAY, FL, FR, KL, KR, TR, Scene, add_pc, arrow,
                             box, desk, moved, stl)

SLED, HANGER = "#5a7bd8", "#9b6fd6"
DRIVE, LABEL, PLUG, CABLE = "#8b929b", "#e9ecef", "#1c1e22", "#2a2d33"
SL, HR, HL = stl("HDD_Sled"), stl("Hanger_R"), stl("Hanger_L")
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


def add_drive(s: Scene, dy=0.0, dz=0.0, cables=True):
    x0, x1, y0, y1, z0, z1 = DRV
    y0, y1, z0, z1 = y0 + dy, y1 + dy, z0 + dz, z1 + dz
    s.add(box(x0, x1, y0, y1, z0, z1), DRIVE, specular=0.5)
    s.add(box(-42, 42, y0 + 22, y0 + 125, z1, z1 + 0.4), LABEL, edges=False)          # top label
    s.add(box(-42, 42, y0 + 22, y0 + 37, z1 + 0.4, z1 + 0.6), "#3a9a4a", edges=False)  # green stripe
    if cables:
        # Sabrent SATA plug on the drive's connector end, USB cable and the 12 V lead running out past the desk edge
        s.add(box(-34, 10, y0 - 12, y0, z0 + 1.5, z0 + 10), PLUG)
        s.add(tube([(-20, y0 - 12, z0 + 6), (-22, -30, z0 + 4), (-30, -55, z0 - 6), (-45, -80, z0 - 20)]), CABLE)
        s.add(tube([(0, y0 - 12, z0 + 6), (4, -28, z0 + 2), (14, -50, z0 - 10), (30, -70, z0 - 26)], 2.2), CABLE)


def clip_y(poly, y_min):
    """The part of a mesh behind the plane y = y_min (for views along the frame)."""
    plane = vtk.vtkPlane()
    plane.SetOrigin(0, y_min, 0)
    plane.SetNormal(0, 1, 0)
    c = vtk.vtkClipPolyData()
    c.SetInputData(poly)
    c.SetClipFunction(plane)
    c.Update()
    return c.GetOutput()


def add_cage(s: Scene, desk_opacity=0.28):
    s.add(desk(), DESK, opacity=desk_opacity, edges=False)
    for p in (FR, FL):
        s.add(p, FRAME)
    s.add(TR, TRAY)
    s.add(KR, KNOB)
    s.add(KL, KNOB)
    add_pc(s)


def hdd_overview():
    s = Scene()
    add_cage(s)
    s.add(HR, HANGER)
    s.add(HL, HANGER)
    s.add(SL, SLED)
    add_drive(s)
    s.label("Hanger hooks over the frame's\ntop bar, just under the desk", (-73, 68, -40), "l")
    s.label("Sled locks onto both hangers", (-77.2, 40, -100), "l")
    s.label("Seagate BarraCuda 2 TB (3.5\")", (20, 100, -93.6), "r")
    s.label("Sabrent USB plug and\n12 V lead, out past the edge", (-12, -9, -104), "r")
    s.render(HERE / "09_hdd_overview.png", pos=(-470, -560, -70), focal=(0, 60, -70), zoom=1.1)


def hdd_how():
    s = Scene()
    add_cage(s, desk_opacity=0.2)
    s.add(HR, HANGER)
    s.add(HL, HANGER)
    dy, dz = -10, -45
    s.add(moved(SL, dy=dy, dz=dz), SLED)
    add_drive(s, dy=dy, dz=dz, cables=False)
    for x in (-95, 95):
        s.add(arrow((x, 60, -170), (x, 60, -125), radius=4.5), MOVE, edges=False)
    s.add(arrow((-100, 5, -150), (-100, 45, -150), radius=4), MOVE, edges=False)
    s.label("1  Hook each hanger over its frame's top bar,\n    then swing its foot in under the rail", (-73, 68, -40), "l")
    s.label("2  Lift the sled (drive inside) so the\n    hanger feet drop into its side slots", (95, 60, -150), "r")
    s.label("3  Push it 10 mm toward the back,\n    then let it down: it drops into the notches", (-100, 25, -150), "l")
    s.render(HERE / "10_hdd_how.png", pos=(-480, -560, -120), focal=(0, 60, -95), zoom=0.95)


def hdd_lock():
    """From outside: the hanger's foot plate in the sled's slot, its two pins seated in the notches."""
    s = Scene()
    s.add(FR, FRAME)
    s.add(TR, TRAY)
    s.add(HR, HANGER)
    s.add(SL, SLED, opacity=0.35, see_through_edges=True)
    s.label("Pin seated in its notch:\nthe sled's weight holds it down", (74.3, 66.5, -103.5), "l")
    s.label("To take it off: lift 4 mm,\npull 10 mm forward, lower", (74.3, 82.5, -99.2), "r")
    s.label("Sled side slot (see-through)", (77.2, 105, -100), "r")
    s.label("Hanger foot plate", (74.3, 58, -94), "l")
    s.render(HERE / "11_hdd_lock.png", pos=(400, 75, -100), focal=(74, 75, -100), parallel=True, scale=38)


def hdd_hook_end():
    """Looking along the frame: the hanger's lip over the top bar, its ledge under the rail."""
    s = Scene()
    s.add(clip_y(FR, 56), FRAME, opacity=0.35, see_through_edges=True)
    s.add(HR, HANGER)
    s.add(clip_y(SL, 56), SLED)
    s.label("Lip rests on the top bar; its tip\nturns down behind it, so it can't slip off", (59.3, 82, -9), "l")
    s.label("Ledge under the bottom rail:\nthe hanger can't lift or rock", (64, 82, -86), "l")
    s.label("Frame (see-through)", (66, 82, -45), "r")
    s.label("Sled slot holds the hanger's foot", (77.2, 82, -100), "r")
    s.render(HERE / "12_hdd_hook_end.png", pos=(70, -400, -55), focal=(70, 82, -55), parallel=True, scale=68)


if __name__ == "__main__":
    for f in (hdd_overview, hdd_how, hdd_lock, hdd_hook_end):
        f()
