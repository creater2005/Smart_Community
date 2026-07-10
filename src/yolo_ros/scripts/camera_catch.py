#!/usr/bin/env python3
# encoding=utf-8

import threading

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from std_msgs.msg import String


IMAGE_TOPIC = '/camera/image_raw'


class ImageRouterNode(Node):
    def __init__(self):
        super().__init__('image_router_node')
        self.lock = threading.Lock()
        self.current_frame = None

        self.create_subscription(String, '/image_pub_state', self.state_callback, 10)
        self.create_subscription(Image, IMAGE_TOPIC, self.image_callback, qos_profile_sensor_data)

        self.pub_a = self.create_publisher(Image, '/A_Community', 10)
        self.pub_b = self.create_publisher(Image, '/B_Community', 10)
        self.pub_c = self.create_publisher(Image, '/C_cp', 10)

        self.get_logger().info("订阅状态话题: /image_pub_state")
        self.get_logger().info(f"订阅图像话题: {IMAGE_TOPIC}")
        self.get_logger().info("创建发布器: /A_Community, /B_Community, /C_cp")
        self.get_logger().info("节点已启动，等待状态和图像输入...")

    def state_callback(self, msg):
        state = msg.data
        self.get_logger().info(f"收到状态消息: {state}")

        with self.lock:
            if self.current_frame is None:
                self.get_logger().warning("当前无可用图像帧")
                return

            if state == "到达A街区":
                self.get_logger().info("发布图像到 /A_Community")
                self.pub_a.publish(self.current_frame)
            elif state == "到达B街区":
                self.get_logger().info("发布图像到 /B_Community")
                self.pub_b.publish(self.current_frame)
            elif state == "到达停车区域":
                self.get_logger().info("发布图像到 /C_cp")
                self.pub_c.publish(self.current_frame)
            else:
                self.get_logger().warning(f"未知状态: {state}")

    def image_callback(self, msg):
        with self.lock:
            self.current_frame = msg
            self.get_logger().debug("更新当前图像帧")


def main(args=None):
    rclpy.init(args=args)
    node = ImageRouterNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
