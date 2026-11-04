#!/usr/bin/env bash
set -eo pipefail
output_dir="${1:?output directory required}"
mkdir -p "${output_dir}"
source /opt/ros/jazzy/setup.bash
install_root="${ROUND629_INSTALL_ROOT:-/ws/install}"
source "${install_root}/setup.bash"
set -u
export RMW_IMPLEMENTATION=rmw_fastrtps_cpp
ros2 run worldmodel_ros_bridge round629_qos_probe publisher --output-dir "${output_dir}" --duration 9 &
publisher_pid=$!
sleep 1.2
ros2 run worldmodel_ros_bridge round629_qos_probe subscriber --output-dir "${output_dir}" --duration 7 &
subscriber_pid=$!
sleep 2
for topic in contract lifespan_probe timing_state heartbeat; do
  ros2 topic info --no-daemon --verbose "/worldmodel/${topic}" > "${output_dir}/topic_${topic}.txt"
done
wait "${publisher_pid}"
wait "${subscriber_pid}"
