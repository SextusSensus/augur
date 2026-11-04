#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/jazzy/setup.bash
source /ws/install/setup.bash
set -u
output=${1:-/evidence}
world_variant=${WORLDMODEL_WORLD_VARIANT:-}
launch_delay_s=${WORLDMODEL_LAUNCH_DELAY_S:-0.5}
mkdir -p "$output"

run_one() {
  embodiment=$1; world=$2; domain=$3; joint_topic=$4; pose_topic=$5; shift 5
  export ROS_DOMAIN_ID=$domain
  : >"$output/${embodiment}_adapter.jsonl"
  : >"$output/${embodiment}_gateway.jsonl"
  : >"$output/${embodiment}_policy.jsonl"

  setsid gz sim -s -r -v 3 "/opt/worldmodel/round630/worlds/${world}${world_variant}.sdf" \
    >"$output/${embodiment}_gazebo.log" 2>&1 & gz_pid=$!
  ready=0
  for _ in $(seq 1 80); do
    if gz topic -l | grep -q "$joint_topic"; then ready=1; break; fi
    sleep 0.1
  done
  [[ "$ready" == 1 ]]
  timeout 10 gz topic -e -n 3 -t "$pose_topic" >"$output/${embodiment}_initial_pose.pbtxt"

  setsid gz topic -e -t "$pose_topic" \
    >"$output/${embodiment}_pose_trace.pbtxt" 2>"$output/${embodiment}_pose_trace.log" & pose_trace_pid=$!

  contact_pid=0
  if [[ "$embodiment" == "mobile_manipulator" ]]; then
    setsid gz topic -e -t "/world/mobile_push/model/mobile_manipulator/link/mobile_base/sensor/front_contact/contact" \
      >"$output/${embodiment}_contacts.pbtxt" 2>"$output/${embodiment}_contacts.log" & contact_pid=$!
  fi

  setsid ros2 run ros_gz_bridge parameter_bridge "$@" \
    >"$output/${embodiment}_ros_gz_bridge.log" 2>&1 & bridge_pid=$!
  bridge_ready_pattern="wrist_3/cmd_pos"
  [[ "$embodiment" == "mobile_manipulator" ]] && bridge_ready_pattern="front_contact/contact"
  bridge_ready=0
  for _ in $(seq 1 100); do
    if grep -q "Creating .*Bridge: .*${bridge_ready_pattern}" \
        "$output/${embodiment}_ros_gz_bridge.log" 2>/dev/null; then
      bridge_ready=1; break
    fi
    sleep 0.1
  done
  [[ "$bridge_ready" == 1 ]]
  sleep "$launch_delay_s"
  setsid ros2 run worldmodel_gazebo_bridge round630_validated_adapter --ros-args \
    -p embodiment:="$embodiment" -p output:="/evidence/${embodiment}_adapter.jsonl" \
    >"$output/${embodiment}_adapter.log" 2>&1 & adapter_pid=$!
  setsid ros2 run worldmodel_gazebo_bridge round630_lifecycle_gateway --ros-args \
    -p embodiment:="$embodiment" -p output:="/evidence/${embodiment}_gateway.jsonl" \
    >"$output/${embodiment}_gateway.log" 2>&1 & gateway_pid=$!
  setsid ros2 run worldmodel_gazebo_bridge round630_reach_push_task_policy --ros-args \
    -p embodiment:="$embodiment" -p output:="/evidence/${embodiment}_policy.jsonl" \
    >"$output/${embodiment}_policy.log" 2>&1 & policy_pid=$!

  complete=0
  for _ in $(seq 1 300); do
    if grep -q '"event": "task_complete"' "$output/${embodiment}_policy.jsonl" 2>/dev/null; then
      complete=1
      break
    fi
    sleep 0.1
  done
  timeout 10 gz topic -e -n 3 -t "$pose_topic" >"$output/${embodiment}_final_pose.pbtxt"
  [[ "$complete" == 1 ]]
  gz topic -l | LC_ALL=C sort >"$output/${embodiment}_gz_topics.txt"
  ps -eo pid,ppid,pgid,comm,args >"$output/${embodiment}_processes.txt"

  pids=("$policy_pid" "$gateway_pid" "$adapter_pid" "$bridge_pid" "$pose_trace_pid" "$gz_pid")
  [[ "$contact_pid" -gt 0 ]] && pids+=("$contact_pid")
  for pid in "${pids[@]}"; do kill -TERM -- "-$pid" 2>/dev/null || true; done
  sleep 1
  for pid in "${pids[@]}"; do
    kill -KILL -- "-$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
  done
  ps -eo pid,ppid,pgid,comm,args >"$output/${embodiment}_post_cleanup_processes.txt"
  if grep -E "${world}.*\.sdf|round630_(validated|lifecycle|reach)|parameter_bridge|gz topic -e" \
      "$output/${embodiment}_post_cleanup_processes.txt" | grep -v 'grep -E'; then
    echo "component leaked after ${embodiment} task" >&2
    return 1
  fi
}

run_one arm6_gripper arm_reach 155 "/world/arm_reach/model/arm6_gripper/joint_state" \
  "/world/arm_reach/pose/info" \
  "/world/arm_reach/model/arm6_gripper/joint_state@sensor_msgs/msg/JointState[gz.msgs.Model" \
  "/worldmodel/arm/shoulder_pan/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double" \
  "/worldmodel/arm/shoulder_lift/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double" \
  "/worldmodel/arm/elbow/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double" \
  "/worldmodel/arm/wrist_1/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double" \
  "/worldmodel/arm/wrist_2/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double" \
  "/worldmodel/arm/wrist_3/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double"

run_one mobile_manipulator mobile_push 156 "/world/mobile_push/model/mobile_manipulator/joint_state" \
  "/world/mobile_push/pose/info" \
  "/world/mobile_push/model/mobile_manipulator/joint_state@sensor_msgs/msg/JointState[gz.msgs.Model" \
  "/worldmodel/mobile/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist" \
  "/worldmodel/mobile/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry" \
  "/world/mobile_push/pose/info@geometry_msgs/msg/PoseArray[gz.msgs.Pose_V" \
  "/world/mobile_push/model/mobile_manipulator/link/mobile_base/sensor/front_contact/contact@ros_gz_interfaces/msg/Contacts[gz.msgs.Contacts"
