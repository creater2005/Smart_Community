#!/usr/bin/env python3
# encoding=utf-8

import math
import re

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Point, PoseStamped, Quaternion
from std_msgs.msg import Bool, Header, String


class MainPublisher(Node):
    def __init__(self):
        super().__init__('main_node')
        self.state_by_waypoint = {}
        self.skipped_source_waypoints = {2, 3, 4, 5, 10, 11, 13, 14, 15, 16, 17, 19, 20, 21, 22, 23}
        self.green_gate_source_waypoints = {1, 12}
        self.waypoints = self.build_lane_center_waypoints()
        self.waypoint_index = 0
        self.waiting_for_arrival = False
        self.green_gate_waypoints = {
            index
            for index, waypoint in enumerate(self.waypoints, start=1)
            if waypoint["green_gate"]
        }
        self.pending_green_waypoint = None
        self.traffic_light_state = "unknown"
        self.traffic_light_stamp_ns = None
        self.green_state_timeout_ns = 1500000000
        self.patrol_started = False
        self.patrol_finished = False

        self.image_state_pub = self.create_publisher(String, '/image_pub_state', 10)
        self.waypoints_pub = self.create_publisher(PoseStamped, '/waypoints', 10)
        self.patrol_finished_pub = self.create_publisher(Bool, '/patrol_finished', 10)
        self.traffic_light_required_pub = self.create_publisher(Bool, '/traffic_light_required', 10)
        self.create_subscription(Bool, '/patrol_start', self.patrol_start_callback, 10)
        self.create_subscription(String, '/navigation_status', self.nav_state_callback, 10)
        self.create_subscription(String, '/traffic_light_state', self.traffic_light_callback, 10)

        self.get_logger().info("创建发布器: /image_pub_state, /waypoints, /patrol_finished, /traffic_light_required")
        self.get_logger().info("订阅话题: /patrol_start, /navigation_status, /traffic_light_state")
        self.get_logger().info(f"准备发布 {len(self.waypoints)} 个导航点")
        self.get_logger().info("已跳过原始导航点: 2, 3, 4, 5, 10, 11, 13, 14, 15, 16, 17, 19, 20, 21, 22, 23")

    def build_lane_center_waypoints(self):
        def normalize_yaw(yaw):
            return math.atan2(math.sin(yaw), math.cos(yaw))

        ros1_waypoints = [
            (1.1, 0.0, 0.0),
            (3.3, 0.0, 0.0),
            (3.3, 0.0, math.pi / 2),
            (3.3, 1.290, math.pi / 2),
            (3.3, 1.290, math.pi),
            (2.452, 1.260, math.pi),
            (2.522, 1.230, -math.pi / 2),
            (2.522, 1.230, math.pi / 2),
            (2.522, 1.230, math.pi),
            (1.730, 1.230, math.pi),
            (1.730, 1.230, math.pi / 2),
            (1.730, 2.000, math.pi / 2),
            (1.810, 3.550, math.pi / 2),
            (1.810, 3.550, math.pi),
            (0.620, 3.550, math.pi),
            (0.620, 3.550, -math.pi / 2),
            (0.620, 2.750, -math.pi / 2),
            (0.620, 2.750, math.pi),
            (0.620, 2.750, math.pi * 3 / 2),
            (0.640, 0.570, -math.pi / 2),
            (0.620, -0.000, -math.pi / 2),
            (0.620, -0.000, math.pi),
            (0.000, -0.000, math.pi),
            (-0.050, -0.080, 0.0),
        ]
        state_by_source_index = {
            7: "到达A街区",
            8: "到达B街区",
            18: "到达停车区域",
        }
        waypoints = []
        for source_index, (ros1_x, ros1_y, ros1_yaw) in enumerate(ros1_waypoints, start=1):
            if source_index in self.skipped_source_waypoints:
                continue

            waypoints.append({
                "x": round(-ros1_y, 3),
                "y": round(ros1_x, 3),
                "yaw": normalize_yaw(ros1_yaw + math.pi / 2),
                "state": state_by_source_index.get(source_index),
                "green_gate": source_index in self.green_gate_source_waypoints,
                "source_index": source_index,
            })
        return waypoints

    def patrol_start_callback(self, msg):
        if not msg.data:
            return
        if self.patrol_finished:
            self.get_logger().info("巡逻已结束，忽略重复启动信号")
            return
        if self.patrol_started:
            self.get_logger().info("巡逻已启动，忽略重复启动信号")
            return

        self.patrol_started = True
        self.get_logger().info("收到开始巡逻信号，发布第一个导航点")
        self.publish_next_waypoint()

    def create_pose(self, x, y, z=0.0, yaw=0.0):
        pose = PoseStamped()
        pose.header = Header(stamp=self.get_clock().now().to_msg(), frame_id='map')
        pose.pose.position = Point(x=x, y=y, z=z)
        half_yaw = yaw * 0.5
        pose.pose.orientation = Quaternion(
            x=0.0,
            y=0.0,
            z=math.sin(half_yaw),
            w=math.cos(half_yaw),
        )
        return pose

    def publish_next_waypoint(self):
        if self.waiting_for_arrival:
            return

        if self.waypoint_index >= len(self.waypoints):
            self.get_logger().info("所有导航点已发布完成")
            return

        wp = self.waypoints[self.waypoint_index]
        pose = self.create_pose(wp["x"], wp["y"], yaw=wp["yaw"])
        self.waypoints_pub.publish(pose)
        self.waypoint_index += 1
        if wp.get("state") is not None:
            self.state_by_waypoint[self.waypoint_index] = wp["state"]
        self.waiting_for_arrival = True
        self.get_logger().info(
            f"已发布导航点 {self.waypoint_index}: x={wp['x']}, y={wp['y']}, yaw={wp['yaw']:.2f}"
        )

    def traffic_light_callback(self, msg):
        state = self.normalize_traffic_light_state(msg.data)
        if state != self.traffic_light_state:
            self.get_logger().info(f"识别到红绿灯状态: {state}")

        self.traffic_light_state = state
        self.traffic_light_stamp_ns = self.get_clock().now().nanoseconds

        if self.pending_green_waypoint is not None and self.is_green_light_recent():
            waypoint_id = self.pending_green_waypoint
            self.pending_green_waypoint = None
            self.publish_traffic_light_required(False)
            self.get_logger().info(f"导航点{waypoint_id}绿灯放行，继续前往下一个导航点")
            self.publish_next_waypoint()

    def normalize_traffic_light_state(self, state):
        normalized = state.strip().lower()
        if normalized in {"green", "g", "go", "绿灯", "绿色"}:
            return "green"
        if normalized in {"yellow", "y", "黄灯", "黄色"}:
            return "yellow"
        if normalized in {"red", "r", "stop", "红灯", "红色"}:
            return "red"
        return "unknown"

    def is_green_light_recent(self):
        if self.traffic_light_state != "green" or self.traffic_light_stamp_ns is None:
            return False

        age_ns = self.get_clock().now().nanoseconds - self.traffic_light_stamp_ns
        return 0 <= age_ns <= self.green_state_timeout_ns

    def wait_for_green_or_continue(self, waypoint_id):
        if waypoint_id not in self.green_gate_waypoints:
            self.publish_traffic_light_required(False)
            self.publish_next_waypoint()
            return

        self.publish_traffic_light_required(True)
        if self.is_green_light_recent():
            self.publish_traffic_light_required(False)
            self.get_logger().info(f"导航点{waypoint_id}已到达，当前为绿灯，继续前往下一个导航点")
            self.publish_next_waypoint()
            return

        self.pending_green_waypoint = waypoint_id
        self.get_logger().info(f"导航点{waypoint_id}已到达，等待识别到绿灯后再继续")

    def publish_traffic_light_required(self, required):
        self.traffic_light_required_pub.publish(Bool(data=required))

    def nav_state_callback(self, nav_state_msg):
        data = nav_state_msg.data
        match = re.fullmatch(r"导航点(\d+)已到达", data)
        if not match:
            self.get_logger().info("经过途径点")
            return

        waypoint_id = int(match.group(1))
        self.waiting_for_arrival = False

        if waypoint_id >= len(self.waypoints):
            self.patrol_finished = True
            self.publish_traffic_light_required(False)
            self.patrol_finished_pub.publish(Bool(data=True))
            self.get_logger().info("巡逻结束")
            return

        image_state = self.state_by_waypoint.get(waypoint_id)
        if image_state is not None:
            self.image_state_pub.publish(String(data=image_state))
            self.get_logger().info(f"{image_state},开始采集图像数据")
        else:
            self.get_logger().info("经过途径点")

        self.wait_for_green_or_continue(waypoint_id)


def main(args=None):
    rclpy.init(args=args)
    node = MainPublisher()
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
