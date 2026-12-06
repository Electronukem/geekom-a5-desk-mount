"""Pictures for the GEEKOM A5 mount's assembly guide, rendered from the real CAD meshes.

Run with an environment that has VTK, numpy and Pillow (SuperSorter's .venv has all three):
    C:/Projects/SuperSorter/.venv/Scripts/python.exe cad/pictures/render_assembly.py

Meshes: cad/pictures/meshes/asm_*.stl, exported from A5_mount.sc in assembled position
(desk underside at z = 0, desk edge toward -y, frames at +-x). Output: cad/pictures/*.png.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import vtk
from PIL import Image, ImageDraw, ImageFont
from vtk.util.numpy_support import vtk_to_numpy

HERE = Path(__file__).parent
MESH = HERE / "meshes"
W, H, SS = 1400, 900, 2           # final size, supersampling
FONT = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 22)
FONT_B = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22)

FRAME, TRAY, KNOB = "#f0a43a", "#2b9c96", "#4a5260"
PC, DESK, MOVE, HOT = "#3b3f46", "#d9b98a", "#d23a2f", "#e0532f"

# The A5 (117 x 112 x 49.2 mm) resting on the domes, back panel toward the desk edge.
PC_BOX = (-58.5, 58.5, 3.5, 115.5, -69.2, -20.0)
DESK_EDGE = -6.0                  # the frames' uprights touch the edge here
DESK_T = 16.0                     # desk thickness (the CAD parameter desk_t)


def rgb(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def stl(name: str) -> vtk.vtkPolyData:
    r = vtk.vtkSTLReader()
    r.SetFileName(str(MESH / f"asm_{name}.stl"))
    r.Update()
    return r.GetOutput()


def moved(poly, dx=0.0, dy=0.0, dz=0.0, rot_z=0.0, about=(0, 0, 0)):
    t = vtk.vtkTransform()
    t.PostMultiply()
    t.Translate(-about[0], -about[1], -about[2])
    t.RotateZ(rot_z)
    t.Translate(about[0] + dx, about[1] + dy, about[2] + dz)
    f = vtk.vtkTransformPolyDataFilter()
    f.SetInputData(poly)
    f.SetTransform(t)
    f.Update()
    return f.GetOutput()


def box(x0, x1, y0, y1, z0, z1) -> vtk.vtkPolyData:
    c = vtk.vtkCubeSource()
    c.SetBounds(x0, x1, y0, y1, z0, z1)
    c.Update()
    tri = vtk.vtkTriangleFilter()
    tri.SetInputData(c.GetOutput())
    tri.Update()
    return tri.GetOutput()


def arrow(p0, p1, radius=4.0) -> vtk.vtkPolyData:
    """A solid arrow from p0 to p1 (mm)."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0
    length = np.linalg.norm(d)
    src = vtk.vtkArrowSource()
    src.SetTipLength(min(0.45, 22 / length))
    src.SetTipRadius(0.1 * 2.6 * radius / (0.1 * length) * 0.1)
    src.SetShaftRadius(radius / length)
    src.SetTipRadius(2.4 * radius / length)
    src.SetShaftResolution(24)
    src.SetTipResolution(24)
    x = d / length
    z = np.cross(x, [0, 0, 1]) if abs(x[2]) < 0.9 else np.cross(x, [1, 0, 0])
    z /= np.linalg.norm(z)
    y = np.cross(z, x)
    m = vtk.vtkMatrix4x4()
    for i in range(3):
        m.SetElement(i, 0, x[i] * length)
        m.SetElement(i, 1, y[i] * length)
        m.SetElement(i, 2, z[i] * length)
        m.SetElement(i, 3, p0[i])
    t = vtk.vtkTransform()
    t.SetMatrix(m)
    f = vtk.vtkTransformPolyDataFilter()
    f.SetInputConnection(src.GetOutputPort())
    f.SetTransform(t)
    f.Update()
    return f.GetOutput()


def turn_arrow(center, radius, z, start_deg=200, end_deg=500, tube=2.2) -> list[vtk.vtkPolyData]:
    """A curved arrow around a vertical axis (counterclockwise seen from above = clockwise from below)."""
    pts = vtk.vtkPoints()
    n = 60
    for i in range(n + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / n * 0.85)
        pts.InsertNextPoint(center[0] + radius * math.cos(a), center[1] + radius * math.sin(a), z)
    line = vtk.vtkPolyLineSource()
    line.SetNumberOfPoints(n + 1)
    for i in range(n + 1):
        line.SetPoint(i, *pts.GetPoint(i))
    tf = vtk.vtkTubeFilter()
    tf.SetInputConnection(line.GetOutputPort())
    tf.SetRadius(tube)
    tf.SetNumberOfSides(16)
    tf.CappingOn()
    tf.Update()
    a1 = math.radians(start_deg + (end_deg - start_deg) * 0.85)
    a2 = math.radians(end_deg)
    p1 = (center[0] + radius * math.cos(a1), center[1] + radius * math.sin(a1), z)
    p2 = (center[0] + radius * math.cos(a2), center[1] + radius * math.sin(a2), z)
    return [tf.GetOutput(), arrow(p1, p2, radius=tube)]


class Scene:
    def __init__(self):
        self.ren = vtk.vtkRenderer()
        self.ren.SetBackground(1, 1, 1)
        self.ren.SetBackground2(0.93, 0.94, 0.96)
        self.ren.GradientBackgroundOn()
        self.ren.SetUseDepthPeeling(1)
        self.ren.SetMaximumNumberOfPeels(8)
        self.labels = []
        self.edges = []

    def add(self, poly, color, opacity=1.0, edges=True, specular=0.25, see_through_edges=False):
        normals = vtk.vtkPolyDataNormals()
        normals.SetInputData(poly)
        normals.SetFeatureAngle(40)
        normals.SplittingOn()
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(normals.GetOutputPort())
        mapper.ScalarVisibilityOff()   # the STLs carry per-face colors
        a = vtk.vtkActor()
        a.SetMapper(mapper)
        p = a.GetProperty()
        p.SetColor(rgb(color))
        p.SetOpacity(opacity)
        p.SetAmbient(0.36)
        p.SetDiffuse(0.75)
        p.SetSpecular(specular)
        p.SetSpecularPower(25)
        self.ren.AddActor(a)
        if edges and (opacity > 0.5 or see_through_edges):
            self.edges.append((poly, color))
        return a

    def label(self, text, at, side=None):
        self.labels.append((text, at, side))

    def _add_edges(self, cam):
        dark = lambda c: tuple(v * 0.45 for v in rgb(c))
        for poly, color in self.edges:
            fe = vtk.vtkFeatureEdges()
            fe.SetInputData(poly)
            fe.SetFeatureAngle(50)
            fe.BoundaryEdgesOff()
            fe.ManifoldEdgesOff()
            fe.NonManifoldEdgesOff()
            fe.ColoringOff()            # otherwise VTK paints feature edges green
            sil = vtk.vtkPolyDataSilhouette()
            sil.SetInputData(poly)
            sil.SetCamera(cam)
            sil.SetEnableFeatureAngle(0)
            for src, width in ((fe, 1.6), (sil, 2.6)):
                m = vtk.vtkPolyDataMapper()
                m.SetInputConnection(src.GetOutputPort())
                m.SetResolveCoincidentTopologyToPolygonOffset()
                m.ScalarVisibilityOff()
                a = vtk.vtkActor()
                a.SetMapper(m)
                a.GetProperty().SetColor(dark(color))
                a.GetProperty().SetLineWidth(width * SS)
                a.GetProperty().LightingOff()
                self.ren.AddActor(a)

    def render(self, path: Path, pos, focal, zoom=1.0, parallel=False, scale=None, title=None):
        cam = self.ren.GetActiveCamera()
        cam.SetPosition(*pos)
        cam.SetFocalPoint(*focal)
        cam.SetViewUp(0, 0, 1)
        cam.SetViewAngle(24)
        if parallel:
            cam.ParallelProjectionOn()
            cam.SetParallelScale(scale)
        self._add_edges(cam)
        light = vtk.vtkLight()
        light.SetLightTypeToCameraLight()
        light.SetPosition(-0.6, 1.0, 1.0)
        light.SetIntensity(0.75)
        self.ren.AddLight(light)
        key = vtk.vtkLight()
        key.SetLightTypeToSceneLight()
        key.SetPosition(-300, -500, 600)
        key.SetFocalPoint(0, 50, -40)
        key.SetIntensity(0.6)
        self.ren.AddLight(key)
        self.ren.SetAutomaticLightCreation(False)
        if not parallel:
            self.ren.ResetCameraClippingRange()
            cam.Zoom(zoom)
        self.ren.ResetCameraClippingRange()
        win = vtk.vtkRenderWindow()
        win.SetOffScreenRendering(1)
        win.SetAlphaBitPlanes(1)
        win.SetMultiSamples(0)
        win.AddRenderer(self.ren)
        win.SetSize(W * SS, H * SS)
        win.Render()
        grab = vtk.vtkWindowToImageFilter()
        grab.SetInput(win)
        grab.ReadFrontBufferOff()
        grab.Update()
        img = grab.GetOutput()
        arr = vtk_to_numpy(img.GetPointData().GetScalars()).reshape(H * SS, W * SS, -1)[::-1, :, :3]
        pic = Image.fromarray(np.ascontiguousarray(arr)).resize((W, H), Image.LANCZOS)
        anchors = []
        for text, at, side in self.labels:
            self.ren.SetWorldPoint(*at, 1.0)
            self.ren.WorldToDisplay()
            x, y, _ = self.ren.GetDisplayPoint()
            anchors.append((text, (x / SS, H - y / SS), side))
        win.Finalize()
        _callouts(pic, anchors, title)
        pic.save(path)
        print("wrote", path)


def _callouts(pic: Image.Image, anchors, title):
    d = ImageDraw.Draw(pic)
    if title:
        d.text((28, 20), title, font=FONT_B, fill="#1d2126")
    cols = {"l": [], "r": []}
    for text, (x, y), side in anchors:
        cols[side or ("l" if x < W / 2 else "r")].append([y, text, (x, y)])
    for side, items in cols.items():
        items.sort()
        boxes, prev_bottom = [], 70 if title else 20
        for y, text, at in items:
            lines = text.split("\n")
            bw = max(d.textlength(t, font=FONT) for t in lines) + 24
            bh = 30 * len(lines) + 12
            top = max(y - bh / 2, prev_bottom + 10)
            boxes.append((top, bw, bh, lines, at))
            prev_bottom = top + bh
        over = prev_bottom - (H - 16)
        if over > 0:
            boxes = [(t - over, bw, bh, ls, at) for t, bw, bh, ls, at in boxes]
        for top, bw, bh, lines, at in boxes:
            x0 = 20 if side == "l" else W - 20 - bw
            x1 = x0 + bw
            sx = x1 if side == "l" else x0
            sy = top + bh / 2
            d.line([(sx, sy), at], fill="#2a2a2a", width=2)
            r = 5
            d.ellipse([at[0] - r, at[1] - r, at[0] + r, at[1] + r], fill="#2a2a2a")
            d.rounded_rectangle([x0, top, x1, top + bh], radius=8, fill="#fffbe6", outline="#555555", width=2)
            for i, t in enumerate(lines):
                d.text((x0 + 12, top + 5 + 30 * i), t, font=FONT, fill="#1d2126")


# ---------------------------------------------------------------------------------------------
FR, FL, TR, KR, KL = (stl(n) for n in ("Frame_R", "Frame_L", "Tray", "Knob_R", "Knob_L"))
KNOB_AXIS_R, KNOB_AXIS_L = (78.0, 10.0), (-78.0, 10.0)


def desk(x0=-175, x1=175, y1=250):
    return box(x0, x1, DESK_EDGE, y1, 0, DESK_T)


def pc(dy=0.0):
    x0, x1, y0, y1, z0, z1 = PC_BOX
    return box(x0, x1, y0 + dy, y1 + dy, z0, z1)


def add_pc(s: Scene, dy=0.0):
    """The A5 with its back panel marked: an exhaust grille over a row of ports."""
    s.add(pc(dy), PC, specular=0.4)
    y0 = PC_BOX[2] + dy
    for i in range(10):
        x = -45 + i * 10
        s.add(box(x, x + 6, y0 - 0.8, y0, -36, -25), "#8a9099", edges=False)
    for x0, x1 in ((-46, -36), (-30, -14), (-8, 8), (14, 26), (32, 46)):
        s.add(box(x0, x1, y0 - 0.8, y0, -56, -49), "#15171a", edges=False)


def overview():
    s = Scene()
    s.add(desk(), DESK, opacity=0.28, edges=False)
    for p in (FR, FL):
        s.add(p, FRAME)
    s.add(TR, TRAY)
    s.add(KR, KNOB)
    s.add(KL, KNOB)
    add_pc(s)
    for x in (-30, 0, 30):
        s.add(arrow((x, 2, -45), (x, -70, -45), radius=3.2), HOT, edges=False)
    s.label("Clamp frame\n(hooks over the desk)", (-78, 10, 26), "l")
    s.label("Thumb knob", (-78, 10, -38), "l")
    s.label("Tray", (-40, -2, -77), "l")
    s.label("GEEKOM A5", (25, 70, -20), "r")
    s.label("Exhaust blows out\npast the edge", (30, -70, -45), "r")
    s.label("Desk (see-through)", (150, 200, 25), "r")
    s.render(HERE / "01_overview.png", pos=(-420, -600, 330), focal=(0, 45, -35), zoom=1.1)


def hook():
    s = Scene()
    s.add(desk(x0=20, x1=175, y1=120), DESK, opacity=0.28, edges=False)
    s.add(FR, FRAME)
    s.add(KR, KNOB)
    s.label("9 honeycomb windows\n(you see the desk through them)", (78, 14.5, 26), "r")
    s.label("Sweeping front curve", (78, -12.5, 22.5), "l")
    s.label("Rounded tip", (78, 33.8, 19), "r")
    s.label("Thumb knob clamps\nfrom below", (78, -5, -36), "l")
    s.render(HERE / "01b_hook.png", pos=(330, -260, 300), focal=(78, 15, -5), zoom=2.2)


def parts():
    s = Scene()
    s.add(moved(FL, dx=-55), FRAME)
    s.add(moved(FR, dx=55), FRAME)
    s.add(TR, TRAY)
    s.add(moved(KL, dx=-55, dz=-75), KNOB)
    s.add(moved(KR, dx=55, dz=-75), KNOB)
    s.label("Frame (2, mirror images)", (-150, -16, 14), "l")
    s.label("Hook with\nhoneycomb top", (150, 30, 22), "r")
    s.label("Boss with\nthreaded hole", (150, 26, -13), "r")
    s.label("3 slots in\nthe bottom rail", (126, 59, -79), "r")
    s.label("Tray", (-38, 60, -77), "l")
    s.label("Low ridge", (0, 1, -67), "l")
    s.label("Tall lip", (0, 118.5, -62), "r")
    s.label("Thumb knob (2)", (-133, 10, -108), "l")
    s.render(HERE / "02_parts.png", pos=(-260, -560, 260), focal=(0, 55, -45), zoom=1.12)


def step1():
    s = Scene()
    s.add(FR, FRAME)
    s.add(moved(KR, dz=-42), KNOB)
    for p in turn_arrow(KNOB_AXIS_R, 26, -92, start_deg=150, end_deg=420):
        s.add(p, MOVE, edges=False)
    s.add(arrow((78, 10, -125), (78, 10, -95), radius=3.5), MOVE, edges=False)
    s.label("Threaded hole\nunder the hook", (78, -4, -18), "l")
    s.label("Knob: rounded tip first,\nturn clockwise\n(seen from below)", (60, 10, -88), "l")
    s.label("Stop with the tip about\n4 mm above the boss", (78, 10, -8), "r")
    s.render(HERE / "03_step1_knob.png", pos=(380, -330, -300), focal=(78, 40, -40), zoom=1.15)


def step2():
    s = Scene()
    s.add(TR, TRAY)
    s.add(moved(FR, dx=40), FRAME)
    s.add(moved(KR, dx=40, dz=-4), KNOB)
    s.add(arrow((165, -35, -78), (112, -35, -78), radius=4), MOVE, edges=False)
    s.label("3 tabs, each with\na small bump", (68, 117, -76), "r")
    s.label("3 slots in the rail", (101, 59, -76), "r")
    s.label("Push the frame on\nuntil all 3 click", (150, -35, -78), "r")
    s.label("Low ridge: same end\nas the hook", (-20, 1, -67), "l")
    s.label("Hook", (118, 9, 26), "l")
    s.render(HERE / "04_step2_tray.png", pos=(-180, -470, 300), focal=(40, 55, -45), zoom=1.08)


def step2_closeup():
    s = Scene()
    s.add(TR, TRAY)
    s.add(FR, FRAME, opacity=0.3, see_through_edges=True)
    s.label("Bump hooks over the\nrail's outside face", (73.2, 61.3, -76.5), "r")
    s.label("Tab passes through\nthe slot in the rail", (66, 59, -76), "l")
    s.label("Bottom rail\n(see-through)", (66, 76, -72), "r")
    s.label("Tray", (52, 50, -72), "l")
    s.render(HERE / "05_step2_closeup.png", pos=(150, 20, 110), focal=(66, 59, -78), zoom=2.6)


def step3():
    s = Scene()
    s.add(TR, TRAY)
    s.add(FR, FRAME)
    s.add(KR, KNOB)
    s.add(moved(FL, dx=-40), FRAME)
    s.add(moved(KL, dx=-40, dz=-4), KNOB)
    s.add(arrow((-165, -35, -78), (-112, -35, -78), radius=4), MOVE, edges=False)
    s.label("Push the second frame on\nthe same way", (-150, -35, -78), "l")
    s.label("Both hooks and the\nlow ridge at one end", (0, 1, -67), "l")
    s.label("Knobs on the outside", (78, 10, -38), "r")
    s.render(HERE / "06_step3_cage.png", pos=(-260, -470, 280), focal=(-20, 55, -45), zoom=1.08)


def step4():
    s = Scene()
    s.add(box(-60, 60, DESK_EDGE, 250, 0, DESK_T), DESK, opacity=0.9)
    s.add(FR, FRAME)
    s.add(TR, TRAY)
    s.add(KR, KNOB)
    s.add(arrow((100, 10, -75), (100, 10, -44), radius=3.5), MOVE, edges=False)
    s.label("Hook rests on top\nof the desk", (100, 15, 26), "l")
    s.label("Push in until the frame\ntouches the desk edge", (100, -6, 8), "l")
    s.label("Knob tip presses\nthe underside", (100, 10, 0), "r")
    s.label("Turn the knob clockwise\n(seen from below) until firm", (100, 10, -60), "r")
    s.label("Desk, 16 mm thick", (100, 150, 8), "r")
    s.render(HERE / "07_step4_desk.png", pos=(900, 40, -10), focal=(0, 40, -25), parallel=True, scale=105)


def step5():
    s = Scene()
    s.add(desk(), DESK, opacity=0.28, edges=False)
    for p in (FR, FL):
        s.add(p, FRAME)
    s.add(TR, TRAY)
    s.add(KR, KNOB)
    s.add(KL, KNOB)
    add_pc(s, dy=-135)
    s.add(arrow((-90, -150, -45), (-90, -60, -45), radius=4.5), MOVE, edges=False)
    s.label("Back panel (ports and\nexhaust) faces you", (20, -131.5, -45), "r")
    s.label("Slide it in, top up", (-90, -100, -45), "l")
    s.label("Stops at the tall lip", (35, 118.5, -62), "r")
    s.render(HERE / "08_step5_pc.png", pos=(-420, -700, 330), focal=(0, -10, -40), zoom=1.05)


if __name__ == "__main__":
    for f in (overview, hook, parts, step1, step2, step2_closeup, step3, step4, step5):
        f()
