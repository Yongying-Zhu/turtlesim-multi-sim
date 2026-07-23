#!/usr/bin/env bash
# Render a static summary plot from a logged run.
#
#   ./plot.sh                              # show turtle_pose.csv on screen
#   ./plot.sh turtle_pose.csv eight.png    # save to PNG instead
set -eo pipefail

WS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$WS"

CSV="${1:-turtle_pose.csv}"
PNG="${2:-}"

if [[ ! -f "$CSV" ]]; then
  echo "ERROR: $CSV not found. Run ./run.sh first to log some data." >&2
  exit 1
fi

if [[ -z "${ROS_DISTRO:-}" ]]; then
  source "/opt/ros/${ROS_DISTRO:-humble}/setup.bash"
fi

# shellcheck disable=SC1091
source install/setup.bash

ros2 run turtle8 plot_csv "$CSV" ${PNG:+"$PNG"}
