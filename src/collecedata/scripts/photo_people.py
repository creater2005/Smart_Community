#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import glob
import os
from threading import Lock

import cv2
from cv_bridge import CvBridge, CvBridgeError
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image


class ImageSaver(Node):
    def __init__(self):
        super().__init__('image_saver_node')
        self.declare_parameter('save_dir', os.path.expanduser('~/saved_people_images'))
        self.declare_parameter('image_topic', '/camera/image_raw')

        self.bridge = CvBridge()
        self.base_dir = self.get_parameter('save_dir').value
        os.makedirs(self.base_dir, exist_ok=True)

        self.save_count = self._get_max_existing_count() + 1
        self.get_logger().info(
            f"检测到历史最大编号: {self.save_count - 1}，本次从 {self.save_count} 开始保存"
        )

        self.current_image = None
        self.lock = Lock()

        image_topic = self.get_parameter('image_topic').value
        self.create_subscription(Image, image_topic, self.image_callback, 10)
        self.get_logger().info(f"订阅图像话题: {image_topic}")

        cv2.namedWindow('Camera Preview', cv2.WINDOW_AUTOSIZE)
        self.create_timer(0.1, self.preview_timer)
        self.get_logger().info("节点启动，等待图像数据...（按 Q 键保存当前帧）")

    def _get_max_existing_count(self):
        max_count = 0
        for file_path in glob.glob(os.path.join(self.base_dir, 'people*.jpg')):
            file_basename = os.path.basename(file_path)
            try:
                count = int(file_basename.split('people')[1].split('.')[0])
                max_count = max(max_count, count)
            except (IndexError, ValueError):
                self.get_logger().warning(f"忽略不符合命名规则的文件: {file_basename}")
        return max_count

    def image_callback(self, msg):
        try:
            cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
            with self.lock:
                self.current_image = cv_image
            self.get_logger().debug("成功接收并转换图像")
        except CvBridgeError as exc:
            self.get_logger().error(f"图像转换失败: {exc}")
        except Exception as exc:
            self.get_logger().error(f"回调函数异常: {exc}")

    def save_current_image(self):
        with self.lock:
            if self.current_image is None:
                self.get_logger().warning("无有效图像可保存")
                return False

            filename = os.path.join(self.base_dir, f"people{self.save_count}.jpg")
            try:
                cv2.imwrite(filename, self.current_image)
                self.get_logger().info(f"成功保存图像到: {filename}")
                self.save_count += 1
                return True
            except Exception as exc:
                self.get_logger().error(f"保存图像失败: {exc}（路径: {filename}）")
                return False

    def preview_timer(self):
        with self.lock:
            image = None if self.current_image is None else self.current_image.copy()
        if image is not None:
            cv2.imshow('Camera Preview', image)

        key = cv2.waitKey(1) & 0xFF
        if key in (ord('q'), ord('Q')):
            self.save_current_image()


def main(args=None):
    rclpy.init(args=args)
    node = ImageSaver()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        cv2.destroyAllWindows()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
