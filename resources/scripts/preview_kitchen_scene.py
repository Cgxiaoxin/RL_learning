#!/usr/bin/env python3
"""Load kitchen scene, step physics briefly, save overview camera PNG."""
from __future__ import annotations

import argparse
from pathlib import Path

import mujoco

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