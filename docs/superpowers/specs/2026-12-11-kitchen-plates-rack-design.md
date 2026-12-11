# Kitchen Scene: Dual Plates + Dish Rack

Date: 2026-12-11  
Status: approved (approach A)  
Scene: `resources/scenes/skye_696_kitchen_dishwash.xml`

## Goal

Refine the MuJoCo back-kitchen dishwash scene to match reference photos:

1. Keep robot, stainless counter, hood dishwasher, dish rack, plates.
2. Remove counter clutter (existing black/white bins).
3. Remodel large and small plates from 3-view photos; store in two asset directories.
4. Place **10 large** + **10 small** plates: small vertical in rack, large stacked on counter.

## Decisions

| Item | Choice |
|------|--------|
| Modeling | Procedural surface-of-revolution STL (profile from photos) |
| Placement | Mixed (C): rack = 10 small vertical; counter = 10 large stacked |
| Rack fidelity | Simplified wire geometry (boxes/capsules), not dense mesh |
| Old asset | Keep `plate_8inch.stl` on disk; stop referencing it from scene |

## Asset layout

```
resources/scenes/meshes/
  large_plate/
    large_plate.stl
    large_plate_inertial.txt
  small_plate/
    small_plate.stl
    small_plate_inertial.txt
resources/scripts/generate_plates.py
resources/scenes/skye_696_kitchen_dishwash.xml
```

### Plate parameters (initial)

| | Large | Small |
|--|-------|-------|
| Outer diameter | 0.25 m (IKEA OFTAST-class) | 0.17 m |
| Profile | Shallow rim, wide flat well | Slightly deeper / more flared wall |
| Mass | ~0.45 kg | ~0.25 kg |
| Inertia | Thin-disk approx about COM | Same method |
| Material | Existing `mat_plate` (glossy white) | Same |

`generate_plates.py` writes STL + `*_inertial.txt` (mass, COM, diaginertia). Scene XML embeds those numbers (same pattern as current `plate_8inch`).

## Scene layout

**Keep**

- Skye 696 include
- Counter, dishwasher, floor tapes, walls, kitchen lights/cameras

**Remove**

- `bin_black`, `bin_white`

**Add**

1. `dish_rack` body near robot-side counter (~`pos 1.05 -0.55 0.925`), fixed (no freejoint).
   - Bottom frame + vertical slot posts (use `mat_rack`).
   - Collision enabled so upright plates rest in slots.
2. `plate_large_01` … `plate_large_10`: stacked on counter (dishwasher-side / center), `freejoint`, class `plate_large`.
3. `plate_small_01` … `plate_small_10`: upright in rack slots, spaced along rack long axis, ~90° tilt, `freejoint`, class `plate_small`.

Stack pitch follows large-plate mesh height (+ small clearance). Slot pitch fits 10 small plates without interpenetration at spawn.

## Physics / collision

- Defaults: `plate_large` / `plate_small` with mesh geom, friction `0.9 0.01 0.0005`, `condim="4"`, same `solref`/`solimp` as current plates.
- All plates: `freejoint` (graspable / droppable).
- Rack: static collision geometry; no freejoint.
- Counter / dishwasher friction unchanged.

## Verification

1. Load XML in MuJoCo without error.
2. Forward-sim a few seconds: large stack stays upright; small plates remain in rack slots (no immediate fall-through).
3. Render overview preview (`kitchen_overview`); update `print_scene_poses.py` body name list for new plate/rack names.
4. Optional: regenerate `skye_696_kitchen_preview.png`.

## Out of scope

- Photogrammetry / textured plate meshes
- Dense real wire-basket STL
- Left-table clutter assets (intentionally absent)
- Dishwasher articulation / wash cycle
- Policy / RL training changes

## Success criteria

- Two directories with large/small plate meshes + inertia files.
- Scene shows robot + dishwasher + rack + 10 large + 10 small as specified.
- Bins gone; no reference to `plate_8inch` in scene XML.
- Preview / short sim confirms stable initial pose.
