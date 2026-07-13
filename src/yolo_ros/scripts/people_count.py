#!/usr/bin/env python3

import os
import time

import cv2
from ament_index_python.packages import get_package_share_directory
from cv_bridge import CvBridge, CvBridgeError
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String
from ultralytics import YOLO


def resolve_yolo_device(value):
    requested = str(value or 'auto').strip().lower()
    if requested in ('', 'auto'):
        try:
            import torch

            return 'cuda:0' if torch.cuda.is_available() else 'cpu'
        except Exception:
            return 'cpu'
    if requested.isdigit():
        return f'cuda:{requested}'
    return requested


def get_workspace_dir(package_share):
    return os.environ.get(
        'DEMO05_WORKSPACE',
        os.path.abspath(os.path.join(package_share, '..', '..', '..', '..')),
    )


class MultiAreaProcessor(Node):
    def __init__(self):
        super().__init__('multi_area_processor')
        package_share = get_package_share_directory('yolo_ros')
        default_model_path = os.path.join(package_share, 'models', 'people.pt')
        default_output_dir = os.path.join(get_workspace_dir(package_share), 'yolo_output', 'people')
        self.declare_parameter('model_path', default_model_path)
        self.declare_parameter('output_dir', default_output_dir)
        self.declare_parameter('device', os.environ.get('YOLO_DEVICE', 'auto'))

        model_path = self.get_parameter('model_path').value
        self.output_dir = self.get_parameter('output_dir').value
        self.yolo_device = resolve_yolo_device(self.get_parameter('device').value)
        os.makedirs(os.path.join(self.output_dir, 'A'), exist_ok=True)
        os.makedirs(os.path.join(self.output_dir, 'B'), exist_ok=True)

        self.model = YOLO(model_path)
        self.model.to(self.yolo_device)
        self.get_logger().info("YOLOv8 model loaded successfully!")
        self.get_logger().info(f"YOLO device: {self.yolo_device}")
        self.get_logger().info(f"检测结果图片输出目录: {self.output_dir}")

        self.class_names = {0: 'community', 1: 'non_community'}
        self.bridge = CvBridge()

        self.image_pub_a = self.create_publisher(Image, '/A_detection_result', 1)
        self.image_pub_b = self.create_publisher(Image, '/B_detection_result', 1)
        self.text_pub_a = self.create_publisher(String, '/A_detection_text', 1)
        self.text_pub_b = self.create_publisher(String, '/B_detection_text', 1)
        self.create_subscription(Image, '/A_Community', self.image_callback_a, 10)
        self.create_subscription(Image, '/B_Community', self.image_callback_b, 10)

        self.a_processed = False
        self.b_processed = False
        self.shutdown_timer = None

        self.get_logger().info(
            "Multi Area Processor initialized! Waiting for images from /A_Community and /B_Community..."
        )
        self.get_logger().info("Each area will be processed only once.")

    def image_callback_a(self, msg):
        if not self.a_processed:
            self.process_image(msg, "A", self.image_pub_a, self.text_pub_a)
            self.a_processed = True
            self.check_all_processed()

    def image_callback_b(self, msg):
        if not self.b_processed:
            self.process_image(msg, "B", self.image_pub_b, self.text_pub_b)
            self.b_processed = True
            self.check_all_processed()

    def check_all_processed(self):
        if self.a_processed and self.b_processed and self.shutdown_timer is None:
            self.get_logger().info("All areas have been processed. Node will shutdown in 3 seconds.")
            self.shutdown_timer = self.create_timer(3.0, self.shutdown_once)

    def shutdown_once(self):
        if self.shutdown_timer is not None:
            self.shutdown_timer.cancel()
        rclpy.shutdown()

    def process_image(self, msg, area, image_publisher, text_publisher):
        try:
            try:
                cv_image = self.bridge.imgmsg_to_cv2(msg, "bgr8")
            except CvBridgeError as exc:
                self.get_logger().error(f"CVBridge error for area {area}: {exc}")
                return

            if cv_image is None or cv_image.size == 0:
                self.get_logger().warning(f"Received empty image for area {area}!")
                return

            self.get_logger().info(f"Processing image for area {area}: {cv_image.shape}")
            results = self.model(cv_image, device=self.yolo_device)
            community_count = 0
            non_community_count = 0
            processed_image = cv_image.copy()

            if results:
                for result in results:
                    boxes = result.boxes
                    if boxes is None:
                        continue
                    for box in boxes:
                        cls_id = int(box.cls[0])
                        conf = float(box.conf[0])
                        if conf < 0.5:
                            continue

                        if cls_id == 0:
                            community_count += 1
                        elif cls_id == 1:
                            non_community_count += 1

                        x1, y1, x2, y2 = map(int, box.xyxy[0])
                        label = f"{self.class_names[cls_id]} {conf:.2f}"
                        color = (0, 255, 0) if cls_id == 0 else (0, 0, 255)
                        cv2.rectangle(processed_image, (x1, y1), (x2, y2), color, 2)
                        cv2.putText(
                            processed_image,
                            label,
                            (x1, y1 - 10),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.7,
                            color,
                            2,
                        )

            total_count = community_count + non_community_count
            stats_text = (
                f"{area}街区 社区人员:{community_count} 非社区人员:{non_community_count} 总计:{total_count}"
            )
            draw_text = (
                f"{area} Community: {community_count} | "
                f"Non-Community: {non_community_count} | Total: {total_count}"
            )
            cv2.putText(processed_image, draw_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)

            self.get_logger().info("=" * 50)
            self.get_logger().info(f"{area}街区检测结果:")
            self.get_logger().info(f"  社区人员: {community_count}")
            self.get_logger().info(f"  非社区人员: {non_community_count}")
            self.get_logger().info(f"  总计: {total_count}")
            self.get_logger().info("=" * 50)

            try:
                processed_msg = self.bridge.cv2_to_imgmsg(processed_image, "bgr8")
                processed_msg.header.stamp = self.get_clock().now().to_msg()
                image_publisher.publish(processed_msg)
                text_publisher.publish(String(data=stats_text))
                self.get_logger().info(f"Area {area} processed image published")
            except CvBridgeError as exc:
                self.get_logger().error(f"Error converting processed image for area {area}: {exc}")

            timestamp = time.strftime("%Y%m%d-%H%M%S")
            output_path = os.path.join(self.output_dir, area, f'{area}_processed_{timestamp}.jpg')
            cv2.imwrite(output_path, processed_image)
            self.get_logger().info(f"Processed image for area {area} saved to: {output_path}")
        except Exception as exc:
            self.get_logger().error(f"Error processing image for area {area}: {exc}")


def main(args=None):
    rclpy.init(args=args)
    node = MultiAreaProcessor()
    try:
        rclpy.spin(node)
    finally:
        if rclpy.ok():
            node.destroy_node()
            rclpy.shutdown()


if __name__ == '__main__':
    main()
