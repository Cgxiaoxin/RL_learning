# Kitchen Dual Plates + Dish Rack Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remodel large/small plates into two asset dirs, add a simplified dish rack, and update the MuJoCo kitchen scene with 10 stacked large plates + 10 upright small plates (bins removed).

**Architecture:** Procedural surface-of-revolution STLs via `generate_plates.py`; scene XML references new meshes/classes; rack is fixed primitive collision geometry on the robot-side counter.

**Tech Stack:** Python 3.11+, NumPy, trimesh (available), MuJoCo 3.x, existing scene XML patterns.

## Global Constraints

- Spec: `docs/superpowers/specs/2026-12-11-kitchen-plates-rack-design.md`
- Placement: rack = 10 small vertical; counter = 10 large stacked
- Large Ø=0.25 m, mass≈0.45 kg; small Ø=0.17 m, mass≈0.25 kg
- Keep `plate_8inch.stl` on disk; scene must not reference it
- Do not commit unless the user explicitly asks (user git rule overrides frequent-commit habit)
- Paths under `/data/coding/RL_learning/`

## File map

| Path | Role |
|------|------|
| `resources/scripts/generate_plates.py` | Create large/small STL + inertial txt |
| `resources/scenes/meshes/large_plate/*` | Large plate assets |
| `resources/scenes/meshes/small_plate/*` | Small plate assets |
| `resources/scenes/skye_696_kitchen_dishwash.xml` | Scene: rack, 20 plates, no bins |
| `resources/scripts/print_scene_poses.py` | Update body name list |
| `resources/scripts/preview_kitchen_scene.py` | Load + short sim + save overview PNG |
| `resources/scenes/skye_696_kitchen_preview.png` | Regenerated preview |

---

### Task 1: Plate mesh generator

**Files:**
- Create: `resources/scripts/generate_plates.py`
- Create: `resources/scenes/meshes/large_plate/large_plate.stl`
- Create: `resources/scenes/meshes/large_plate/large_plate_inertial.txt`
- Create: `resources/scenes/meshes/small_plate/small_plate.stl`
- Create: `resources/scenes/meshes/small_plate/small_plate_inertial.txt`
- Test: run generator; assert STL exists and diameter/height in range

**Interfaces:**
- Produces:
  - `generate_all(out_root: Path) -> None` writing both plate dirs under `out_root`
  - STL sitting on XY plane, z≥0, centered at origin (match old `plate_8inch` convention)
  - Inertial file format:
    ```
    mass=<float>
    com=<cx> <cy> <cz>
    diaginertia=<ixx> <iyy> <izz>
    ```

- [ ] **Step 1: Write generator script**

Create `resources/scripts/generate_plates.py`:

```python
#!/usr/bin/env python3
"""Generate large/small dinner-plate STLs (surface of revolution) + inertial txt."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import trimesh


@dataclass(frozen=True)
class PlateSpec:
    name: str
    outer_r: float
    height: float
    well_r_frac: float
    well_depth_frac: float
    foot_r_frac: float
    foot_h: float
    wall: float
    mass: float


LARGE = PlateSpec(
    name="large_plate",
    outer_r=0.125,
    height=0.022,
    well_r_frac=0.62,
    well_depth_frac=0.55,
    foot_r_frac=0.35,
    foot_h=0.003,
    wall=0.0035,
    mass=0.45,
)
SMALL = PlateSpec(
    name="small_plate",
    outer_r=0.085,
    height=0.028,
    well_r_frac=0.58,
    well_depth_frac=0.65,
    foot_r_frac=0.32,
    foot_h=0.0025,
    wall=0.003,
    mass=0.25,
)


def _profile(spec: PlateSpec, n: int = 48) -> np.ndarray:
    """Return (N,2) rz polyline: outer silhouette then inner cavity (closed)."""
    R, H = spec.outer_r, spec.height
    rw = R * spec.well_r_frac
    dw = H * spec.well_depth_frac
    rf = R * spec.foot_r_frac
    w = spec.wall
    # outer: foot bottom -> outer rim -> top rim
    outer = np.array(
        [
            [0.0, 0.0],
            [rf, 0.0],
            [rf, spec.foot_h],
            [R - w * 0.5, spec.foot_h + 0.002],
            [R, H * 0.55],
            [R, H],
            [rw + w, H],
            [rw, H - dw],
            [0.0, H - dw],
        ],
        dtype=float,
    )
    # densify along polyline
    pts = [outer[0]]
    for a, b in zip(outer[:-1], outer[1:]):
        for t in np.linspace(0, 1, max(2, n // (len(outer) - 1)), endpoint=False)[1:]:
            pts.append(a + t * (b - a))
        pts.append(b)
    return np.asarray(pts)


def build_mesh(spec: PlateSpec, sections: int = 64) -> trimesh.Trimesh:
    prof = _profile(spec)
    # revolve around Z: trimesh creation via annulus strips
    theta = np.linspace(0, 2 * np.pi, sections, endpoint=False)
    verts = []
    for r, z in prof:
        for th in theta:
            verts.append([r * np.cos(th), r * np.sin(th), z])
    verts = np.asarray(verts, dtype=np.float64)
    n_r, n_t = len(prof), sections
    faces = []
    for i in range(n_r - 1):
        for j in range(n_t):
            j2 = (j + 1) % n_t
            a = i * n_t + j
            b = i * n_t + j2
            c = (i + 1) * n_t + j2
            d = (i + 1) * n_t + j
            faces.append([a, b, c])
            faces.append([a, c, d])
    # cap center well bottom + foot bottom lightly
    mesh = trimesh.Trimesh(vertices=verts, faces=np.asarray(faces), process=True)
    mesh.remove_unreferenced_vertices()
    if mesh.volume < 0:
        mesh.invert()
    # shift so min z == 0
    mesh.apply_translation([0, 0, -mesh.bounds[0, 2]])
    return mesh


def thin_disk_inertia(mass: float, radius: float, com_z: float) -> tuple[float, np.ndarray]:
    ixx = iyy = 0.25 * mass * radius**2 + (1.0 / 12.0) * mass * (0.02**2)
    izz = 0.5 * mass * radius**2
    return mass, np.array([0.0, 0.0, com_z]), np.array([ixx, iyy, izz])


def write_inertial(path: Path, mass: float, com: np.ndarray, diag: np.ndarray) -> None:
    path.write_text(
        f"mass={mass}\n"
        f"com={com[0]} {com[1]} {com[2]}\n"
        f"diaginertia={diag[0]} {diag[1]} {diag[2]}\n"
    )


def export_plate(spec: PlateSpec, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    mesh = build_mesh(spec)
    stl_path = out_dir / f"{spec.name}.stl"
    mesh.export(stl_path)
    # COM ~ mid height of solid; use mesh if volume ok else height/2
    if mesh.is_volume and mesh.volume > 1e-8:
        com = mesh.center_mass
    else:
        com = np.array([0.0, 0.0, spec.height * 0.4])
    mass, com_out, diag = thin_disk_inertia(spec.mass, spec.outer_r, float(com[2]))
    write_inertial(out_dir / f"{spec.name}_inertial.txt", mass, com_out, diag)
    extents = mesh.extents
    print(f"{spec.name}: extents={extents}, mass={mass}, com={com_out}, diag={diag}")


def generate_all(out_root: Path) -> None:
    export_plate(LARGE, out_root / "large_plate")
    export_plate(SMALL, out_root / "small_plate")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--out-root",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "scenes" / "meshes",
    )
    args = ap.parse_args()
    generate_all(args.out_root)


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Run generator**

```bash
cd /data/coding/RL_learning && python resources/scripts/generate_plates.py
```

Expected: prints extents for both plates; creates 4 files under `resources/scenes/meshes/{large,small}_plate/`.

- [ ] **Step 3: Sanity-check dimensions**

```bash
python - <<'PY'
from pathlib import Path
import trimesh
root = Path('resources/scenes/meshes')
for name, dmin, dmax, hmax in [
    ('large_plate', 0.24, 0.26, 0.04),
    ('small_plate', 0.16, 0.18, 0.045),
]:
    m = trimesh.load(root/name/f'{name}.stl', force='mesh')
    e = m.extents
    assert dmin <= e[0] <= dmax and dmin <= e[1] <= dmax, (name, e)
    assert e[2] <= hmax and e[2] > 0.01, (name, e)
    assert abs(m.bounds[0,2]) < 1e-4, m.bounds
    print('OK', name, e)
PY
```

Expected: `OK large_plate ...` and `OK small_plate ...`.

If assert fails, tune `PlateSpec` height/profile and re-run Step 2.

---

### Task 2: Rewrite scene XML (rack + 20 plates, remove bins)

**Files:**
- Modify: `resources/scenes/skye_696_kitchen_dishwash.xml` (full worldbody plate/bin section)
- Consumes: STL paths and inertial numbers from Task 1 files

**Interfaces:**
- Body names: `dish_rack`, `plate_large_01`…`10`, `plate_small_01`…`10`
- Mesh assets: `large_plate`, `small_plate`
- Default classes: `plate_large`, `plate_small`

- [ ] **Step 1: Read inertial files into numbers for XML**

```bash
cat resources/scenes/meshes/large_plate/large_plate_inertial.txt
cat resources/scenes/meshes/small_plate/small_plate_inertial.txt
```

- [ ] **Step 2: Replace asset/default/worldbody plate+bin section**

In `skye_696_kitchen_dishwash.xml`:

1. Update header comment: mixed rack/stack layout.
2. In `<asset>` replace `plate_8inch` mesh with:

```xml
    <mesh name="large_plate" file="/data/coding/RL_learning/resources/scenes/meshes/large_plate/large_plate.stl"/>
    <mesh name="small_plate" file="/data/coding/RL_learning/resources/scenes/meshes/small_plate/small_plate.stl"/>
```

3. Replace `<default class="plate">` with:

```xml
  <default>
    <default class="plate_large">
      <geom type="mesh" mesh="large_plate" material="mat_plate" contype="1" conaffinity="1"
            friction="0.9 0.01 0.0005" condim="4" solref="0.004 1" solimp="0.9 0.95 0.001"/>
    </default>
    <default class="plate_small">
      <geom type="mesh" mesh="small_plate" material="mat_plate" contype="1" conaffinity="1"
            friction="0.9 0.01 0.0005" condim="4" solref="0.004 1" solimp="0.9 0.95 0.001"/>
    </default>
  </default>
```

4. Delete `bin_black` and `bin_white` bodies entirely.

5. Insert dish rack (robot-side, −Y) after dishwasher:

```xml
    <!-- white wire dish rack (simplified), robot-side counter -->
    <body name="dish_rack" pos="1.05 -0.55 0.925">
      <!-- outer frame -->
      <geom name="rack_base" type="box" size="0.22 0.16 0.008" pos="0 0 0.008" material="mat_rack"
            friction="0.8 0.01 0.001"/>
      <geom name="rack_rail_x1" type="box" size="0.22 0.006 0.06" pos="0 -0.15 0.07" material="mat_rack"/>
      <geom name="rack_rail_x2" type="box" size="0.22 0.006 0.06" pos="0  0.15 0.07" material="mat_rack"/>
      <geom name="rack_rail_y1" type="box" size="0.006 0.16 0.06" pos="-0.21 0 0.07" material="mat_rack"/>
      <geom name="rack_rail_y2" type="box" size="0.006 0.16 0.06" pos=" 0.21 0 0.07" material="mat_rack"/>
      <!-- 9 divider posts → 10 slots along +X -->
      <geom name="rack_post_0" type="cylinder" size="0.004 0.07" pos="-0.18 0 0.08" material="mat_rack"/>
      <geom name="rack_post_1" type="cylinder" size="0.004 0.07" pos="-0.14 0 0.08" material="mat_rack"/>
      <geom name="rack_post_2" type="cylinder" size="0.004 0.07" pos="-0.10 0 0.08" material="mat_rack"/>
      <geom name="rack_post_3" type="cylinder" size="0.004 0.07" pos="-0.06 0 0.08" material="mat_rack"/>
      <geom name="rack_post_4" type="cylinder" size="0.004 0.07" pos="-0.02 0 0.08" material="mat_rack"/>
      <geom name="rack_post_5" type="cylinder" size="0.004 0.07" pos=" 0.02 0 0.08" material="mat_rack"/>
      <geom name="rack_post_6" type="cylinder" size="0.004 0.07" pos=" 0.06 0 0.08" material="mat_rack"/>
      <geom name="rack_post_7" type="cylinder" size="0.004 0.07" pos=" 0.10 0 0.08" material="mat_rack"/>
      <geom name="rack_post_8" type="cylinder" size="0.004 0.07" pos=" 0.14 0 0.08" material="mat_rack"/>
      <geom name="rack_post_9" type="cylinder" size="0.004 0.07" pos=" 0.18 0 0.08" material="mat_rack"/>
    </body>
```

6. Replace old `plate_L*` / `plate_R*` with 10 large stacked + 10 small upright.

Large stack (counter center, dishwasher-ish +Y side of mid):

Use stack pitch `0.024` (large height + clearance). Counter top contact z ≈ `0.925`.  
Paste inertial from Step 1 (example placeholders — **replace with real numbers**):

```xml
    <!-- 10 large plates stacked on counter -->
    <body name="plate_large_01" pos="0.95 0.25 0.925">
      <freejoint name="plate_large_01_free"/>
      <inertial pos="0 0 COM_Z_L" mass="MASS_L" diaginertia="IXX_L IYY_L IZZ_L"/>
      <geom class="plate_large" name="plate_large_01_geom"/>
    </body>
```

Repeat `plate_large_02`…`10` with z = `0.925 + (i-1)*0.024`.

Small plates upright in rack: world pos ≈ rack origin + slot offset; rotate so plate plane is YZ (euler — MuJoCo quat).

Use `quat="0.707 0 0.707 0"` (90° about Y) so rim stands vertical; bottom near rack base:

```xml
    <!-- 10 small plates upright in dish_rack slots -->
    <body name="plate_small_01" pos="0.87 -0.55 1.01" quat="0.7071068 0 0.7071068 0">
      <freejoint name="plate_small_01_free"/>
      <inertial pos="0 0 COM_Z_S" mass="MASS_S" diaginertia="IXX_S IYY_S IZZ_S"/>
      <geom class="plate_small" name="plate_small_01_geom"/>
    </body>
```

Slot x world positions: `1.05 + x_local` for x_local in `[-0.18,-0.14,...,0.18]` (10 values matching posts mid-slots: use midpoints between posts, e.g. `-0.16,-0.12,...,0.16`).  
All share y=`-0.55`, z≈`1.01` (tune so foot sits on rack_base without deep penetration).

- [ ] **Step 3: XML load smoke test**

```bash
python - <<'PY'
import mujoco
m = mujoco.MjModel.from_xml_path('resources/scenes/skye_696_kitchen_dishwash.xml')
print('nq', m.nq, 'nbody', m.nbody, 'ngeom', m.ngeom)
assert mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, 'dish_rack') >= 0
for i in range(1, 11):
    assert mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, f'plate_large_{i:02d}') >= 0
    assert mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, f'plate_small_{i:02d}') >= 0
assert mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, 'bin_black') < 0
print('load OK')
PY
```

Expected: `load OK`. If mesh path/XML error, fix paths/quat/inertial.

---

### Task 3: Pose helper + preview / stability check

**Files:**
- Modify: `resources/scripts/print_scene_poses.py`
- Create: `resources/scripts/preview_kitchen_scene.py`
- Update: `resources/scenes/skye_696_kitchen_preview.png`

**Interfaces:**
- Preview CLI: `python resources/scripts/preview_kitchen_scene.py [--steps N] [--out PATH]`
- Pose script lists `dish_rack` + `plate_large_*` + `plate_small_*`

- [ ] **Step 1: Update `print_scene_poses.py` names list**

Replace plate name list with:

```python
    names = [
        "base_link",
        "Arm_L_TCP",
        "Arm_R_TCP",
        "counter",
        "dishwasher",
        "dish_rack",
        *[f"plate_large_{i:02d}" for i in range(1, 11)],
        *[f"plate_small_{i:02d}" for i in range(1, 11)],
    ]
```

- [ ] **Step 2: Write preview script**

Create `resources/scripts/preview_kitchen_scene.py`:

```python
#!/usr/bin/env python3
"""Load kitchen scene, step physics briefly, save overview camera PNG."""
from __future__ import annotations

import argparse
from pathlib import Path

import mujoco
import numpy as np

DEFAULT_XML = Path(__file__).resolve().parents[1] / "scenes" / "skye_696_kitchen_dishwash.xml"
DEFAULT_OUT = Path(__file__).resolve().parents[1] / "scenes" / "skye_696_kitchen_preview.png"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--xml", type=Path, default=DEFAULT_XML)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--steps", type=int, default=400)
    args = ap.parse_args()

    model = mujoco.MjModel.from_xml_path(str(args.xml))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    for _ in range(args.steps):
        mujoco.mj_step(model, data)

    # drop check: small plates should stay above counter (~0.9)
    for i in range(1, 11):
        bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, f"plate_small_{i:02d}")
        z = data.xpos[bid, 2]
        assert z > 0.85, f"plate_small_{i:02d} fell through z={z}"
        bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, f"plate_large_{i:02d}")
        z = data.xpos[bid, 2]
        assert z > 0.85, f"plate_large_{i:02d} fell through z={z}"

    renderer = mujoco.Renderer(model, height=720, width=1280)
    cam = mujoco.MjvCamera()
    mujoco.mjv_defaultFreeCamera(model, cam)
    # use named camera
    cid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_CAMERA, "kitchen_overview")
    renderer.update_scene(data, camera="kitchen_overview" if cid >= 0 else cam)
    rgb = renderer.render()
    try:
        import imageio.v2 as imageio
        imageio.imwrite(args.out, rgb)
    except Exception:
        from PIL import Image
        Image.fromarray(rgb).save(args.out)
    print(f"wrote {args.out} after {args.steps} steps")


if __name__ == "__main__":
    main()
```

- [ ] **Step 3: Run pose print + preview**

```bash
python resources/scripts/print_scene_poses.py
python resources/scripts/preview_kitchen_scene.py --steps 400
```

Expected: poses print without `(missing)`; preview writes PNG; no assert on fall-through.

If small plates tip out: tighten slot spacing / lower z / add thin side stop geoms on rack; re-run.

---

### Task 4: Spec compliance checklist

**Files:** none new — verification only

- [ ] **Step 1: Confirm success criteria**

```bash
test -f resources/scenes/meshes/large_plate/large_plate.stl
test -f resources/scenes/meshes/small_plate/small_plate.stl
grep -c plate_8inch resources/scenes/skye_696_kitchen_dishwash.xml  # expect 0
grep -c bin_black resources/scenes/skye_696_kitchen_dishwash.xml   # expect 0
grep -c dish_rack resources/scenes/skye_696_kitchen_dishwash.xml   # expect >=1
grep -c plate_large_ resources/scenes/skye_696_kitchen_dishwash.xml # expect many
grep -c plate_small_ resources/scenes/skye_696_kitchen_dishwash.xml # expect many
```

- [ ] **Step 2: Done criteria**

All of: two mesh dirs populated; scene has rack + 10+10 plates; bins gone; preview PNG updated; short sim stable.

---

## Spec coverage self-review

| Spec requirement | Task |
|------------------|------|
| Dual plate directories + STL/inertial | Task 1 |
| Remodel large/small from profile sizes | Task 1 |
| Remove bins / keep robot+DW | Task 2 |
| Simplified dish rack | Task 2 |
| 10 large stacked + 10 small in rack | Task 2 |
| freejoint + friction defaults | Task 2 |
| Load + short sim + preview | Task 3 |
| Update pose script | Task 3 |
| Keep old plate_8inch on disk | Task 2 (no delete) |
| Out of scope items not implemented | — |

## Placeholder scan

Fixed: plan uses concrete paths, dimensions, XML snippets, and commands. Implementer must substitute `MASS_L` / `COM_Z_*` / `I*_` from generated inertial files (explicit in Task 2 Step 1–2).
