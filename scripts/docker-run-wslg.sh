#!/usr/bin/env bash
set -euo pipefail

IMAGE="${IMAGE:-demo05-ros2-gpu:humble-cu118}"
WSLG_GPU_ADAPTER="${WSLG_GPU_ADAPTER:-NVIDIA}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

MODE="${1:---gui}"
if [[ "${MODE}" != --* ]]; then
  MODE="--gui"
fi

DEMO05_XVFB=0
GUI=true
RVIZ=false
COMMAND=(bash scripts/start_smart_community.sh)

case "${MODE}" in
  --check)
    DEMO05_XVFB=0
    GUI=false
    RVIZ=false
    COMMAND=(gpu-check)
    ;;
  --render-check)
    DEMO05_XVFB=0
    GUI=false
    RVIZ=false
    COMMAND=(bash -lc "glxinfo -B 2>/dev/null | egrep 'OpenGL vendor|OpenGL renderer|Accelerated' || glxinfo -B")
    ;;
  --headless)
    DEMO05_XVFB=1
    GUI=false
    RVIZ=false
    ;;
  --gui)
    DEMO05_XVFB=0
    GUI=true
    RVIZ=false
    ;;
  --full-gui)
    DEMO05_XVFB=0
    GUI=true
    RVIZ=true
    ;;
  --rviz-only)
    DEMO05_XVFB=0
    GUI=false
    RVIZ=true
    ;;
  *)
    echo "Usage: $0 [--check|--render-check|--headless|--gui|--full-gui|--rviz-only]"
    exit 2
    ;;
esac

if [[ ! -d /mnt/wslg ]]; then
  echo "WSLg is not available in this WSL distro. Install/update Ubuntu WSL on Windows 11 first."
  exit 1
fi

mkdir -p "${REPO_ROOT}/run_logs" "${REPO_ROOT}/yolo_output"

DXG_ARGS=()
if [[ -e /dev/dxg ]]; then
  DXG_ARGS=(--device /dev/dxg)
fi

TTY_ARGS=()
if [[ -t 0 && -t 1 ]]; then
  TTY_ARGS=(-it)
fi

docker run --rm \
  "${TTY_ARGS[@]}" \
  --gpus all \
  "${DXG_ARGS[@]}" \
  --shm-size 2g \
  --name demo05_ros2_gpu \
  --env DEMO05_WORKSPACE=/demo05_ros2_ws \
  --env DEMO05_XVFB="${DEMO05_XVFB}" \
  --env GUI="${GUI}" \
  --env RVIZ="${RVIZ}" \
  --env YOLO_DEVICE="${YOLO_DEVICE:-0}" \
  --env PADDLEOCR_USE_GPU="${PADDLEOCR_USE_GPU:-true}" \
  --env PADDLEOCR_GPU_ID="${PADDLEOCR_GPU_ID:-0}" \
  --env NVIDIA_VISIBLE_DEVICES=all \
  --env NVIDIA_DRIVER_CAPABILITIES=compute,utility,graphics,display,video \
  --env QT_X11_NO_MITSHM=1 \
  --env LIBGL_ALWAYS_SOFTWARE=0 \
  --env MESA_D3D12_DEFAULT_ADAPTER_NAME="${WSLG_GPU_ADAPTER}" \
  --env YOLO_CONFIG_DIR=/tmp \
  --env MPLCONFIGDIR=/tmp/matplotlib \
  --env GAZEBO_MODEL_DATABASE_URI= \
  --env DISPLAY="${DISPLAY:-:0}" \
  --env WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-wayland-0}" \
  --env XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/mnt/wslg/runtime-dir}" \
  --env PULSE_SERVER="${PULSE_SERVER:-unix:/mnt/wslg/PulseServer}" \
  --env LD_LIBRARY_PATH="/usr/lib/wsl/lib:${LD_LIBRARY_PATH:-}" \
  --volume /mnt/wslg/.X11-unix:/tmp/.X11-unix \
  --volume /mnt/wslg:/mnt/wslg \
  --volume /usr/lib/wsl:/usr/lib/wsl:ro \
  --volume "${REPO_ROOT}/run_logs:/demo05_ros2_ws/run_logs" \
  --volume "${REPO_ROOT}/yolo_output:/demo05_ros2_ws/yolo_output" \
  "${IMAGE}" \
  "${COMMAND[@]}"
