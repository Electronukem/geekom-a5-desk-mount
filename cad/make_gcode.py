"""G-code for the GEEKOM A5 desk mount (16 mm desk), for the Elegoo Neptune 4 Max.

Run:  python cad/make_gcode.py                     -> cad/gcode/*.gcode (Polymaker PolyLite PLA)
      python cad/make_gcode.py --filament elegoo   (for the Elegoo PLA instead)
      python cad/make_gcode.py --filament sunlu    (SUNLU PLA+; its files are named ..._SUNLU_<time>)
      python cad/make_gcode.py --filament pctg     (3D-Fuel Pro PCTG; ..._PCTG_<time>)
      python cad/make_gcode.py --knobs 2           (print both knobs, not just the missing one)
      python cad/make_gcode.py --only sled         (just one print: mount or sled)

Uses the same printer, filament and speed settings as SuperSorter (C:/Projects/SuperSorter/cad/
make_gcode.py and slicer_presets.py): Elegoo's stock Neptune 4 Max profile with a bed probe before
every print and the tuned PLA profiles (1.5 mm retraction, wipe, no z-hop).

Everything prints on one plate: both frames, the tray and one knob (the knob from the first test
print fits the new frames, its thread is unchanged). For the shortest print the parts get 3 walls
and 15 % cubic infill, which is plenty for a 0.6 kg PC. Two files come out:
  A5_mount_all_<time>.gcode        0.20 mm layers, the layer height the test print's threads used
  A5_mount_all_FAST_<time>.gcode   0.28 mm layers, about an hour quicker; the threads are coarser
The HDD sled and its two hangers (for a 3.5" drive, hung under the cage) are a print of their own, at 0.28 mm layers:
  A5_hdd_sled_<time>.gcode
Parts stay 25 mm in from the bed's edges and out of the front-right corner (x over 270 mm, y under
150 mm), as on SuperSorter's plates.
"""
from __future__ import annotations

import re
import struct
import subprocess
import sys
import types
from pathlib import Path

HERE = Path(__file__).parent
SUPERSORTER = Path(r"C:\Projects\SuperSorter\cad")
OUT = HERE / "gcode"

# SuperSorter's make_gcode imports print_batches, which builds every SuperSorter part with
# CadQuery. Only its settings are wanted here, so a stand-in module takes its place.
sys.path.insert(0, str(SUPERSORTER))
sys.modules["print_batches"] = types.SimpleNamespace(OUT=OUT, BATCHES=[], printed_before=lambda *a: False)
import make_gcode as ss  # noqa: E402

BED, MARGIN = 420.0, 25.0
KEEP_OUT = (270.0, 0.0, 420.0, 150.0)   # x0, y0, x1, y1

# (stl, x, y) = where the part's front-left corner goes on the bed
PLATE = [("A5_tray.stl", 40, 40), ("A5_frame_right.stl", 40, 180), ("A5_frame_left.stl", 165, 180),
         ("A5_knob_print_x2.stl", 205, 40)]
SECOND_KNOB = ("A5_knob_print_x2.stl", 205, 90)
SETTINGS = {**ss.PRINT, "perimeters": "3", "fill_density": "15%", "skirts": "0"}
VARIANTS = [("", {}), ("_FAST", {"layer_height": "0.28"})]   # (name suffix, settings changed)
# The HDD sled has no threads, so it only gets the quick 0.28 mm layers.
HDD_PLATE = [("A5_hdd_sled.stl", 40, 160), ("A5_hdd_hanger_right.stl", 215, 160), ("A5_hdd_hanger_left.stl", 215, 225)]
HDD_VARIANTS = [("", {"layer_height": "0.28"})]

# SuperSorter's two spools, plus SUNLU PLA+ (black). SUNLU rates its PLA+ at 205-215 °C up to
# 100 mm/s and 215-245 °C above that, bed 50-60 °C. The first HDD sled at 220 °C, 15 mm³/s and
# 1.5 mm retraction strung badly between its four clip towers (150 mm travels across open air).
# Now: 210 °C (215 first layer) at 12 mm³/s, which keeps the walls near 75 mm/s, inside SUNLU's
# low-temperature range, and a longer, quicker retraction. PLA+ is a little denser than plain PLA.
FILAMENTS = {
    **ss.FILAMENTS,
    "sunlu": {**ss.COMMON_FILAMENT, "filament_density": "1.23",
              "temperature": "210", "first_layer_temperature": "215",
              "bed_temperature": "60", "first_layer_bed_temperature": "60",
              "extrusion_multiplier": "0.98",
              "retract_length": "2", "retract_speed": "45", "deretract_speed": "35",
              "filament_max_volumetric_speed": "12", "max_volumetric_speed": "12"},
    # 3D-Fuel Pro PCTG. 3D-Fuel: start from PETG, 260-270 °C (all-metal hotend; the Neptune 4 Max
    # goes to 300 °C), bed 75-80 °C. Unlike PLA it wants little part-cooling fan (layers bond
    # better) and no fan for the first layers; it melts slower, so 9 mm³/s. A short, gentle
    # retraction: PETG-type filaments ooze but clog when pulled back hard. Slower first layer.
    "pctg": {**ss.COMMON_FILAMENT, "filament_type": "PETG", "filament_density": "1.23",
             "temperature": "260", "first_layer_temperature": "265",
             "bed_temperature": "80", "first_layer_bed_temperature": "80",
             "extrusion_multiplier": "0.95",
             "min_fan_speed": "30", "max_fan_speed": "50", "bridge_fan_speed": "80",
             "disable_fan_first_layers": "3", "fan_below_layer_time": "20", "slowdown_below_layer_time": "10",
             "retract_length": "1.2", "retract_speed": "35", "deretract_speed": "30",
             "first_layer_speed": "30",
             "filament_max_volumetric_speed": "9", "max_volumetric_speed": "9"},
}
JOBS = ("mount", "sled")


def read_stl(path: Path) -> list[tuple]:
    d = path.read_bytes()
    n = struct.unpack("<I", d[80:84])[0]
    return [struct.unpack("<12fH", d[84 + 50 * i:134 + 50 * i]) for i in range(n)]


def place(src: Path, x: float, y: float, dst: Path) -> tuple[float, float, float, float]:
    """Copy the STL with its footprint's front-left corner at (x, y), resting on z = 0."""
    tris = read_stl(src)
    xs = [t[k] for t in tris for k in (3, 6, 9)]
    ys = [t[k] for t in tris for k in (4, 7, 10)]
    zs = [t[k] for t in tris for k in (5, 8, 11)]
    dx, dy, dz = x - min(xs), y - min(ys), -min(zs)
    out = bytearray(b"\0" * 80 + struct.pack("<I", len(tris)))
    for t in tris:
        v = list(t)
        for k in (3, 6, 9):
            v[k] += dx
            v[k + 1] += dy
            v[k + 2] += dz
        out += struct.pack("<12fH", *v)
    dst.write_bytes(out)
    return x, y, max(xs) + dx, max(ys) + dy


def check_layout(boxes: list[tuple]) -> None:
    for i, (x0, y0, x1, y1) in enumerate(boxes):
        if x0 < MARGIN or y0 < MARGIN or x1 > BED - MARGIN or y1 > BED - MARGIN:
            sys.exit(f"part {i} is within {MARGIN} mm of the bed edge: {x0, y0, x1, y1}")
        kx0, ky0, kx1, ky1 = KEEP_OUT
        if x1 > kx0 and x0 < kx1 and y1 > ky0 and y0 < ky1:
            sys.exit(f"part {i} reaches into the front-right corner: {x0, y0, x1, y1}")
        for j, (a0, b0, a1, b1) in enumerate(boxes[:i]):
            if x0 < a1 + 8 and a0 < x1 + 8 and y0 < b1 + 8 and b0 < y1 + 8:
                sys.exit(f"parts {j} and {i} are closer than 8 mm")


def main() -> None:
    spool = sys.argv[sys.argv.index("--filament") + 1] if "--filament" in sys.argv else ss.SPOOL
    if spool not in FILAMENTS:
        sys.exit(f"--filament: one of {', '.join(FILAMENTS)}")
    knobs = int(sys.argv[sys.argv.index("--knobs") + 1]) if "--knobs" in sys.argv else 1
    if knobs not in (1, 2):
        sys.exit("--knobs: 1 or 2")
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    if only not in (None, *JOBS):
        sys.exit(f"--only: one of {', '.join(JOBS)}")
    filament = FILAMENTS[spool]
    # The default spool's files keep their plain names; another spool's carry its name.
    spool_tag = "" if spool == ss.SPOOL else f"_{spool.upper()}"
    print(f"Filament: {spool}, nozzle {filament['temperature']} C, {knobs} knob(s)")
    OUT.mkdir(exist_ok=True)
    work = OUT / "work"
    work.mkdir(exist_ok=True)
    jobs = {"mount": ("A5_mount_all", PLATE + [SECOND_KNOB] * (knobs - 1), VARIANTS,
                      ("_2knobs" if knobs == 2 else "") + spool_tag),
            "sled": ("A5_hdd_sled", HDD_PLATE, HDD_VARIANTS, spool_tag)}
    for key, (base, parts, variants, tag) in jobs.items():
        if only in (None, key):
            slice_plate(base, parts, variants, tag, filament, work)
    for f in work.iterdir():
        f.unlink()
    work.rmdir()


def slice_plate(base, parts, variants, tag, filament, work) -> None:
    stls, boxes = [], []
    for i, (stl, x, y) in enumerate(parts):
        dst = work / f"{base}_{i}_{stl}"
        boxes.append(place(HERE / stl, x, y, dst))
        stls.append(str(dst))
    check_layout(boxes)
    for suffix, change in variants:
        name = base + suffix + tag
        for old in OUT.glob(f"{name}_*.gcode"):          # this file's earlier slice, whatever its time
            if re.fullmatch(rf"{re.escape(name)}_\d+h\d+m\.gcode", old.name):
                old.unlink()
        ini = work / f"{name}.ini"
        ini.write_text("\n".join(f"{k} = {v}" for k, v in
                                 {**ss.PRINTER, **SETTINGS, **filament, **change}.items()) + "\n")
        tmp = work / f"{name}.gcode"
        r = subprocess.run([str(ss.SLICER), "--load", str(ini), "--merge", "--dont-arrange", "--export-gcode",
                            "--output", str(tmp), *stls], capture_output=True, text=True)
        if r.returncode or not tmp.exists():
            sys.exit(f"slicing {name} failed:\n{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
        text = tmp.read_text(errors="ignore")
        secs, grams = ss._seconds(text), ss._grams(text)
        dest = OUT / f"{name}_{ss._hm(secs)}.gcode"
        dest.write_text(text)
        tmp.unlink()
        problems = ss.check(dest)
        print(f"{dest.name:44s} {grams:5.0f} g" + ("   PROBLEM: " + "; ".join(problems) if problems else ""))
    print(f"  parts at {[tuple(round(v) for v in b) for b in boxes]}")


if __name__ == "__main__":
    main()
