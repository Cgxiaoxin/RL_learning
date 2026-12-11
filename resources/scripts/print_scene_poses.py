#!/usr/bin/env python3
"""Print world poses of key scene bodies / sites / TCP frames from MuJoCo."""
from __future__ import annotations

import argparse
from pathlib import Path

import mujoco
import numpy as np

DEFAULT_XML = (
    Path(__file__).resolve().parents[1]
    / "scenes"
    / "skye_696_kitchen_dishwash.xml"
)


def body_pose(model: mujoco.MjModel, data: mujoco.MjData, name: str) -> np.ndarray:
    bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, name)
    if bid < 0:
        raise KeyError(name)
    return data.xpos[bid].copy()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--xml", type=Path, default=DEFAULT_XML)
    args = ap.parse_args()

    model = mujoco.MjModel.from_xml_path(str(args.xml))
    data = mujoco.MjData(model)
    if False and model.nkey:
        mujoco.mj_resetDataKeyframe(model, data, 0)
    mujoco.mj_forward(model, data)

    names = [
        "base_link",
        "Arm_L_TCP",
        "Arm_R_TCP",
        "counter",
        "dishwasher",
        *[f"plate_L{i}" for i in range(1, 6)],
        *[f"plate_R{i}" for i in range(1, 6)],
    ]
    print(f"xml: {args.xml}")
    print(f"{'body':20s}  {'x':>8} {'y':>8} {'z':>8}")
    for name in names:
        try:
            p = body_pose(model, data, name)
        except KeyError:
            print(f"{name:20s}  (missing)")
            continue
        print(f"{name:20s}  {p[0]:8.4f} {p[1]:8.4f} {p[2]:8.4f}")


if __name__ == "__main__":
    main()
