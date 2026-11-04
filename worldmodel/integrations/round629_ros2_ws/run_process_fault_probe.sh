#!/usr/bin/env bash
set -eo pipefail
output_dir="${1:?output directory required}"; mkdir -p "${output_dir}"
source /opt/ros/jazzy/setup.bash; install_root="${ROUND629_INSTALL_ROOT:-/ws/install}"; source "${install_root}/setup.bash"; set -u
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
executable="${install_root}/worldmodel_ros_bridge/lib/worldmodel_ros_bridge/round629_process_watchdog"
"${executable}" gateway --output-dir "${output_dir}" --duration 8 & gateway_pid=$!
declare -A workers
for role in state reasoner device; do
 for fault in kill hang disconnect; do
  source_id="${role}-${fault}"
  "${executable}" worker --source "${source_id}" --mode "${fault}" --output-dir "${output_dir}" --duration 8 &
  workers["${source_id}"]=$!
 done
done
sleep 2
for role in state reasoner device; do
 kill -KILL "${workers[${role}-kill]}"
 kill -STOP "${workers[${role}-hang]}"
done
wait "${gateway_pid}"
for role in state reasoner device; do kill -KILL "${workers[${role}-hang]}" 2>/dev/null || true; done
set +e
for role in state reasoner device; do
 for fault in kill hang disconnect; do
  source_id="${role}-${fault}"; wait "${workers[${source_id}]}"; status=$?
  printf '{"source":"%s","role":"%s","fault":"%s","exit_status":%d}\n' "${source_id}" "${role}" "${fault}" "${status}" >> "${output_dir}/process_status.jsonl"
 done
done
set -e
