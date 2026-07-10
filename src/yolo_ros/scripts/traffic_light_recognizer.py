#!/usr/bin/env python3
# encoding=utf-8

import cv2
from cv_bridge import CvBridge, CvBridgeError
import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from std_msgs.msg import String


class TrafficLightRecognizer(Node):
    def __init__(self):
        super().__init__('traffic_light_recognizer')
        self.declare_parameter('image_topic', '/camera/image_raw')
        self.declare_parameter('publish_topic', '/traffic_light_state')
        self.declare_parameter('min_blob_area', 18.0)
        self.declare_parameter('publish_period', 0.2)

        self.image_topic = self.get_parameter('image_topic').value
        self.publish_topic = self.get_parameter('publish_topic').value
        self.min_blob_area = float(self.get_parameter('min_blob_area').value)
        self.publish_period = float(self.get_parameter('publish_period').value)

        self.bridge = CvBridge()
        self.last_state = None
        self.last_publish_time_ns = 0

        self.state_pub = self.create_publisher(String, self.publish_topic, 10)
        self.create_subscription(Image, self.image_topic, self.image_callback, qos_profile_sensor_data)

        self.get_logger().info(f"订阅图像话题: {self.image_topic}")
        self.get_logger().info(f"发布红绿灯识别结果: {self.publish_topic}")

    def image_callback(self, msg):
        try:
            image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        except CvBridgeError as exc:
            self.get_logger().warning(f"图像转换失败: {exc}")
            return

        state, scores = self.detect_light_state(image)
        now_ns = self.get_clock().now().nanoseconds
        should_publish = (
            state != self.last_state
            or now_ns - self.last_publish_time_ns >= int(self.publish_period * 1000000000)
        )
        if not should_publish:
            return

        self.state_pub.publish(String(data=state))
        self.last_publish_time_ns = now_ns
        if state != self.last_state:
            self.get_logger().info(
                "红绿灯识别结果: "
                f"{state} "
                f"(red={scores['red']:.1f}, yellow={scores['yellow']:.1f}, green={scores['green']:.1f})"
            )
            self.last_state = state

    def detect_light_state(self, image):
        height, width = image.shape[:2]
        x0 = int(width * 0.12)
        x1 = int(width * 0.88)
        y0 = int(height * 0.05)
        y1 = int(height * 0.70)
        roi = image[y0:y1, x0:x1]

        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        red_mask = cv2.bitwise_or(
            cv2.inRange(hsv, np.array([0, 80, 90]), np.array([10, 255, 255])),
            cv2.inRange(hsv, np.array([170, 80, 90]), np.array([180, 255, 255])),
        )
        yellow_mask = cv2.inRange(hsv, np.array([18, 70, 90]), np.array([38, 255, 255]))
        green_mask = cv2.inRange(hsv, np.array([40, 55, 80]), np.array([95, 255, 255]))

        kernel = np.ones((3, 3), np.uint8)
        masks = {
            "red": cv2.morphologyEx(red_mask, cv2.MORPH_OPEN, kernel),
            "yellow": cv2.morphologyEx(yellow_mask, cv2.MORPH_OPEN, kernel),
            "green": cv2.morphologyEx(green_mask, cv2.MORPH_OPEN, kernel),
        }
        scores = {name: self.score_mask(mask) for name, mask in masks.items()}

        best_state = max(scores, key=scores.get)
        best_score = scores[best_state]
        other_score = max(score for name, score in scores.items() if name != best_state)
        if best_score < self.min_blob_area or best_score < other_score * 1.2:
            return "unknown", scores

        return best_state, scores

    def score_mask(self, mask):
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        score = 0.0
        for contour in contours:
            area = cv2.contourArea(contour)
            if area >= self.min_blob_area:
                score += area
        return score


def main(args=None):
    rclpy.init(args=args)
    node = TrafficLightRecognizer()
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
