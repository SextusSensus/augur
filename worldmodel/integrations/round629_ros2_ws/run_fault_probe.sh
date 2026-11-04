#!/usr/bin/env bash
set -eo pipefail
output_dir="${1:?output directory required}"; mkdir -p "${output_dir}"
source /opt/ros/jazzy/setup.bash; install_root="${ROUND629_INSTALL_ROOT:-/ws/install}"; source "${install_root}/setup.bash"; set -u
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
pids=()
for role in gateway state reasoner device; do
  ros2 run worldmodel_ros_bridge round629_fault_probe "${role}" --output-dir "${output_dir}" --duration 7 &
  pids+=("$!")
done
for pid in "${pids[@]}"; do wait "${pid}"; done
