#!/usr/bin/env bash
set -e

export ROS_DISTRO="${ROS_DISTRO:-humble}"
export DEMO05_WORKSPACE="${DEMO05_WORKSPACE:-/demo05_ros2_ws}"
export NVIDIA_VISIBLE_DEVICES="${NVIDIA_VISIBLE_DEVICES:-all}"
export NVIDIA_DRIVER_CAPABILITIES="${NVIDIA_DRIVER_CAPABILITIES:-compute,utility,graphics,display,video}"
export YOLO_DEVICE="${YOLO_DEVICE:-0}"
export PADDLEOCR_USE_GPU="${PADDLEOCR_USE_GPU:-true}"
export PADDLEOCR_GPU_ID="${PADDLEOCR_GPU_ID:-0}"
export QT_X11_NO_MITSHM="${QT_X11_NO_MITSHM:-1}"
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/tmp/runtime-root}"
export VIRTUAL_ENV="${VIRTUAL_ENV:-/opt/demo05-venv}"

if [[ -d "${VIRTUAL_ENV}" ]]; then
  export PATH="${VIRTUAL_ENV}/bin:${PATH}"
fi

mkdir -p "${XDG_RUNTIME_DIR}" "${DEMO05_WORKSPACE}/run_logs" "${DEMO05_WORKSPACE}/yolo_output"
chmod 700 "${XDG_RUNTIME_DIR}" || true

source "/opt/ros/${ROS_DISTRO}/setup.bash"
if [[ -f "${DEMO05_WORKSPACE}/install/setup.bash" ]]; then
  source "${DEMO05_WORKSPACE}/install/setup.bash"
fi

export GAZEBO_MODEL_PATH="${DEMO05_WORKSPACE}/install/urdf02_gazebo/share/urdf02_gazebo/models:${GAZEBO_MODEL_PATH:-}"
export GAZEBO_PLUGIN_PATH="${DEMO05_WORKSPACE}/install/urdf02_gazebo/lib:${GAZEBO_PLUGIN_PATH:-}"

if [[ "${1:-}" == "gpu-check" ]]; then
  shift
  set -- demo05-gpu-check "$@"
fi

if [[ "$#" -eq 0 ]]; then
  set -- bash scripts/start_smart_community.sh
fi

case "${DEMO05_XVFB:-0}" in
  1|true|TRUE|yes|YES|on|ON)
    export DISPLAY="${DISPLAY:-${DEMO05_XVFB_DISPLAY:-:99}}"
    Xvfb "${DISPLAY}" -screen 0 "${DEMO05_XVFB_SCREEN:-1280x900x24}" -nolisten tcp &
    xvfb_pid="$!"
    sleep 0.5

    "$@" &
    child_pid="$!"

    shutdown() {
      kill "${child_pid}" >/dev/null 2>&1 || true
      kill "${xvfb_pid}" >/dev/null 2>&1 || true
    }

    trap shutdown INT TERM EXIT
    wait "${child_pid}"
    status="$?"
    shutdown
    wait "${xvfb_pid}" >/dev/null 2>&1 || true
    exit "${status}"
    ;;
  *)
    exec "$@"
    ;;
esac
