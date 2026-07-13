ARG CUDA_TAG=11.8.0-cudnn8-devel-ubuntu22.04
FROM nvidia/cuda:${CUDA_TAG}

ARG ROS_DISTRO=humble
ARG TORCH_VERSION=2.7.1+cu118
ARG TORCHVISION_VERSION=0.22.1+cu118
ARG PYTORCH_INDEX_URL=https://download.pytorch.org/whl/cu118
ARG PADDLE_VERSION=2.6.2
ARG PADDLE_INDEX_URL=https://www.paddlepaddle.org.cn/packages/stable/cu118/
ARG UBUNTU_MIRROR=http://mirrors.aliyun.com/ubuntu

ENV DEBIAN_FRONTEND=noninteractive \
    TZ=Asia/Shanghai \
    LANG=en_US.UTF-8 \
    LC_ALL=en_US.UTF-8 \
    ROS_DISTRO=${ROS_DISTRO} \
    DEMO05_WORKSPACE=/demo05_ros2_ws \
    DEMO05_XVFB=1 \
    GUI=false \
    RVIZ=false \
    YOLO_DEVICE=0 \
    PADDLEOCR_USE_GPU=true \
    PADDLEOCR_GPU_ID=0 \
    NVIDIA_VISIBLE_DEVICES=all \
    NVIDIA_DRIVER_CAPABILITIES=compute,utility,graphics,display,video \
    QT_X11_NO_MITSHM=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DEFAULT_TIMEOUT=180 \
    PIP_RETRIES=10 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_PROGRESS_BAR=off

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

RUN printf 'Acquire::Check-Date "false";\nAcquire::Check-Valid-Until "false";\nAcquire::Retries "5";\nAcquire::http::Timeout "60";\nAcquire::https::Timeout "60";\n' \
      > /etc/apt/apt.conf.d/99no-check-date

RUN if [[ -n "${UBUNTU_MIRROR}" ]]; then \
      sed -i \
        -e "s|http://archive.ubuntu.com/ubuntu|${UBUNTU_MIRROR}|g" \
        -e "s|http://security.ubuntu.com/ubuntu|${UBUNTU_MIRROR}|g" \
        /etc/apt/sources.list; \
    fi

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
      curl \
      gnupg \
      lsb-release \
      locales \
      software-properties-common \
      tzdata && \
    locale-gen en_US.UTF-8 && \
    add-apt-repository universe && \
    curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key \
      -o /usr/share/keyrings/ros-archive-keyring.gpg && \
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo "${UBUNTU_CODENAME}") main" \
      > /etc/apt/sources.list.d/ros2.list && \
    rm -rf /var/lib/apt/lists/*

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
      bash-completion \
      build-essential \
      cmake \
      ffmpeg \
      fonts-noto-cjk \
      fonts-wqy-microhei \
      fonts-wqy-zenhei \
      gazebo \
      git \
      libgazebo-dev \
      libgl1 \
      libglib2.0-0 \
      libsm6 \
      libxext6 \
      libxrender1 \
      mesa-utils \
      python3-colcon-common-extensions \
      python3-dev \
      python3-pip \
      python3-rosdep \
      python3-setuptools \
      python3-vcstool \
      ros-${ROS_DISTRO}-ament-cmake \
      ros-${ROS_DISTRO}-cv-bridge \
      ros-${ROS_DISTRO}-desktop \
      ros-${ROS_DISTRO}-gazebo-ros-pkgs \
      ros-${ROS_DISTRO}-nav2-bringup \
      ros-${ROS_DISTRO}-navigation2 \
      ros-${ROS_DISTRO}-robot-state-publisher \
      ros-${ROS_DISTRO}-slam-toolbox \
      ros-${ROS_DISTRO}-tf2-ros \
      ros-${ROS_DISTRO}-xacro \
      xvfb && \
    rm -rf /var/lib/apt/lists/*

RUN apt-get update && \
    apt-get install -y --no-install-recommends python3-venv && \
    rm -rf /var/lib/apt/lists/*

ENV VIRTUAL_ENV=/opt/demo05-venv \
    PATH=/opt/demo05-venv/bin:${PATH}

RUN rosdep init || true && \
    rosdep update --rosdistro "${ROS_DISTRO}" || true

RUN python3 -m venv --system-site-packages "${VIRTUAL_ENV}"

COPY docker/requirements-gpu.txt /tmp/requirements-gpu.txt

RUN --mount=type=cache,id=demo05-pip-cache,target=/root/.cache/pip,sharing=locked \
    python3 -m pip install --upgrade "pip<26.2" "setuptools<80" wheel

RUN --mount=type=cache,id=demo05-pip-cache,target=/root/.cache/pip,sharing=locked \
    python3 -m pip install --ignore-installed \
      "sympy==1.14.0" \
      "mpmath==1.3.0"

RUN --mount=type=cache,id=demo05-pip-cache,target=/root/.cache/pip,sharing=locked \
    python3 -m pip install \
      --index-url "${PYTORCH_INDEX_URL}" \
      "torch==${TORCH_VERSION}" \
      "torchvision==${TORCHVISION_VERSION}"

RUN --mount=type=cache,id=demo05-pip-cache,target=/root/.cache/pip,sharing=locked \
    python3 -m pip install \
      --index-url "${PADDLE_INDEX_URL}" \
      --extra-index-url https://pypi.org/simple \
      "paddlepaddle-gpu==${PADDLE_VERSION}"

RUN --mount=type=cache,id=demo05-pip-cache,target=/root/.cache/pip,sharing=locked \
    python3 -m pip install -r /tmp/requirements-gpu.txt

WORKDIR /demo05_ros2_ws
COPY . /demo05_ros2_ws

RUN apt-get update && \
    source "/opt/ros/${ROS_DISTRO}/setup.bash" && \
    (rosdep install --from-paths src --ignore-src -r -y --rosdistro "${ROS_DISTRO}" || true) && \
    rm -rf /var/lib/apt/lists/* && \
    colcon build --symlink-install

RUN python3 -c "from paddleocr import PaddleOCR; PaddleOCR(use_angle_cls=True, lang='ch', use_gpu=False, show_log=False, ocr_version='PP-OCRv3')"

COPY docker/entrypoint.sh /usr/local/bin/demo05-entrypoint
COPY docker/gpu_check.py /usr/local/bin/demo05-gpu-check
RUN chmod +x /usr/local/bin/demo05-entrypoint /usr/local/bin/demo05-gpu-check && \
    mkdir -p /demo05_ros2_ws/run_logs /demo05_ros2_ws/yolo_output /tmp/runtime-root && \
    chmod 700 /tmp/runtime-root

ENTRYPOINT ["demo05-entrypoint"]
CMD ["bash", "scripts/start_smart_community.sh"]
