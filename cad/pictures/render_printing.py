"""A picture of the HDD holder plate part-way through printing on the Neptune 4 Max.

Run:  C:/Projects/SuperSorter/.venv/Scripts/python.exe cad/pictures/render_printing.py

The printed part is the real toolpath: every extrusion move of gcode/A5_hdd_sled_PCTG_*.gcode up to a
chosen layer, drawn as a bead of filament, with the layer being printed cut off where the nozzle is.
The rest of each part is shown as a faint ghost (the STL placed where the G-code put it).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import vtk

from PIL import Image, ImageDraw

from render_assembly import FONT_B, HERE, Scene, box

CAD = HERE.parent
GCODE = next((CAD / "gcode").glob("A5_hdd_sled_PCTG_*.gcode"))
STLS = {0: "A5_hdd_sled.stl", 1: "A5_hdd_hanger_right.stl", 2: "A5_hdd_hanger_left.stl"}

STOP_Z = float(sys.argv[1]) if len(sys.argv) > 1 else 8.88     # layer being printed
STOP_FRAC = 0.55                                                  # how much of that layer is done

PLASTIC = "#3f74d9"             # the filament
HOT = "#ff9a3c"                 # the bead just laid
BED, BED_EDGE = "#2a2b2e", "#c9a54a"
METAL, DARK, BRASS = "#b8bec6", "#1e2024", "#c8a03c"


def read_gcode(path: Path):
    """Extrusion runs as (object id, z, feature, [(x, y), ...]) plus the time at each run's start."""
    runs, times = [], []
    x = y = z = 0.0
    f = 3000.0
    obj, feature = -1, ""
    cur = None
    t = 0.0
    for line in path.read_text().splitlines():
        if line.startswith("; printing object"):
            obj = int(re.search(r"id:(\d+)", line).group(1))
            cur = None
            continue
        if line.startswith("; stop printing object"):
            obj = -1
            cur = None
            continue
        if line.startswith(";"):
            if line.startswith(";TYPE:"):
                feature = line[6:]
                cur = None
            elif line.startswith(";Z:"):
                cur = None
            continue
        if not line.startswith(("G1 ", "G0 ")):
            continue
        words = dict((w[0], float(w[1:])) for w in line.split(";")[0].split()[1:] if len(w) > 1)
        nx, ny, nz = words.get("X", x), words.get("Y", y), words.get("Z", z)
        f = words.get("F", f)
        e = words.get("E", 0.0)
        t += float(np.hypot(nx - x, ny - y) + abs(nz - z)) / f * 60
        if e > 0 and (nx, ny) != (x, y) and obj >= 0:
            if cur is None:
                cur = (obj, nz, feature, [(x, y)])
                runs.append(cur)
                times.append(t)
            cur[3].append((nx, ny))
        else:
            cur = None
        x, y, z = nx, ny, nz
    return runs, np.array(times), t


def beads(runs, radius) -> vtk.vtkPolyData:
    pts, lines = vtk.vtkPoints(), vtk.vtkCellArray()
    for _, z, _, xy in runs:
        ids = []
        for x, y in xy:
            ids.append(pts.InsertNextPoint(x, y, z - radius))
        lines.InsertNextCell(len(ids), ids)
    poly = vtk.vtkPolyData()
    poly.SetPoints(pts)
    poly.SetLines(lines)
    clean = vtk.vtkCleanPolyData()      # tube filter chokes on repeated points
    clean.SetInputData(poly)
    clean.PointMergingOff()
    tf = vtk.vtkTubeFilter()
    tf.SetInputConnection(clean.GetOutputPort())
    tf.SetRadius(radius)
    tf.SetNumberOfSides(6)
    tf.CappingOn()
    tf.Update()
    return tf.GetOutput()


def placed_stl(name: str, xy_min) -> vtk.vtkPolyData:
    r = vtk.vtkSTLReader()
    r.SetFileName(str(CAD / name))
    r.Update()
    b = r.GetOutput().GetBounds()
    t = vtk.vtkTransform()
    t.Translate(xy_min[0] - b[0], xy_min[1] - b[2], -b[4])
    tf = vtk.vtkTransformPolyDataFilter()
    tf.SetInputData(r.GetOutput())
    tf.SetTransform(t)
    tf.Update()
    return tf.GetOutput()


def cone(center, r_top, r_bot, height):
    c = vtk.vtkCylinderSource()
    c.SetResolution(32)
    c.SetRadius(1)
    c.SetHeight(1)
    c.CappingOn()
    c.Update()
    # taper: scale each point's radius by its height
    poly = c.GetOutput()
    p = vtk.vtkPoints()
    for i in range(poly.GetNumberOfPoints()):
        px, py, pz = poly.GetPoint(i)       # cylinder axis is y, from -0.5 to 0.5
        k = r_bot + (r_top - r_bot) * (py + 0.5)
        p.InsertNextPoint(center[0] + px * k, center[1] + pz * k, center[2] + (py + 0.5) * height)
    out = vtk.vtkPolyData()
    out.DeepCopy(poly)
    out.SetPoints(p)
    return out


def main():
    runs, times, total = read_gcode(GCODE)
    z_layers = sorted({r[1] for r in runs})
    layer_no = z_layers.index(STOP_Z) + 1
    done = [r for r in runs if r[1] < STOP_Z - 1e-6]
    now = [r for r in runs if abs(r[1] - STOP_Z) < 1e-6]
    now = now[: max(1, int(len(now) * STOP_FRAC))]
    last = runs.index(now[-1])
    est = 3 * 3600 + 31 * 60 + 53                                  # PrusaSlicer's estimate for the plate
    t_in = times[last] / total * est                               # share of the plain feed-rate time
    print(f"layer {layer_no}/{len(z_layers)} at z {STOP_Z}, {t_in / 60:.0f} min of {est / 60:.0f}")

    # where the slicer put each object, from its toolpath
    xy_min = {}
    for o, _, _, xy in runs:
        a = np.array(xy).min(axis=0)
        xy_min[o] = np.minimum(xy_min.get(o, a), a)

    s = Scene()
    s.ren.SetBackground(0.97, 0.97, 0.98)
    s.ren.SetBackground2(0.80, 0.83, 0.88)
    # bed: Neptune 4 Max 420 x 420 textured PEI sheet on its aluminium plate
    s.add(box(-8, 428, -8, 428, -9, -3), METAL, edges=False)
    s.add(box(0, 420, 0, 420, -3, -0.02), BED, edges=False, specular=0.05)
    for x0, x1, y0, y1 in ((0, 420, 0, 1.2), (0, 420, 418.8, 420), (0, 1.2, 0, 420), (418.8, 420, 0, 420)):
        s.add(box(x0, x1, y0, y1, -0.02, 0), BED_EDGE, edges=False)

    radius = 0.23
    s.add(beads(done, radius), PLASTIC, edges=False, specular=0.45)
    s.add(beads(now[:-1], radius), PLASTIC, edges=False, specular=0.45)
    s.add(beads(now[-1:], radius), HOT, edges=False, specular=0.45)
    for o, name in STLS.items():
        s.add(placed_stl(name, xy_min[o]), PLASTIC, opacity=0.13, see_through_edges=True)

    # print head over the end of the last bead, gantry along x
    nx, ny = now[-1][3][-1]
    nz = STOP_Z
    s.add(cone((nx, ny, nz), 3.6, 0.5, 5), BRASS, edges=False, specular=0.8)
    s.add(box(nx - 3.5, nx + 3.5, ny - 3.5, ny + 3.5, nz + 5, nz + 11), METAL, edges=False, specular=0.6)
    s.add(box(nx - 9, nx + 9, ny - 9, ny + 9, nz + 11, nz + 22), "#c9cdd2", specular=0.6)    # heater block
    s.add(box(nx - 22, nx + 22, ny - 14, ny + 16, nz + 30, nz + 78), DARK, specular=0.3)     # head cover
    s.add(box(nx - 17, nx + 17, ny - 14.6, ny - 14, nz + 40, nz + 72), "#3a3f47", edges=False)
    s.add(box(nx - 24, nx + 24, ny - 12, ny + 12, nz + 22, nz + 30), "#33373e", edges=False)  # cooling duct
    s.add(box(-45, 465, ny + 16, ny + 52, nz + 48, nz + 84), "#9aa1aa", specular=0.4)        # X gantry beam

    s.label(f"Nozzle at 265 °C laying\n{now[-1][2].lower()}", (nx, ny, nz + 1), "r")
    sx, sy = xy_min[0]
    s.label("HDD holder:\nhoneycomb floor done,\nwalls going up", (sx + 77, sy + 5, STOP_Z), "l")
    s.label("Still to print\n(see-through)", (sx + 25, sy + 152, 19), "l")
    hx, hy = xy_min[2]
    s.label("Hangers, printed\nlying on their side", (hx + 52, hy + 46, STOP_Z), "r")
    s.label("Textured bed at 80 °C", (285, 135, 0), "r")
    h, m = divmod(int(t_in // 60), 60)
    eh, em = divmod(int(est // 60), 60)
    title = (f"Printing the HDD holder in 3D-Fuel PCTG: layer {layer_no} of {len(z_layers)} "
             f"(z = {STOP_Z:.2f} mm), about {h} h {m:02d} m into {eh} h {em:02d} m")
    allxy = np.array([p for r in runs for p in r[3]])
    (x0, y0), (x1, y1) = allxy.min(axis=0), allxy.max(axis=0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    print("plate", x0, y0, x1, y1, "nozzle", nx, ny, now[-1][2])
    out = HERE / "13_hdd_printing.png"
    s.render(out, pos=(cx - 170, cy - 470, 520), focal=(cx, cy + 5, 0), zoom=1.45)
    pic = Image.open(out)                   # title on a card: the gantry runs behind the top edge
    d = ImageDraw.Draw(pic)
    w = d.textlength(title, font=FONT_B)
    d.rounded_rectangle([16, 14, 40 + w, 58], radius=8, fill="#ffffff", outline="#555555", width=2)
    d.text((28, 21), title, font=FONT_B, fill="#1d2126")
    pic.save(out)


if __name__ == "__main__":
    main()
