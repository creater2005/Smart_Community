#!/usr/bin/env python3
# encoding=utf-8

from collections import deque
from heapq import heappop, heappush
import math
import os
import re

import cv2
import numpy as np
import rclpy
import yaml
from ament_index_python.packages import get_package_share_directory
from rclpy.node import Node
from geometry_msgs.msg import Point, PoseStamped, Quaternion
from PIL import Image
from std_msgs.msg import Header, String


class MainPublisher(Node):
    def __init__(self):
        super().__init__('main_node')
        self.state_by_waypoint = {}
        self.waypoints = self.build_lane_center_waypoints()
        self.waypoint_index = 0
        self.waiting_for_arrival = False

        self.image_state_pub = self.create_publisher(String, '/image_pub_state', 10)
        self.waypoints_pub = self.create_publisher(PoseStamped, '/waypoints', 10)
        self.create_subscription(String, '/navigation_status', self.nav_state_callback, 10)

        self.get_logger().info("创建发布器: /image_pub_state, /waypoints")
        self.get_logger().info("订阅话题: /navigation_status")
        self.get_logger().info(f"准备发布 {len(self.waypoints)} 个导航点")
        self.start_timer = self.create_timer(2.0, self.start_publishing)

    def build_lane_center_waypoints(self):
        nav_demo_share = get_package_share_directory('nav_demo')
        map_yaml_path = os.path.join(nav_demo_share, 'map', 'nav.yaml')
        with open(map_yaml_path, 'r', encoding='utf-8') as yaml_file:
            map_config = yaml.safe_load(yaml_file)

        map_image = map_config['image']
        if not os.path.isabs(map_image):
            map_image = os.path.join(os.path.dirname(map_yaml_path), map_image)

        map_path = map_image
        image = Image.open(map_path).convert('L')
        map_data = np.array(image)
        height, width = map_data.shape
        resolution = float(map_config['resolution'])
        origin_x, origin_y, origin_yaw = [float(value) for value in map_config['origin']]
        cos_yaw = math.cos(origin_yaw)
        sin_yaw = math.sin(origin_yaw)

        free = map_data > 200
        clearance = cv2.distanceTransform(free.astype(np.uint8), cv2.DIST_L2, 3)
        rows, cols = np.indices((height, width))
        border_clearance = np.minimum.reduce([rows, cols, height - 1 - rows, width - 1 - cols])
        preferred = free & (clearance >= 1.2)

        def normalize_yaw(yaw):
            return math.atan2(math.sin(yaw), math.cos(yaw))

        def world_to_map_point(x, y):
            return x, y

        def world_to_map_pose(x, y, yaw):
            map_x, map_y = world_to_map_point(x, y)
            return map_x, map_y, normalize_yaw(yaw)

        def to_cell(x, y):
            dx = x - origin_x
            dy = y - origin_y
            local_x = cos_yaw * dx + sin_yaw * dy
            local_y = -sin_yaw * dx + cos_yaw * dy
            row = int(round(height - 1 - local_y / resolution))
            col = int(round(local_x / resolution))
            return row, col

        def to_world(cell):
            row, col = cell
            local_x = col * resolution
            local_y = (height - 1 - row) * resolution
            x = origin_x + cos_yaw * local_x - sin_yaw * local_y
            y = origin_y + sin_yaw * local_x + cos_yaw * local_y
            return x, y

        def snap_to_free(x, y):
            row, col = to_cell(x, y)
            if 0 <= row < height and 0 <= col < width and free[row, col]:
                return row, col

            queue = deque([(row, col)])
            seen = {(row, col)}
            directions = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
            while queue:
                current_row, current_col = queue.popleft()
                for delta_row, delta_col in directions:
                    next_row = current_row + delta_row
                    next_col = current_col + delta_col
                    if (next_row, next_col) in seen:
                        continue
                    if not (0 <= next_row < height and 0 <= next_col < width):
                        continue
                    if abs(next_row - row) > 35 or abs(next_col - col) > 35:
                        continue
                    if free[next_row, next_col]:
                        return next_row, next_col
                    seen.add((next_row, next_col))
                    queue.append((next_row, next_col))

            raise RuntimeError(f'无法在地图中找到可通行点: x={x}, y={y}')

        def astar(start, goal):
            if start == goal:
                return [start]

            directions = [
                (-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
                (-1, -1, 1.4142), (-1, 1, 1.4142), (1, -1, 1.4142), (1, 1, 1.4142),
            ]
            queue = [(0.0, start)]
            costs = {start: 0.0}
            previous = {}

            while queue:
                _, current = heappop(queue)
                if current == goal:
                    break

                current_row, current_col = current
                for delta_row, delta_col, step_cost in directions:
                    neighbor = current_row + delta_row, current_col + delta_col
                    neighbor_row, neighbor_col = neighbor
                    if not (0 <= neighbor_row < height and 0 <= neighbor_col < width):
                        continue
                    if not free[neighbor_row, neighbor_col]:
                        continue

                    distance_from_line = max(float(clearance[neighbor_row, neighbor_col]), 0.1)
                    penalty = 7.0 / (distance_from_line * distance_from_line)
                    if not preferred[neighbor_row, neighbor_col]:
                        penalty += 20.0
                    distance_from_border = float(border_clearance[neighbor_row, neighbor_col])
                    if distance_from_border < 6.0:
                        penalty += (6.0 - distance_from_border) * 8.0

                    new_cost = costs[current] + step_cost * (1.0 + penalty)
                    if new_cost >= costs.get(neighbor, float('inf')):
                        continue

                    costs[neighbor] = new_cost
                    previous[neighbor] = current
                    heuristic = math.hypot(neighbor_row - goal[0], neighbor_col - goal[1]) * 0.6
                    heappush(queue, (new_cost + heuristic, neighbor))

            if goal not in previous:
                raise RuntimeError(f'无法规划航点路径: {start} -> {goal}')

            path = [goal]
            while path[-1] != start:
                path.append(previous[path[-1]])
            path.reverse()
            return path

        route_vias_world = [
            ('start', 0.00, 0.00),
            ('start_front', 0.00, 0.30),
            ('start_inside', 0.00, 0.60),
            ('mid_low', -0.60, 0.60),
            ('mid_inner', -1.40, 1.20),
            ('a_b', -2.55, 1.25),
            ('left_mid', -1.40, 1.80),
            ('top_left', -0.70, 3.06),
            ('parking', -0.45, 2.75),
            ('leave_parking', -0.70, 3.06),
            ('left_mid_return', -1.40, 1.80),
            ('mid_low_return', -0.60, 0.60),
            ('start_inside_return', 0.00, 0.60),
            ('start_front_return', 0.00, 0.30),
            ('start_return', 0.00, 0.00),
        ]
        route_vias = [
            (name, *world_to_map_point(x, y))
            for name, x, y in route_vias_world
        ]
        via_cells = [(name, snap_to_free(x, y)) for name, x, y in route_vias]

        full_path = []
        for index in range(len(via_cells) - 1):
            segment = astar(via_cells[index][1], via_cells[index + 1][1])
            if full_path:
                segment = segment[1:]
            full_path.extend(segment)

        via_by_cell = {cell: name for name, cell in via_cells}
        sampled_path = []
        last_kept = None
        sample_distance = 0.18
        for cell in full_path:
            keep_named_via = cell in via_by_cell
            far_enough = (
                last_kept is None
                or math.hypot(cell[0] - last_kept[0], cell[1] - last_kept[1]) * resolution >= sample_distance
            )
            if keep_named_via or far_enough:
                if not sampled_path or sampled_path[-1] != cell:
                    sampled_path.append(cell)
                    last_kept = cell

        cell_by_name = {name: cell for name, cell in via_cells}
        ab_cell = cell_by_name['a_b']
        parking_cell = cell_by_name['parking']
        final_cell = cell_by_name['start_return']

        waypoints = []
        inserted_ab = False
        for index, cell in enumerate(sampled_path):
            x, y = to_world(cell)
            next_cell = next((candidate for candidate in sampled_path[index + 1:] if candidate != cell), None)
            if next_cell is not None:
                next_x, next_y = to_world(next_cell)
                yaw = math.atan2(next_y - y, next_x - x)
            elif index > 0:
                previous_x, previous_y = to_world(sampled_path[index - 1])
                yaw = math.atan2(y - previous_y, x - previous_x)
            else:
                yaw = 0.0

            state = None
            if cell == ab_cell and not inserted_ab:
                yaw = -math.pi / 2
                state = "到达A街区"
                inserted_ab = True
            elif cell == parking_cell:
                yaw = 0.0
                state = "到达停车区域"
            elif cell == final_cell:
                yaw = math.pi

            waypoints.append({"x": round(x, 3), "y": round(y, 3), "yaw": yaw, "state": state})
            if cell == ab_cell and state == "到达A街区":
                waypoints.append({
                    "x": round(x, 3),
                    "y": round(y, 3),
                    "yaw": math.pi / 2,
                    "state": "到达B街区",
                })

        waypoints = self.replace_start_and_return_segments(waypoints)
        return waypoints

    def replace_start_and_return_segments(self, waypoints):
        def normalize_yaw(yaw):
            return math.atan2(math.sin(yaw), math.cos(yaw))

        def world_to_map_pose(x, y, yaw):
            return x, y, normalize_yaw(yaw)

        def waypoint_from_world(x, y, yaw):
            map_x, map_y, map_yaw = world_to_map_pose(x, y, yaw)
            return {"x": round(map_x, 3), "y": round(map_y, 3), "yaw": map_yaw, "state": None}

        start_exit = [
            waypoint_from_world(0.000, 0.000, math.pi / 2),
            waypoint_from_world(0.000, 0.150, math.pi / 2),
            waypoint_from_world(0.000, 0.300, math.pi / 2),
        ]
        first_front_index = next(
            index for index, waypoint in enumerate(waypoints)
            if -0.05 <= waypoint["x"] <= 0.05 and waypoint["y"] >= 0.25
        )

        last_front_index = max(
            index for index, waypoint in enumerate(waypoints)
            if -0.05 <= waypoint["x"] <= 0.05 and waypoint["y"] >= 0.25
        )
        return_home = [
            waypoint_from_world(0.000, 0.300, -math.pi / 2),
            waypoint_from_world(0.000, 0.150, -math.pi / 2),
            waypoint_from_world(0.000, 0.000, math.pi / 2),
        ]

        return start_exit + waypoints[first_front_index + 1:last_front_index] + return_home

    def start_publishing(self):
        self.start_timer.cancel()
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

    def nav_state_callback(self, nav_state_msg):
        data = nav_state_msg.data
        match = re.fullmatch(r"导航点(\d+)已到达", data)
        if not match:
            self.get_logger().info("经过途径点")
            return

        waypoint_id = int(match.group(1))
        self.waiting_for_arrival = False
        image_state = self.state_by_waypoint.get(waypoint_id)
        if image_state is not None:
            self.image_state_pub.publish(String(data=image_state))
            self.get_logger().info(f"{image_state},开始采集图像数据")
        else:
            self.get_logger().info("经过途径点")

        self.publish_next_waypoint()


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
