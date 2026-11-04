#!/usr/bin/env bash
set -eo pipefail
output_dir="${1:?output directory required}"
manifest="${2:?compiled manifest required}"
duration="${3:-20}"
cycles="${4:-64}"
mode="${5:-active}"
start_order="${6:-normal}"
mkdir -p "${output_dir}"
source /opt/ros/jazzy/setup.bash
install_root="${ROUND629_INSTALL_ROOT:-/ws/install}"
source "${install_root}/setup.bash"
set -u
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
pids=()
if test "${start_order}" = reverse; then
  roles=(state_source reasoning_client virtual_device safety_gateway)
else
  roles=(safety_gateway virtual_device reasoning_client state_source)
fi
printf '%s\n' "${roles[@]}" > "${output_dir}/launch_order.txt"
for role in "${roles[@]}"; do
  ros2 run worldmodel_ros_bridge round629_conformance_node "${role}" \
    --manifest "${manifest}" --output-dir "${output_dir}" \
    --duration "${duration}" --cycles "${cycles}" --mode "${mode}" &
  pids+=("$!")
  if test "${start_order}" = reverse; then sleep 0.25; fi
done
sleep 3
ros2 topic info --no-daemon --verbose /worldmodel/state > "${output_dir}/topic_state.txt"
for pid in "${pids[@]}"; do wait "${pid}"; done
