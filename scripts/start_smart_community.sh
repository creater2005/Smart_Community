#!/usr/bin/env bash
set -eo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE="${DEMO05_WORKSPACE:-$(cd "$SCRIPT_DIR/.." && pwd)}"
LOG_DIR="$WORKSPACE/run_logs"

GUI="${GUI:-true}"
RVIZ="${RVIZ:-true}"

mkdir -p "$LOG_DIR"

source /opt/ros/humble/setup.bash
source "$WORKSPACE/install/setup.bash"

export GAZEBO_MODEL_PATH="$WORKSPACE/install/urdf02_gazebo/share/urdf02_gazebo/models:${GAZEBO_MODEL_PATH:-}"
export GAZEBO_PLUGIN_PATH="$WORKSPACE/install/urdf02_gazebo/lib:${GAZEBO_PLUGIN_PATH:-}"

pids=()

start_launch() {
  local name="$1"
  shift
  local log_file="$LOG_DIR/${name}.log"

  echo "[$(date '+%F %T')] 启动 $name"
  echo "日志: $log_file"
  "$@" >"$log_file" 2>&1 &
  pids+=("$!")
  sleep 2
}

cleanup() {
  echo
  echo "正在关闭智慧社区系统..."
  for pid in "${pids[@]}"; do
    if kill -0 "$pid" >/dev/null 2>&1; then
      kill "$pid" >/dev/null 2>&1 || true
    fi
  done
  wait >/dev/null 2>&1 || true
  echo "已关闭。"
}

trap cleanup INT TERM EXIT

echo "智慧社区系统启动中..."
echo "提示: 后端窗口打开后，按 S 键开始巡逻。"
echo "GUI=$GUI RVIZ=$RVIZ"

start_launch "nav" ros2 launch nav_demo nav.launch.py "gui:=$GUI" "rviz:=$RVIZ"
start_launch "yolo_backend" ros2 launch yolo_ros yolo.launch.py
start_launch "main" ros2 launch com main.launch.py

echo
echo "智慧社区系统已启动。"
echo "后端窗口中按 S 键开始巡逻；按 Ctrl+C 关闭全部进程。"

while true; do
  sleep 1
done
