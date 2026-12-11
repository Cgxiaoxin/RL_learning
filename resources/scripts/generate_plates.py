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
    theta = np.linspace(0, 2 * np.pi, sections, endpoint=False)
    cos_t = np.cos(theta)
    sin_t = np.sin(theta)

    verts: list[list[float]] = []
    row_kind: list[str] = []  # "pole" or "ring"

    for r, z in prof:
        if r < 1e-12:
            verts.append([0.0, 0.0, z])
            row_kind.append("pole")
        else:
            for j in range(sections):
                verts.append([r * cos_t[j], r * sin_t[j], z])
            row_kind.append("ring")

    faces: list[list[int]] = []
    n_r = len(prof)

    def pole_index(row: int) -> int:
        idx = 0
        for i in range(row):
            idx += 1 if row_kind[i] == "pole" else sections
        return idx

    def ring_base(row: int) -> int:
        idx = 0
        for i in range(row):
            idx += 1 if row_kind[i] == "pole" else sections
        return idx

    for i in range(n_r - 1):
        if row_kind[i] == "pole" and row_kind[i + 1] == "ring":
            c = pole_index(i)
            base = ring_base(i + 1)
            for j in range(sections):
                j2 = (j + 1) % sections
                faces.append([c, base + j, base + j2])
        elif row_kind[i] == "ring" and row_kind[i + 1] == "pole":
            c = pole_index(i + 1)
            base = ring_base(i)
            for j in range(sections):
                j2 = (j + 1) % sections
                faces.append([c, base + j2, base + j])
        elif row_kind[i] == "ring" and row_kind[i + 1] == "ring":
            base_a = ring_base(i)
            base_b = ring_base(i + 1)
            for j in range(sections):
                j2 = (j + 1) % sections
                a, b, c_idx, d = base_a + j, base_a + j2, base_b + j2, base_b + j
                faces.append([a, b, c_idx])
                faces.append([a, c_idx, d])
        # pole -> pole: solid along axis; no boundary face

    mesh = trimesh.Trimesh(
        vertices=np.asarray(verts, dtype=np.float64),
        faces=np.asarray(faces, dtype=np.int64),
        process=True,
    )
    mesh.remove_unreferenced_vertices()
    if mesh.volume < 0:
        mesh.invert()
    mesh.fix_normals()
    mesh.apply_translation([0, 0, -mesh.bounds[0, 2]])
    if not mesh.is_watertight:
        raise RuntimeError(f"{spec.name}: mesh is not watertight after build_mesh")
    return mesh


def thin_disk_inertia(mass: float, radius: float, com_z: float) -> tuple[float, np.ndarray]:
    ixx = iyy = 0.25 * mass * radius**2 + (1.0 / 12.0) * mass * (0.02**2)
    izz = 0.5 * mass * radius**2
    return mass, np.array([0.0, 0.0, com_z]), np.array([ixx, iyy, izz])


def _fmt_float(x: float) -> str:
    return f"{x:.8g}"


def write_inertial(path: Path, mass: float, com: np.ndarray, diag: np.ndarray) -> None:
    path.write_text(
        f"mass={_fmt_float(mass)}\n"
        f"com={_fmt_float(com[0])} {_fmt_float(com[1])} {_fmt_float(com[2])}\n"
        f"diaginertia={_fmt_float(diag[0])} {_fmt_float(diag[1])} {_fmt_float(diag[2])}\n"
    )


def export_plate(spec: PlateSpec, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    mesh = build_mesh(spec)
    stl_path = out_dir / f"{spec.name}.stl"
    mesh.export(stl_path)
    if mesh.is_volume and mesh.volume > 1e-8:
        com_out = np.asarray(mesh.center_mass, dtype=np.float64)
    else:
        com_out = np.array([0.0, 0.0, spec.height * 0.4])
    mass, _, diag = thin_disk_inertia(spec.mass, spec.outer_r, float(com_out[2]))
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