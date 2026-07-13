#!/usr/bin/env python3

import os
import subprocess

import cv2
from ament_index_python.packages import get_package_share_directory
from cv_bridge import CvBridge
import numpy as np
from paddleocr import PaddleOCR
from PIL import Image as PILImage, ImageDraw, ImageFont
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image as ROSImage
from std_msgs.msg import String
from ultralytics import YOLO


def str_to_bool(value, default=False):
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ('1', 'true', 'yes', 'on')


def str_to_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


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


class LicensePlateRecognizer(Node):
    def __init__(self):
        super().__init__('license_plate_recognizer')
        package_share = get_package_share_directory('yolo_ros')
        default_model_path = os.path.join(package_share, 'models', 'cp.pt')
        default_output_dir = os.path.join(get_workspace_dir(package_share), 'yolo_output', 'license_plate')
        self.declare_parameter('model_path', default_model_path)
        self.declare_parameter('output_dir', default_output_dir)
        self.declare_parameter('device', os.environ.get('YOLO_DEVICE', 'auto'))
        self.declare_parameter('ocr_use_gpu', str_to_bool(os.environ.get('PADDLEOCR_USE_GPU'), True))
        self.declare_parameter('ocr_gpu_id', str_to_int(os.environ.get('PADDLEOCR_GPU_ID'), 0))

        self.model_path = self.get_parameter('model_path').value
        self.yolo_device = resolve_yolo_device(self.get_parameter('device').value)
        self.model = YOLO(self.model_path)
        self.model.to(self.yolo_device)
        self.get_logger().info(f"YOLOv8模型加载成功! 类别数: {len(self.model.names)}")
        self.get_logger().info(f"模型类别名称: {self.model.names}")
        self.get_logger().info(f"YOLO device: {self.yolo_device}")

        ocr_use_gpu = str_to_bool(self.get_parameter('ocr_use_gpu').value, True)
        ocr_gpu_id = str_to_int(self.get_parameter('ocr_gpu_id').value, 0)
        self.ocr = PaddleOCR(
            use_angle_cls=True,
            lang='ch',
            use_gpu=ocr_use_gpu,
            gpu_id=ocr_gpu_id,
            show_log=False,
            ocr_version='PP-OCRv3',
        )
        self.get_logger().info(f"PaddleOCR use_gpu={ocr_use_gpu} gpu_id={ocr_gpu_id}")
        self.get_logger().info("PaddleOCR初始化完成")

        self.bridge = CvBridge()
        self.font_path = self.find_chinese_font()
        if self.font_path:
            self.get_logger().info(f"找到中文字体: {self.font_path}")
        else:
            self.get_logger().warning("未找到中文字体，将使用默认字体（可能不支持中文）")

        self.create_subscription(ROSImage, '/C_cp', self.image_callback, 1)
        self.result_pub = self.create_publisher(ROSImage, '/license_plate_result_image', 1)
        self.text_pub = self.create_publisher(String, '/license_plate_result_text', 1)

        self.output_dir = self.get_parameter('output_dir').value
        self.original_dir = os.path.join(self.output_dir, 'original')
        self.crop_dir = os.path.join(self.output_dir, 'crop')
        self.result_dir = os.path.join(self.output_dir, 'result')
        for directory in (self.original_dir, self.crop_dir, self.result_dir):
            os.makedirs(directory, exist_ok=True)

        self.get_logger().info("车牌识别系统已启动，等待/C_cp话题的图像...")
        self.get_logger().info("结果图像将发布到: /license_plate_result_image")
        self.get_logger().info(f"结果将保存到: {self.output_dir}")

    def find_chinese_font(self):
        font_paths = [
            '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
            '/usr/share/fonts/truetype/arphic/ukai.ttc',
            '/usr/share/fonts/truetype/arphic/uming.ttc',
            '/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf',
            '/mnt/c/Windows/Fonts/simhei.ttf',
            '/mnt/c/Windows/Fonts/simsun.ttc',
            '/mnt/c/Windows/Fonts/msyh.ttc',
            '/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc',
        ]
        for path in font_paths:
            if os.path.exists(path):
                return path

        try:
            result = subprocess.run(['fc-list', ':lang=zh'], capture_output=True, text=True, check=False)
            if result.returncode == 0 and result.stdout:
                for line in result.stdout.split('\n'):
                    if ':' in line:
                        font_path = line.split(':')[0]
                        if os.path.exists(font_path):
                            return font_path
        except Exception:
            pass

        return None

    def put_chinese_text(self, image, text, position, font_size=30, color=(0, 255, 0)):
        try:
            image_pil = PILImage.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            draw = ImageDraw.Draw(image_pil)
            if self.font_path and os.path.exists(self.font_path):
                font = ImageFont.truetype(self.font_path, font_size)
            else:
                font = ImageFont.load_default()
                self.get_logger().warning("使用默认字体，中文字符可能显示异常")
            draw.text(position, text, font=font, fill=color)
            return cv2.cvtColor(np.array(image_pil), cv2.COLOR_RGB2BGR)
        except Exception as exc:
            self.get_logger().warning(f"使用PIL绘制文本失败: {exc}，回退到OpenCV")
            cv2.putText(image, text, position, cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            return image

    def image_callback(self, msg):
        try:
            cv_image = self.bridge.imgmsg_to_cv2(msg, "bgr8")
            timestamp = self.get_clock().now().nanoseconds / 1e9
            filename = f"plate_{timestamp}"
            cv2.imwrite(os.path.join(self.original_dir, f"{filename}_original.jpg"), cv_image)

            results = self.model(cv_image, device=self.yolo_device)
            plates_found = False
            plate_texts = []
            result_image = cv_image.copy()

            for result in results:
                boxes = result.boxes.xyxy.cpu().numpy()
                confidences = result.boxes.conf.cpu().numpy()
                class_ids = result.boxes.cls.cpu().numpy().astype(int)

                for i, box in enumerate(boxes):
                    class_id = class_ids[i]
                    confidence = confidences[i]
                    if self.model.names[class_id] != 'license':
                        continue

                    plates_found = True
                    x1, y1, x2, y2 = map(int, box)
                    license_plate = cv_image[y1:y2, x1:x2]
                    if license_plate.size == 0:
                        self.get_logger().warning("检测到车牌但区域无效，跳过")
                        continue

                    plate_path = os.path.join(self.crop_dir, f"{filename}_plate.jpg")
                    cv2.imwrite(plate_path, license_plate)
                    ocr_result = self.ocr.ocr(license_plate, cls=True)
                    plate_text = self.parse_ocr_result(ocr_result)
                    plate_texts.append(plate_text)
                    self.get_logger().info(f"检测到车牌: {plate_text} | 置信度: {confidence:.2f}")

                    cv2.rectangle(result_image, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    text_position = (x1, max(y1 - 35, 10))
                    result_image = self.put_chinese_text(result_image, plate_text, text_position)

            if not plates_found:
                self.get_logger().info("未检测到车牌")
                result_image = cv_image.copy()

            result_path = os.path.join(self.result_dir, f"{filename}_result.jpg")
            cv2.imwrite(result_path, result_image)
            self.get_logger().info(f"结果已保存至: {result_path}")

            result_msg = self.bridge.cv2_to_imgmsg(result_image, "bgr8")
            result_msg.header.stamp = self.get_clock().now().to_msg()
            self.result_pub.publish(result_msg)
            result_text = "车牌:" + "、".join(plate_texts) if plate_texts else "未检测到车牌"
            self.text_pub.publish(String(data=result_text))
            self.get_logger().info("结果图像已发布")
        except Exception as exc:
            self.get_logger().error(f"处理图像时出错: {exc}")

    def parse_ocr_result(self, ocr_result):
        if not ocr_result or not ocr_result[0]:
            return "未识别"

        texts = []
        for line in ocr_result[0]:
            text = line[1][0]
            confidence = line[1][1]
            if confidence > 0.5:
                texts.append(text)
        return "".join(texts)


def main(args=None):
    rclpy.init(args=args)
    node = LicensePlateRecognizer()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
