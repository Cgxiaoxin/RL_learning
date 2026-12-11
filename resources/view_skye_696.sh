#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
XML="$ROOT/extract_696/Gento Skye_V4.0_M6S_696_D405GA_Gripper/MJCF/Gento_Skye_V4_0_M6S_696_D405GA_Gripper.xml"
export MUJOCO_GL="${MUJOCO_GL:-glfw}"
exec python3 -m mujoco.viewer --mjcf="$XML"
