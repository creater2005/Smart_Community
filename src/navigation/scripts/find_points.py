#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PoseWithCovarianceStamped


class AmclPoseListener(Node):
    def __init__(self):
        super().__init__('amcl_pose_listener')
        self.create_subscription(
            PoseWithCovarianceStamped,
            '/amcl_pose',
            self.amcl_pose_callback,
            10,
        )
        self.get_logger().info("Listening to /amcl_pose...")

    def amcl_pose_callback(self, msg):
        pose = msg.pose.pose
        x = pose.position.x
        y = pose.position.y
        ori_z = pose.orientation.z
        ori_w = pose.orientation.w
        print("{:.3f}, {:.3f}, {:.3f}, {:.3f}".format(x, y, ori_z, ori_w))


def main(args=None):
    rclpy.init(args=args)
    node = AmclPoseListener()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
