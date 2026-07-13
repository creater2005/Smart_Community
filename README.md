# demo05_ros2_ws

## Docker 部署

Win11 + NVIDIA GPU 的 Docker 部署教程请看 [DEPLOYMENT.md](DEPLOYMENT.md)。这里包含 Docker Desktop/WSL2 前置配置、GPU 自检、镜像构建、WSLg 显示 Gazebo/RViz、快速重构和迁移到其他电脑的步骤。

Docker 镜像和 GPU 运行细节也可以参考 [docker/README-gpu-win11.md](docker/README-gpu-win11.md)。

快速启动示例：

```powershell
cd E:\demo05_ros2_ws
.\scripts\docker-build.cmd
.\scripts\docker-run.cmd -CheckOnly
.\scripts\docker-run-wslg.cmd --full-gui
```

`demo05_ros2_ws` 是一个基于 ROS 2 Humble 的智慧社区仿真工作空间，集成 Gazebo 场景、小车 URDF、Nav2 导航、YOLO 图像识别、PaddleOCR 车牌文字识别和任务主控逻辑。

系统启动后，小车会在 Gazebo 社区场景中按预设航点巡逻。Nav2 负责路径规划和运动控制，主控节点按导航状态继续发布航点；到达指定区域后触发图像识别，车牌区域由 YOLO 检测后交给 PaddleOCR 识别文字，红绿灯识别结果用于控制部分航点是否继续通行。

## 功能组成

- `urdf02_gazebo`：Gazebo 场景、小车模型、传感器、交通灯插件和模型资源。
- `nav_demo`：Nav2 启动文件、地图、参数和 RViz 配置。
- `navigation`：订阅 `/waypoints`，调用 Nav2 `navigate_to_pose` action 执行航点导航。
- `com`：主控任务节点，发布巡逻航点，处理导航状态、图像采集状态和红绿灯等待逻辑。
- `yolo_ros`：图像路由、人员统计、车牌检测、PaddleOCR 车牌文字识别、红绿灯识别和智慧社区后端节点。
- `collecedata`：图像采集辅助节点。
- `urdf01_rviz`：RViz 展示用 URDF 资源。

## 环境要求

推荐环境：

- Ubuntu 22.04
- ROS 2 Humble
- Gazebo Classic 11
- Python 3

主要 ROS 依赖：

- `gazebo_ros`
- `robot_state_publisher`
- `joint_state_publisher`
- `xacro`
- `tf2_ros`
- `nav2_*`
- `slam_toolbox`
- `rviz2`
- `cv_bridge`
- `sensor_msgs`
- `geometry_msgs`
- `std_msgs`

Python 依赖：

- `ultralytics`
- `paddleocr`
- `paddlepaddle`
- `opencv-python`
- `numpy`
- `Pillow`

当前开发环境中已验证的 Python 相关版本：

```text
ultralytics==8.4.51
paddleocr==2.7.3
paddlepaddle==2.6.2
opencv-python==4.6.0.66
opencv-contrib-python==4.6.0.66
numpy==1.26.4
Pillow==12.3.0
PyYAML==6.0.3
torch==2.12.0
torchvision==0.27.0
onnx==1.21.0
onnxruntime==1.23.2
matplotlib==3.10.9
pandas==2.3.3
scipy==1.15.3
shapely==2.1.2
protobuf==7.35.1
psutil==7.2.2
requests==2.34.2
tqdm==4.68.4
```

安装 ROS 依赖：

```bash
sudo apt update
sudo apt install -y \
  ros-humble-desktop \
  ros-humble-gazebo-ros-pkgs \
  ros-humble-navigation2 \
  ros-humble-nav2-bringup \
  ros-humble-slam-toolbox \
  ros-humble-xacro \
  ros-humble-cv-bridge
```

安装 Python 依赖：

```bash
python3 -m pip install ultralytics paddleocr paddlepaddle opencv-python pillow numpy
```

## 资源说明

Gazebo 模型资源在工作空间内：

```text
src/urdf02_gazebo/models/
```

当前包含：

- `map`
- `ro1`
- `ro2`
- `cp`
- `traffic_light_gantry`

YOLO 权重已经作为 `yolo_ros` 包资源放入：

```text
src/yolo_ros/models/people.pt
src/yolo_ros/models/cp.pt
```

构建后会安装到：

```text
install/yolo_ros/share/yolo_ros/models/
```

因此 `people_count.py`、`cp.py`、`yolo_test.py` 会通过 ROS 2 的 `ament_index_python` 自动定位模型，不依赖固定用户目录。

历史目录 `model_v8/` 仍保留作为备份资源，但运行默认不再依赖它。

## 部署步骤

设置工作空间路径。请把下面的路径换成实际位置：

```bash
export DEMO05_WS=/path/to/demo05_ros2_ws
cd "$DEMO05_WS"
```

加载 ROS 2 环境并构建：

```bash
source /opt/ros/humble/setup.bash
colcon build
source install/setup.bash
```

如果需要手动指定 Gazebo 模型和插件路径：

```bash
export GAZEBO_MODEL_PATH="$DEMO05_WS/install/urdf02_gazebo/share/urdf02_gazebo/models:${GAZEBO_MODEL_PATH:-}"
export GAZEBO_PLUGIN_PATH="$DEMO05_WS/install/urdf02_gazebo/lib:${GAZEBO_PLUGIN_PATH:-}"
```

## 一键启动

推荐使用脚本启动完整系统：

```bash
cd "$DEMO05_WS"
bash scripts/start_smart_community.sh
```

脚本会从自身所在位置自动推导工作空间路径，并依次启动：

- Gazebo + Nav2 + RViz
- YOLO/PaddleOCR 识别与后端节点
- 主控任务节点

也可以显式指定工作空间：

```bash
DEMO05_WORKSPACE="$DEMO05_WS" bash "$DEMO05_WS/scripts/start_smart_community.sh"
```

启动后，在后端窗口中按 `S` 开始巡逻。按 `Ctrl+C` 可关闭脚本启动的全部进程。

无 GUI / 无 RViz 启动：

```bash
GUI=false RVIZ=false bash scripts/start_smart_community.sh
```

日志输出目录：

```text
run_logs/
```

YOLO 和 PaddleOCR 结果输出目录：

```text
$DEMO05_WS/yolo_output/
```

`ros2 launch yolo_ros yolo.launch.py` 支持覆盖输出目录：

```bash
ros2 launch yolo_ros yolo.launch.py output_dir:=/tmp/demo05_yolo_output
```

## 分模块启动

调试时可以分终端启动。每个终端先加载环境：

```bash
export DEMO05_WS=/path/to/demo05_ros2_ws
source /opt/ros/humble/setup.bash
source "$DEMO05_WS/install/setup.bash"
```

终端 1：启动仿真、Nav2 和航点导航：

```bash
ros2 launch nav_demo nav.launch.py gui:=true rviz:=true
```

终端 2：启动 YOLO、PaddleOCR 与后端：

```bash
cd "$DEMO05_WS"
ros2 launch yolo_ros yolo.launch.py
```

终端 3：启动主控任务节点：

```bash
ros2 launch com main.launch.py
```

手动触发巡逻：

```bash
ros2 topic pub --once /patrol_start std_msgs/msg/Bool "{data: true}"
```

## 常用启动入口

只启动 Gazebo 场景：

```bash
ros2 launch urdf02_gazebo demo03_env.launch.py gui:=true
```

只启动 Nav2：

```bash
ros2 launch nav_demo nav2.launch.py
```

只启动航点导航节点：

```bash
ros2 launch navigation navigation.launch.py
```

只启动主控节点：

```bash
ros2 launch com main.launch.py
```

只启动识别节点组：

```bash
ros2 launch yolo_ros yolo.launch.py
```

## 关键话题

- `/patrol_start`：开始巡逻信号，`std_msgs/msg/Bool`。
- `/waypoints`：主控发布的目标航点，`geometry_msgs/msg/PoseStamped`。
- `/navigation_status`：导航节点发布的到点状态，`std_msgs/msg/String`。
- `/image_pub_state`：到达指定区域后的图像采集状态。
- `/traffic_light_state`：红绿灯识别结果。
- `/traffic_light_required`：主控通知识别节点当前是否需要红绿灯判断。
- `/patrol_finished`：巡逻完成状态。
- `/license_plate_result_text`：PaddleOCR 输出的车牌文字结果。
- `/license_plate_result_image`：车牌检测和 OCR 标注后的图像。

## 迁移到其他机器

1. 复制整个 `demo05_ros2_ws` 工作空间。
2. 在目标机器安装 ROS 2 Humble、Gazebo、Nav2 和 Python 依赖。
3. 在目标机器重新构建：

```bash
export DEMO05_WS=/path/to/demo05_ros2_ws
cd "$DEMO05_WS"
source /opt/ros/humble/setup.bash
colcon build
source install/setup.bash
```

4. 启动完整系统：

```bash
bash scripts/start_smart_community.sh
```

工程源码和脚本中不再依赖固定的 `/home/<user>/demo05_ros2_ws` 路径。`install/` 目录中由 colcon 生成的 `package.sh` 等文件会包含当前机器的安装前缀，这是正常现象；迁移后重新 `colcon build` 即可刷新。

## 路径与输出目录

- 一键启动脚本通过脚本位置自动定位工作空间。
- Gazebo 模型通过 `urdf02_gazebo` 包内 `models` 目录加载。
- YOLO 权重通过 `yolo_ros` 包内 `models` 目录加载。
- YOLO/PaddleOCR 输出默认写入当前工作空间下的 `yolo_output/`，也可通过 `DEMO05_WORKSPACE` 或 launch 参数 `output_dir` 覆盖。
- `collecedata` 采集节点默认保存到当前用户 home 下的 `saved_cp_images/` 和 `saved_people_images/`，可通过 ROS 参数 `save_dir` 覆盖。

## 故障排查

如果 Gazebo 中模型缺失：

```bash
echo "$GAZEBO_MODEL_PATH"
find "$DEMO05_WS/install/urdf02_gazebo/share/urdf02_gazebo/models" -maxdepth 1 -type d
```

如果 Nav2 不动，先检查 `/map`、`/tf`、`/scan`、`/odom` 是否正常：

```bash
ros2 topic list
ros2 topic echo /odom --once
ros2 topic echo /scan --once
```

如果 YOLO 或 PaddleOCR 启动失败，检查 Python 包：

```bash
python3 - <<'PY'
import ultralytics
import paddleocr
import paddle
print("ultralytics ok")
print("paddleocr ok")
print("paddle", paddle.__version__)
PY
```

检查 YOLO 权重是否已安装：

```bash
find "$DEMO05_WS/install/yolo_ros/share/yolo_ros/models" -maxdepth 1 \( -type f -o -type l \)
```

如果修改了模型、launch 或脚本，重新构建：

```bash
cd "$DEMO05_WS"
source /opt/ros/humble/setup.bash
colcon build
source install/setup.bash
```
