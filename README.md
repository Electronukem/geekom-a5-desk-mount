# GEEKOM A5 under-desk mount

A screwless, tool-free mount that hangs a GEEKOM A5 mini PC flat under the edge of a desk. It was made for an ErGear standing desk with a 16 mm desktop. All five parts print in PLA on one plate.

![The finished mount under a see-through desk](cad/pictures/01_overview.png)

Two clamp frames hook over the desk edge and tighten with thumb knobs from below. A tray snaps in between them with snap-fit tabs. The A5 slides in with its back panel (ports and exhaust) facing out past the desk edge, so hot air leaves the desk and the side intakes stay open.

![Close-up of one hook](cad/pictures/01b_hook.png)

## Parts

| Part | Qty | File |
|---|---|---|
| Frame, right | 1 | `cad/A5_frame_right.stl` |
| Frame, left (mirror image) | 1 | `cad/A5_frame_left.stl` |
| Tray | 1 | `cad/A5_tray.stl` |
| Thumb knob | 2 | `cad/A5_knob_print_x2.stl` (print it twice) |

The STLs are already oriented for printing. `cad/A5_mount_all_parts.3mf` holds all of them, and `cad/A5_mount_assembly.step` is the assembled model.

## Printing

- **Material:** PLA, all parts. No supports.
- **Settings used:** 0.2 mm layers, 3 walls, 15 % cubic infill. The knob thread (a 16 mm, 3 mm-pitch coarse thread) has been test-printed at 0.2 mm layers.
- **Ready G-code** for an Elegoo Neptune 4 Max with Polymaker PLA (200 °C) is in `cad/gcode/`. It prints both frames, the tray and one knob on one plate:
  - `A5_mount_all_5h20m.gcode`: 0.2 mm layers.
  - `A5_mount_all_FAST_4h23m.gcode`: 0.28 mm layers. It is about an hour quicker, but the threads have not been tested at this layer height.

  Use this G-code only on that printer. For anything else, slice the STLs yourself.

PLA softens at about 55 °C. Keep the PC's exhaust pointed out past the desk edge as shown, and check the knobs again after the first week, because PLA under constant clamping slowly relaxes.

## Assembly

1. **Knobs:** screw a knob up into each frame's threaded boss from below, until the tip is about 4 mm above the boss.
   ![Step 1](cad/pictures/03_step1_knob.png)
2. **First frame:** lay the tray flat with its domes up and its low ridge on the same side as the hooks. Push the first frame onto it until its three tabs click into the rail's slots.
   ![Step 2](cad/pictures/04_step2_tray.png)
3. **Second frame:** push it onto the other end the same way, with the knobs on the outside.
   ![Step 3](cad/pictures/06_step3_cage.png)
4. **Hang the cage:** slide the hooks over the desktop until the frames touch the desk edge. Turn the knobs by hand until they are firm, alternating between them. Don't over-tighten.
   ![Step 4](cad/pictures/07_step4_desk.png)
5. **Load the A5:** slide it in top up, back panel facing out, until it stops at the tall lip.
   ![Step 5](cad/pictures/08_step5_pc.png)

## Other desk thicknesses

The parts fit a 16 mm desktop only. The source model, `cad/A5_mount.sc`, is a SolidCraft design with a `desk_t` parameter. Change it, then re-export the frames.

## Scripts

- `cad/pictures/render_assembly.py` renders the pictures from the meshes in `cad/pictures/meshes/`. It needs Python with `vtk`, `numpy` and `Pillow`.
- `cad/make_gcode.py` slices the plate with PrusaSlicer. It reads its printer and filament settings from a separate local project, so it won't run as-is on another machine.
