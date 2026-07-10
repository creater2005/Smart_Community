#!/usr/bin/env python3
# encoding=utf-8

import cv2
from cv_bridge import CvBridge
import numpy as np
from PIL import Image as PILImage, ImageDraw, ImageFont
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from std_msgs.msg import Bool, String


class SmartCommunityBackend(Node):
    def __init__(self):
        super().__init__('smart_community_backend')
        self.bridge = CvBridge()

        self.front_img = None
        self.a_img = None
        self.b_img = None
        self.plate_img = None
        self.a_text = "A街区：等待识别"
        self.b_text = "B街区：等待识别"
        self.plate_text = "车牌：等待识别"
        self.nav_status = "等待启动"
        self.light_status = None
        self.light_stamp_ns = None
        self.last_logged_light = None
        self.show_light_status = False
        self.patrol_running = False
        self.patrol_finished = False

        self.patrol_pub = self.create_publisher(Bool, '/patrol_start', 10)
        self.create_subscription(Image, '/camera/image_raw', self.front_callback, qos_profile_sensor_data)
        self.create_subscription(Image, '/A_detection_result', self.a_callback, 10)
        self.create_subscription(Image, '/B_detection_result', self.b_callback, 10)
        self.create_subscription(Image, '/license_plate_result_image', self.plate_callback, 10)
        self.create_subscription(String, '/A_detection_text', self.a_text_callback, 10)
        self.create_subscription(String, '/B_detection_text', self.b_text_callback, 10)
        self.create_subscription(String, '/license_plate_result_text', self.plate_text_callback, 10)
        self.create_subscription(String, '/navigation_status', self.nav_status_callback, 10)
        self.create_subscription(String, '/traffic_light_state', self.light_callback, 10)
        self.create_subscription(Bool, '/traffic_light_required', self.light_required_callback, 10)
        self.create_subscription(Bool, '/patrol_finished', self.finished_callback, 10)

        self.title_font = self.load_font(42)
        self.state_font = self.load_font(30)
        self.text_font = self.load_font(24)

        self.window_name = "智慧社区后端系统"
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(self.window_name, 1280, 900)
        self.timer = self.create_timer(1.0 / 30.0, self.render)
        self.get_logger().info("智慧社区后端系统已启动，按 S 键开始巡逻")

    def load_font(self, size):
        font_paths = [
            '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
            '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
            '/usr/share/fonts/truetype/arphic/ukai.ttc',
            '/usr/share/fonts/truetype/arphic/uming.ttc',
        ]
        for font_path in font_paths:
            try:
                return ImageFont.truetype(font_path, size)
            except Exception:
                pass
        return ImageFont.load_default()

    def front_callback(self, msg):
        self.front_img = self.to_cv_image(msg)

    def a_callback(self, msg):
        self.a_img = self.to_cv_image(msg)

    def b_callback(self, msg):
        self.b_img = self.to_cv_image(msg)

    def plate_callback(self, msg):
        self.plate_img = self.to_cv_image(msg)

    def a_text_callback(self, msg):
        self.a_text = msg.data

    def b_text_callback(self, msg):
        self.b_text = msg.data

    def plate_text_callback(self, msg):
        self.plate_text = msg.data

    def nav_status_callback(self, msg):
        self.nav_status = msg.data
        if self.patrol_running and not self.patrol_finished:
            self.nav_status = f"当前巡逻情况：{msg.data}"

    def light_callback(self, msg):
        self.light_status = msg.data.strip().lower()
        self.light_stamp_ns = self.get_clock().now().nanoseconds
        if self.show_light_status and self.light_status != self.last_logged_light:
            self.get_logger().info(f"后端收到红绿灯状态: {self.light_display_text()}")
            self.last_logged_light = self.light_status

    def light_required_callback(self, msg):
        self.show_light_status = msg.data
        if self.show_light_status:
            self.get_logger().info("进入红绿灯识别点，后端显示红绿灯状态")
        else:
            self.last_logged_light = None

    def finished_callback(self, msg):
        if msg.data:
            self.patrol_finished = True
            self.patrol_running = False
            self.show_light_status = False
            self.nav_status = "巡逻结束"

    def to_cv_image(self, msg):
        try:
            return self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        except Exception as exc:
            self.get_logger().debug(f"图像转换失败: {exc}")
            return None

    def image_or_blank(self, image, width, height, label):
        if image is None:
            canvas = np.zeros((height, width, 3), dtype=np.uint8)
            cv2.putText(canvas, label, (30, height // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (130, 130, 130), 2)
            return canvas
        return cv2.resize(image, (width, height))

    def render(self):
        try:
            top = self.image_or_blank(self.front_img, 1280, 430, "Waiting for camera image")
            a_panel = self.image_or_blank(self.a_img, 426, 290, "A Community")
            b_panel = self.image_or_blank(self.b_img, 427, 290, "B Community")
            plate_panel = self.image_or_blank(self.plate_img, 427, 290, "License Plate")
            bottom = np.hstack((a_panel, b_panel, plate_panel))
            footer = np.zeros((180, 1280, 3), dtype=np.uint8)
            frame = np.vstack((top, bottom, footer))

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_img = PILImage.fromarray(rgb)
            draw = ImageDraw.Draw(pil_img)

            draw.rectangle([(0, 0), (1280, 78)], fill=(10, 18, 28))
            draw.text((34, 16), "智慧社区后端系统", font=self.title_font, fill=(240, 248, 255))
            draw.text((760, 24), self.status_text(), font=self.state_font, fill=self.status_color())
            draw.text((1060, 28), "按 S 出发", font=self.text_font, fill=(255, 220, 90))

            self.draw_panel_title(draw, 0, 430, 426, "A街区情况")
            self.draw_panel_title(draw, 426, 430, 427, "B街区情况")
            self.draw_panel_title(draw, 853, 430, 427, "车牌情况")

            draw.rectangle([(0, 720), (1280, 900)], fill=(8, 12, 18))
            draw.text((32, 742), self.a_text, font=self.text_font, fill=(95, 220, 255))
            draw.text((32, 788), self.b_text, font=self.text_font, fill=(95, 220, 255))
            draw.text((32, 834), self.plate_text, font=self.text_font, fill=(95, 220, 255))
            draw.text((720, 742), self.nav_status, font=self.text_font, fill=(235, 240, 245))
            if self.show_light_status:
                self.draw_light_status(draw, 720, 786)

            final = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
            cv2.imshow(self.window_name, final)

            key = cv2.waitKey(1) & 0xFF
            if key in (ord('s'), ord('S')):
                self.start_patrol()
            elif key == 27:
                raise KeyboardInterrupt
        except KeyboardInterrupt:
            raise
        except Exception as exc:
            self.get_logger().error(f"界面渲染异常: {exc}")

    def draw_panel_title(self, draw, x, y, width, title):
        draw.rectangle([(x, y), (x + width, y + 42)], fill=(12, 22, 34))
        draw.text((x + 18, y + 8), title, font=self.text_font, fill=(245, 248, 252))

    def status_text(self):
        if self.patrol_finished:
            return "巡逻结束"
        if self.patrol_running:
            return "正在巡逻"
        return "等待启动"

    def status_color(self):
        if self.patrol_finished:
            return (255, 95, 95)
        if self.patrol_running:
            return (80, 255, 135)
        return (255, 220, 90)

    def light_display_text(self):
        if self.light_stamp_ns is None:
            return "未收到状态"

        age_ns = self.get_clock().now().nanoseconds - self.light_stamp_ns
        if age_ns > 2000000000:
            return "状态超时"

        if self.light_status in ("green", "g", "go", "绿灯", "绿色"):
            return "绿灯"
        if self.light_status in ("yellow", "y", "黄灯", "黄色"):
            return "黄灯"
        if self.light_status in ("red", "r", "stop", "红灯", "红色"):
            return "红灯"
        return "未识别"

    def light_display_color(self):
        text = self.light_display_text()
        if text == "绿灯":
            return (70, 255, 120)
        if text == "黄灯":
            return (255, 220, 70)
        if text == "红灯":
            return (255, 80, 80)
        return (160, 170, 180)

    def draw_light_status(self, draw, x, y):
        color = self.light_display_color()
        draw.rectangle([(x, y - 8), (1248, y + 42)], fill=(14, 24, 36), outline=(52, 72, 92), width=2)
        draw.ellipse([(x + 18, y + 4), (x + 46, y + 32)], fill=color)
        draw.text((x + 62, y + 2), f"红绿灯状态：{self.light_display_text()}", font=self.text_font, fill=(245, 248, 252))

    def start_patrol(self):
        if self.patrol_running or self.patrol_finished:
            return
        self.patrol_running = True
        self.nav_status = "当前巡逻情况：已出发"
        self.patrol_pub.publish(Bool(data=True))
        self.get_logger().info("已发布开始巡逻信号")


def main(args=None):
    rclpy.init(args=args)
    node = SmartCommunityBackend()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("智慧社区后端系统退出")
    finally:
        cv2.destroyAllWindows()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
