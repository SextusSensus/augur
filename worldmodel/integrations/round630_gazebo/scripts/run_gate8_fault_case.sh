#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/jazzy/setup.bash
source /ws/install/setup.bash
set -u

output=${1:?output required}
embodiment=${2:?embodiment required}
fault=${3:?fault required}
domain=${4:-180}
mkdir -p "$output"
export ROS_DOMAIN_ID=$domain

case "$embodiment" in
  arm6_gripper)
    world=arm_reach
    joint_topic=/world/arm_reach/model/arm6_gripper/joint_state
    bridge_args=(
      "/world/arm_reach/model/arm6_gripper/joint_state@sensor_msgs/msg/JointState[gz.msgs.Model"
      "/worldmodel/arm/shoulder_pan/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double"
      "/worldmodel/arm/shoulder_lift/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double"
      "/worldmodel/arm/elbow/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double"
      "/worldmodel/arm/wrist_1/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double"
      "/worldmodel/arm/wrist_2/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double"
      "/worldmodel/arm/wrist_3/cmd_pos@std_msgs/msg/Float64]gz.msgs.Double")
    ;;
  mobile_manipulator)
    world=mobile_push
    joint_topic=/world/mobile_push/model/mobile_manipulator/joint_state
    bridge_args=(
      "/world/mobile_push/model/mobile_manipulator/joint_state@sensor_msgs/msg/JointState[gz.msgs.Model"
      "/worldmodel/mobile/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist")
    ;;
  *) echo "unknown embodiment" >&2; exit 2 ;;
esac

: >"$output/adapter.jsonl"; : >"$output/gateway.jsonl"; : >"$output/injector.jsonl"
setsid gz sim -s -r -v 3 "/opt/worldmodel/round630/worlds/${world}.sdf" >"$output/gazebo.log" 2>&1 & gz_pid=$!
ready=0
for _ in $(seq 1 80); do
  if gz topic -l | grep -q "$joint_topic"; then ready=1; break; fi
  sleep 0.1
done
[[ "$ready" == 1 ]]

setsid ros2 run ros_gz_bridge parameter_bridge "${bridge_args[@]}" >"$output/bridge.log" 2>&1 & bridge_pid=$!
bridge_ready=0
for _ in $(seq 1 100); do
  if grep -q 'Creating .*Bridge:' "$output/bridge.log" 2>/dev/null; then bridge_ready=1; break; fi
  sleep 0.1
done
[[ "$bridge_ready" == 1 ]]

setsid ros2 run worldmodel_gazebo_bridge round630_validated_adapter --ros-args \
  -p embodiment:="$embodiment" -p output:="${output}/adapter.jsonl" >"$output/adapter.log" 2>&1 & adapter_pid=$!

mode=fault; watch_state=false
[[ "$fault" == shadow ]] && mode=shadow
case "$fault" in bridge_loss|simulator_hang|simulator_exit) watch_state=true ;; esac
setsid ros2 run worldmodel_gazebo_bridge round630_safety_gateway --ros-args \
  -p embodiment:="$embodiment" -p output:="${output}/gateway.jsonl" \
  -p mode:="$mode" -p watch_state:="$watch_state" -p state_stream_timeout_ns:=750000000 \
  >"$output/gateway.log" 2>&1 & gateway_pid=$!
setsid ros2 run worldmodel_gazebo_bridge round630_fault_injector --ros-args \
  -p embodiment:="$embodiment" -p output:="${output}/injector.jsonl" -p fault:="$fault" \
  >"$output/injector.log" 2>&1 & injector_pid=$!

wait_for() {
  pattern=$1; file=$2; limit=${3:-100}; found=0
  for _ in $(seq 1 "$limit"); do
    if grep -q "$pattern" "$file" 2>/dev/null; then found=1; break; fi
    sleep 0.1
  done
  [[ "$found" == 1 ]]
}

wait_for 'state_stream_armed' "$output/gateway.jsonl"
if [[ "$fault" == shadow ]]; then
  ps -eo pid,ppid,pgid,state,comm,args >"$output/pre_fault_process_table.txt"
  wait_for 'typed_hold_published' "$output/gateway.jsonl"
  wait_for 'typed_hold_latched' "$output/adapter.jsonl"
  printf '{"event":"fault_action","fault":"shadow","action":"valid_proposal_under_shadow_mode","physical_execution_authorized":false}\n' \
    >"$output/fault_action_receipt.jsonl"
  ps -eo pid,ppid,pgid,state,comm,args >"$output/post_fault_process_table.txt"
elif [[ "$fault" =~ ^(bridge_loss|simulator_hang|simulator_exit)$ ]]; then
  wait_for 'non_hold_command_published' "$output/gateway.jsonl"
  wait_for 'generated_decision_to_gazebo_primitive' "$output/adapter.jsonl"
  ps -eo pid,ppid,pgid,state,comm,args >"$output/pre_fault_process_table.txt"
  case "$fault" in
    bridge_loss)
      kill -TERM -- "-$bridge_pid"
      action=terminated_ros_gz_bridge_process_group
      ;;
    simulator_hang)
      kill -STOP -- "-$gz_pid"
      action=stopped_gazebo_server_process_group
      ;;
    simulator_exit)
      kill -TERM -- "-$gz_pid"
      action=terminated_gazebo_server_process_group
      ;;
  esac
  printf '{"event":"fault_action","fault":"%s","action":"%s","target_pgid":%s,"physical_execution_authorized":false}\n' \
    "$fault" "$action" "$([[ "$fault" == bridge_loss ]] && echo "$bridge_pid" || echo "$gz_pid")" \
    >"$output/fault_action_receipt.jsonl"
  sleep 0.3
  ps -eo pid,ppid,pgid,state,comm,args >"$output/post_fault_process_table.txt"
  wait_for 'typed_hold_published' "$output/gateway.jsonl" 120
  wait_for 'typed_hold_latched' "$output/adapter.jsonl" 120
  wait_for 'post_latch_command_attempt_suppressed' "$output/gateway.jsonl" 120
else
  wait_for 'non_hold_command_published' "$output/gateway.jsonl"
  wait_for 'generated_decision_to_gazebo_primitive' "$output/adapter.jsonl"
  ps -eo pid,ppid,pgid,state,comm,args >"$output/pre_fault_process_table.txt"
  wait_for 'typed_hold_published' "$output/gateway.jsonl"
  wait_for 'typed_hold_latched' "$output/adapter.jsonl"
  wait_for 'post_latch_command_attempt_suppressed' "$output/gateway.jsonl"
  printf '{"event":"fault_action","fault":"%s","action":"published_semantically_invalid_generated_proposal","physical_execution_authorized":false}\n' \
    "$fault" >"$output/fault_action_receipt.jsonl"
  ps -eo pid,ppid,pgid,state,comm,args >"$output/post_fault_process_table.txt"
fi

sleep 0.5
ps -eo pid,ppid,pgid,state,comm,args >"$output/live_process_table.txt"
kill -CONT -- "-$gz_pid" 2>/dev/null || true
for pid in "$injector_pid" "$gateway_pid" "$adapter_pid" "$bridge_pid" "$gz_pid"; do
  kill -TERM -- "-$pid" 2>/dev/null || true
done
sleep 1
for pid in "$injector_pid" "$gateway_pid" "$adapter_pid" "$bridge_pid" "$gz_pid"; do
  kill -KILL -- "-$pid" 2>/dev/null || true
  wait "$pid" 2>/dev/null || true
done
ps -eo pid,ppid,pgid,state,comm,args >"$output/post_cleanup_process_table.txt"
if grep -E "${world}.*\.sdf|round630_(validated|safety|fault)|parameter_bridge" \
    "$output/post_cleanup_process_table.txt" | grep -v 'grep -E'; then
  echo "Gate 8 process leaked" >&2; exit 1
fi
