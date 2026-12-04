# Hybrid rigs and cells

## Cells (replacement animation)

`kukla.py slice <film> raw/sheet.png --name bunny_jump --rows 2 --cols 4 --neutral 0`
- Keys the grey background locally, assigns each piece to its grid cell by centroid, crops, and puts every cell on one
  canvas with the **foot point at the same pixel**, so swapping cells never jumps.
- Open `out/slice_<name>.jpg`: red dot = foot anchor, red line = ground. Check every cell: whole body, no neighbour
  fragments, feet on the line. A cell with a crossing warning or a missing limb: regenerate the sheet (new job, new estimate).
- `--grid` cuts at equal grid lines instead: fx sheets and anything with several pieces per cell.

## Rig (one image, many seconds of life)

1. Masks: `kukla.py tool <film> seg_ear_l --model segment --src raw/char.png --text "left ear"` (one job per part;
   SAM 3, $0.005 each). Name parts from the viewer's side as the model sees them; check each mask image.
2. `kukla.py rig <film> raw/char.png --name bunny --part ear_l=raw/seg_ear_l.png --part ear_r=… --part arm_r=… [--z tail=back]`
   - the puppet is cut out first with local ISNet matting (keeps fibre halos, pale bellies; drops studio shadows)
   - every soft fibre pixel goes to its nearest core (body or part), and stray islands the mask missed (ear tips)
     follow their part, so no ghost outline stays on the body
   - parts marked `--z name=back` (tails) get no body fill: they were never covering anything
   - the pivot is where the part touches the body (printed; check it sits at the joint)
   - the body under the part is filled from the local convex hull, with the colour the part sits on (no scarf bleed)
3. Blink: generate a `variant` ("eyes gently closed"), then
   `kukla.py overlay <film> --rig bunny --name blink --variant raw/char_blink.png [--box x0,y0,x1,y1]`.
   The variant is registered to the base (ECC affine), because edit models often re-render the frame a few pixels off;
   the changed region is found automatically. Overlays draw above the parts. Check the printed region and a still.

Good rig parts: ears, arms held close to the body, tails, scarf ends, antennae, leaves, a lantern on a string.
Keep rotations small (ears ±4-20°, arms up to ±40°): bigger swings show the filled body. For a big pose, use a cell.
The rig base should stand in a neutral pose with limbs slightly apart from the torso.
