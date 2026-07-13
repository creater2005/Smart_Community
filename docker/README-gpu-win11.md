# Win11 GPU Docker 使用说明

这套镜像面向 Win11 + Docker Desktop + NVIDIA GPU，内部环境为 Ubuntu 22.04、ROS 2 Humble、Gazebo Classic 11、CUDA 11.8、PyTorch CUDA 11.8、PaddlePaddle GPU CUDA 11.8。

## 前置条件

1. Win11 已安装 NVIDIA 显卡驱动，并且 WSL2 可以使用 GPU。
2. 已安装 Docker Desktop，并启用 WSL 2 backend。
3. 可选 GUI：如果要显示 Gazebo/RViz/OpenCV 窗口，在 Windows 上启动 X Server，例如 VcXsrv，并允许 `host.docker.internal:0.0` 连接。

如果 Docker Desktop 日志提示 `Virtual Machine Platform not enabled` 或 `No virtualization available`，先以管理员权限运行：

```powershell
.\scripts\enable-wsl2-docker-prereqs.cmd
```

运行后重启 Windows，再启动 Docker Desktop。

官方参考：
- Docker Desktop GPU: https://docs.docker.com/desktop/features/gpu/
- NVIDIA CUDA on WSL: https://docs.nvidia.com/cuda/wsl-user-guide/index.html
- PyTorch CUDA wheels: https://pytorch.org/get-started/previous-versions/
- PaddlePaddle install: https://www.paddlepaddle.org.cn/install/quick

## 构建镜像

在 PowerShell 中进入工作区：

```powershell
cd C:\Users\User\Desktop\demo05_ros2_ws
.\scripts\docker-build.cmd
```

如需完全重新构建：

```powershell
.\scripts\docker-build.cmd -NoCache
```

## GPU 自检

```powershell
.\scripts\docker-run.cmd -CheckOnly
```

自检会检查：
- `nvidia-smi`
- PyTorch CUDA
- Ultralytics/YOLO import
- PaddlePaddle CUDA
- PaddleOCR GPU 初始化

## 默认运行

默认使用无界面模式，Gazebo GUI 和 RViz 关闭，OpenCV 窗口走 Xvfb 虚拟显示；YOLO 和 PaddleOCR 仍默认使用 GPU 0。

```powershell
.\scripts\docker-run.cmd
```

输出目录会挂载到宿主机：
- `run_logs/`
- `yolo_output/`

## GUI 运行

先启动 Windows X Server，再运行：

```powershell
.\scripts\docker-run.cmd -Gui
```

GUI 模式会设置：
- `GUI=true`
- `RVIZ=true`
- `DEMO05_XVFB=0`
- `DISPLAY=host.docker.internal:0.0`

## 使用 docker compose

```powershell
docker compose -f docker-compose.gpu.yml build
docker compose -f docker-compose.gpu.yml run --rm demo05 gpu-check
docker compose -f docker-compose.gpu.yml up
```

## 常用参数

可通过环境变量或 launch 参数调整：

```bash
YOLO_DEVICE=0
PADDLEOCR_USE_GPU=true
PADDLEOCR_GPU_ID=0
```

ROS launch 示例：

```bash
ros2 launch yolo_ros yolo.launch.py yolo_device:=cuda:0 ocr_use_gpu:=true ocr_gpu_id:=0
```

如果临时不用 GPU：

```bash
ros2 launch yolo_ros yolo.launch.py yolo_device:=cpu ocr_use_gpu:=false
```

## 迁移到其他 Win11 机器

1. 复制整个 `demo05_ros2_ws` 目录。
2. 在目标机器安装 NVIDIA 驱动和 Docker Desktop。
3. 在目标机器执行 `.\scripts\docker-build.cmd`。
4. 执行 `.\scripts\docker-run.cmd -CheckOnly` 验证 GPU。
5. 执行 `.\scripts\docker-run.cmd` 或 `.\scripts\docker-run.cmd -Gui`。

如果要直接迁移已构建镜像：

```powershell
docker save demo05-ros2-gpu:humble-cu118 -o demo05-ros2-gpu_humble-cu118.tar
docker load -i demo05-ros2-gpu_humble-cu118.tar
```

注意：源码、launch 或模型文件变化后，建议重新 build 镜像。
