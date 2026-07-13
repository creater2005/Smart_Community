# Smart Community 部署教程

本项目是基于 ROS 2 Humble 的智慧社区仿真系统，包含 Gazebo 场景、Nav2 导航、RViz 可视化、YOLO 检测和 PaddleOCR 车牌识别。推荐在 Win11 + Docker Desktop + NVIDIA GPU 环境运行，镜像内已经配置 Ubuntu 22.04、ROS 2 Humble、CUDA 11.8、PyTorch CUDA 和 PaddlePaddle GPU。

## 1. 环境要求

推荐配置：

- Windows 11
- NVIDIA 显卡和新版 NVIDIA 驱动
- Docker Desktop for Windows，并启用 WSL 2 backend
- WSL2 Ubuntu 发行版，用于 WSLg 图形显示
- Git
- 建议预留 30GB 以上磁盘空间

如果要显示 Gazebo、RViz、OpenCV 窗口，推荐使用 WSLg 方式运行。WSLg 比传统 VcXsrv 更容易让 Gazebo/RViz 走 GPU 渲染。

## 2. 获取项目

推荐放在 E 盘：

```powershell
E:
git clone https://github.com/creater2005/Smart_Community.git demo05_ros2_ws
cd E:\demo05_ros2_ws
```

如果已经有旧目录，先进入旧目录更新：

```powershell
cd E:\demo05_ros2_ws
git pull
```

## 3. 启用 Docker/WSL2 前置环境

首次部署时，用管理员权限运行：

```powershell
E:\demo05_ros2_ws\scripts\enable-wsl2-docker-prereqs.cmd
```

执行完成后重启 Windows，然后启动 Docker Desktop。确认 Docker Desktop 设置里使用 WSL 2 backend。

如果还没有 Ubuntu WSL，用 PowerShell 执行：

```powershell
wsl --install -d Ubuntu
```

安装完成后打开一次 Ubuntu，创建 Linux 用户。

## 4. 构建 Docker 镜像

首次完整构建：

```powershell
cd E:\demo05_ros2_ws
.\scripts\docker-build.cmd
```

完整构建会下载 ROS、PyTorch、PaddlePaddle、YOLO/PaddleOCR 依赖，第一次会比较慢。

后续只改了源码、地图、launch 或参数时，用快速重构：

```powershell
.\scripts\docker-build.cmd -Fast
```

快速重构会复用已经装好的依赖，只重新复制项目并构建 ROS 包，通常只需要几秒到几十秒。

强制无缓存完整构建：

```powershell
.\scripts\docker-build.cmd -NoCache
```

## 5. GPU 自检

构建完成后先检查 CUDA、YOLO 和 PaddleOCR GPU 环境：

```powershell
.\scripts\docker-run.cmd -CheckOnly
```

自检会检查：

- `nvidia-smi`
- PyTorch CUDA
- Ultralytics/YOLO import
- PaddlePaddle CUDA
- PaddleOCR 初始化

如果这里失败，优先检查 NVIDIA 驱动、Docker Desktop 是否正在运行、Docker Desktop 是否启用了 WSL 2 backend。

## 6. 运行方式

无图形界面运行：

```powershell
.\scripts\docker-run.cmd
```

使用 WSLg 显示 Gazebo：

```powershell
.\scripts\docker-run-wslg.cmd --gui
```

使用 WSLg 同时显示 Gazebo 和 RViz：

```powershell
.\scripts\docker-run-wslg.cmd --full-gui
```

只显示 RViz：

```powershell
.\scripts\docker-run-wslg.cmd --rviz-only
```

检查 WSLg/OpenGL 渲染：

```powershell
.\scripts\docker-run-wslg.cmd --render-check
```

如果不用 WSLg，也可以先在 Windows 启动 VcXsrv，然后运行：

```powershell
.\scripts\docker-run.cmd -FullGui
```

启动后，后端窗口中按 `S` 开始巡逻。关闭时按 `Ctrl+C`，或者执行：

```powershell
docker stop demo05_ros2_gpu
```

## 7. 输出目录

运行日志会挂载到宿主机：

```text
E:\demo05_ros2_ws\run_logs
```

YOLO/PaddleOCR 输出会挂载到：

```text
E:\demo05_ros2_ws\yolo_output
```

这两个目录属于运行产物，不需要提交到 Git。

## 8. 常用开发命令

查看当前容器：

```powershell
docker ps
```

进入容器手动调试：

```powershell
.\scripts\docker-run.cmd -Command bash
```

修改代码或地图后快速重构：

```powershell
.\scripts\docker-build.cmd -Fast
```

手动发布开始巡逻信号：

```bash
ros2 topic pub --once /patrol_start std_msgs/msg/Bool "{data: true}"
```

## 9. 迁移到另一台 Win11 电脑

方式一：重新构建，迁移性最好。

```powershell
git clone https://github.com/creater2005/Smart_Community.git E:\demo05_ros2_ws
cd E:\demo05_ros2_ws
.\scripts\enable-wsl2-docker-prereqs.cmd
```

重启 Windows 后：

```powershell
cd E:\demo05_ros2_ws
.\scripts\docker-build.cmd
.\scripts\docker-run.cmd -CheckOnly
.\scripts\docker-run-wslg.cmd --full-gui
```

方式二：迁移已经构建好的镜像。

导出镜像：

```powershell
docker save demo05-ros2-gpu:humble-cu118 -o demo05-ros2-gpu_humble-cu118.tar
```

在新电脑导入镜像：

```powershell
docker load -i demo05-ros2-gpu_humble-cu118.tar
```

源码、地图或参数变更后，仍建议在新电脑执行一次：

```powershell
.\scripts\docker-build.cmd -Fast
```

## 10. 常见问题

Docker CLI 找不到：

```text
Docker CLI was not found
```

处理方法：安装 Docker Desktop，启动 Docker Desktop，并确认 PowerShell 能执行 `docker version`。

Docker API 管道连接失败：

```text
failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine
```

处理方法：启动或重启 Docker Desktop。如果刚启用 WSL2 功能，需要重启 Windows。

GPU 不可用：

```powershell
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi
```

如果这条命令失败，问题在 Docker/NVIDIA/WSL2 基础环境，不在项目代码。

WSLg 不可用：

```text
WSLg is not available
```

处理方法：确认已经安装 Ubuntu WSL，打开过一次 Ubuntu，并执行：

```powershell
wsl --update
wsl --shutdown
```

然后重新打开 Docker Desktop 和 Ubuntu。

Gazebo/RViz 画面卡顿：

- 优先使用 `.\scripts\docker-run-wslg.cmd --full-gui`
- 执行 `.\scripts\docker-run-wslg.cmd --render-check` 检查 OpenGL renderer
- 确认输出里不是 `llvmpipe` 这类纯 CPU 渲染器
- 不需要看画面时，用 `.\scripts\docker-run.cmd` 无界面运行

完整构建太慢：

- 首次构建慢是正常的，因为会下载 PyTorch、PaddlePaddle 和 ROS 依赖
- 日常修改代码后使用 `.\scripts\docker-build.cmd -Fast`
- 不要频繁使用 `-NoCache`
