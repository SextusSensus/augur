#!/usr/bin/env bash
set -eo pipefail
source /opt/ros/jazzy/setup.bash
set -u
output=${1:-/evidence}
mkdir -p "$output"
/opt/worldmodel/round630/scripts/runtime_inventory.sh >"$output/runtime_inventory.txt"
for world in arm_reach mobile_push; do
  setsid gz sim -s -r -v 4 "/opt/worldmodel/round630/worlds/${world}.sdf" >"$output/${world}_server.log" 2>&1 &
  server_pid=$!
  ready=0
  for _ in $(seq 1 50); do
    if gz service -l | grep -q "/world/${world}/control"; then ready=1; break; fi
    sleep 0.1
  done
  if [[ "$ready" != 1 ]]; then
    kill -TERM -- "-$server_pid" 2>/dev/null || true
    sleep 1
    kill -KILL -- "-$server_pid" 2>/dev/null || true
    wait "$server_pid" 2>/dev/null || true
    exit 31
  fi
  ps -eo pid,ppid,comm,args >"$output/${world}_processes.txt"
  gz service -l | LC_ALL=C sort >"$output/${world}_services.txt"
  gz topic -l | LC_ALL=C sort >"$output/${world}_topics.txt"
  gz topic -i -t "/world/${world}/stats" >"$output/${world}_stats_info.txt"
  kill -TERM -- "-$server_pid" 2>/dev/null || true
  sleep 1
  kill -KILL -- "-$server_pid" 2>/dev/null || true
  wait "$server_pid" 2>/dev/null || true
  ps -eo pid,ppid,pgid,comm,args >"$output/${world}_post_cleanup_processes.txt"
  if grep "${world}\.sdf" "$output/${world}_post_cleanup_processes.txt" | grep -v 'grep '; then
    echo "Gazebo server leaked after ${world} probe" >&2
    exit 32
  fi
done
