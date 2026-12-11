#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
XML="$ROOT/scenes/skye_696_kitchen_dishwash.xml"
export MUJOCO_GL="${MUJOCO_GL:-glfw}"
exec python3 -m mujoco.viewer --mjcf="$XML"
