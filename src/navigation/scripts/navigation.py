#!/usr/bin/env python3

from collections import deque
import threading

import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from action_msgs.msg import GoalStatus
from geometry_msgs.msg import PoseStamped
from nav2_msgs.action import NavigateToPose
from std_msgs.msg import String


class WaypointNavigator(Node):
    def __init__(self):
        super().__init__('waypoint_navigator')

        self.waypoint_queue = deque()
        self.queue_lock = threading.Lock()
        self.current_goal_id = 0
        self.waypoint_counter = 1
        self.is_navigating = False
        self.current_goal_handle = None

        self.create_subscription(PoseStamped, '/waypoints', self.waypoint_callback, 10)
        self.status_pub = self.create_publisher(String, '/navigation_status', 10)

        self.nav_client = ActionClient(self, NavigateToPose, 'navigate_to_pose')
        self.get_logger().info("等待 Nav2 navigate_to_pose action 服务器...")
        self.nav_client.wait_for_server()
        self.get_logger().info("已连接 Nav2 navigate_to_pose action 服务器!")

        self.create_timer(0.5, self.process_navigation)
        self.get_logger().info("导航节点已启动，等待航点...")

    def waypoint_callback(self, msg):
        with self.queue_lock:
            waypoint_id = self.waypoint_counter
            self.waypoint_counter += 1
            self.waypoint_queue.append((waypoint_id, msg))
            self.get_logger().info(f"已添加航点 {waypoint_id} 到队列")

    def process_navigation(self):
        with self.queue_lock:
            if self.is_navigating or not self.waypoint_queue:
                return

            waypoint_id, pose = self.waypoint_queue[0]
            self.current_goal_id = waypoint_id
            self.is_navigating = True

        goal = NavigateToPose.Goal()
        goal.pose = pose
        goal.pose.header.stamp = self.get_clock().now().to_msg()

        send_goal_future = self.nav_client.send_goal_async(goal)
        send_goal_future.add_done_callback(self.goal_response_callback)
        self.get_logger().info(f"开始导航至航点 {waypoint_id}")

    def goal_response_callback(self, future):
        goal_handle = future.result()
        if not goal_handle.accepted:
            self.get_logger().warning(f"导航至航点 {self.current_goal_id} 被拒绝")
            with self.queue_lock:
                self.is_navigating = False
                self.current_goal_id = 0
            return

        self.current_goal_handle = goal_handle
        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(self.navigation_done_callback)

    def navigation_done_callback(self, future):
        result = future.result()
        status = result.status

        with self.queue_lock:
            if status == GoalStatus.STATUS_SUCCEEDED:
                if self.waypoint_queue:
                    completed_id, _ = self.waypoint_queue.popleft()
                    status_msg = String(data=f"导航点{completed_id}已到达")
                    self.status_pub.publish(status_msg)
                    self.get_logger().info(status_msg.data)
            else:
                self.get_logger().warning(f"导航至航点 {self.current_goal_id} 失败: {status}")

            self.is_navigating = False
            self.current_goal_id = 0
            self.current_goal_handle = None


def main(args=None):
    rclpy.init(args=args)
    node = WaypointNavigator()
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
