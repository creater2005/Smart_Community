#!/usr/bin/env python3

import os

from ament_index_python.packages import get_package_share_directory
from ultralytics import YOLO


def main():
    package_share = get_package_share_directory('yolo_ros')
    model = YOLO(os.path.join(package_share, 'models', 'cp.pt'))
    print(f"模型加载成功！类别数：{len(model.names)}")
    print(f"模型类别名称：{model.names}")


if __name__ == '__main__':
    main()
