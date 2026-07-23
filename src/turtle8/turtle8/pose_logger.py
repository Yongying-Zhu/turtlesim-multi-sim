#!/usr/bin/env python3
"""Record /turtle1/pose to a timestamped CSV.

Columns: t, x, y, theta, linear_velocity, angular_velocity
t is seconds since the first sample.
"""

import csv
import os

import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32, Int32
from turtlesim.msg import Pose


class PoseLogger(Node):

    def __init__(self):
        super().__init__('pose_logger')

        self.declare_parameter('output', 'turtle_pose.csv')
        path = os.path.abspath(
            os.path.expanduser(self.get_parameter('output').value))
        os.makedirs(os.path.dirname(path) or '.', exist_ok=True)

        self.path = path
        self.fh = open(path, 'w', newline='')
        self.writer = csv.writer(self.fh)
        self.writer.writerow(
            ['t', 'x', 'y', 'theta', 'linear_velocity', 'angular_velocity',
             'lap', 'lap_distance', 'total_distance'])

        self.t0 = None
        self.count = 0

        # Odometer, published by eight_driver. Stays at 0 if it isn't running.
        self.lap = 0
        self.lap_dist = 0.0
        self.total_dist = 0.0

        self.create_subscription(Pose, 'turtle1/pose', self.on_pose, 10)
        self.create_subscription(Int32, 'turtle8/lap', self._set('lap'), 10)
        self.create_subscription(
            Float32, 'turtle8/lap_distance', self._set('lap_dist'), 10)
        self.create_subscription(
            Float32, 'turtle8/total_distance', self._set('total_dist'), 10)

        self.get_logger().info(f'logging /turtle1/pose -> {path}')

    def _set(self, attr):
        def cb(msg):
            setattr(self, attr, msg.data)
        return cb

    def on_pose(self, msg):
        now = self.get_clock().now().nanoseconds * 1e-9
        if self.t0 is None:
            self.t0 = now

        self.writer.writerow([
            f'{now - self.t0:.6f}', f'{msg.x:.6f}', f'{msg.y:.6f}',
            f'{msg.theta:.6f}', f'{msg.linear_velocity:.6f}',
            f'{msg.angular_velocity:.6f}',
            f'{self.lap:d}', f'{self.lap_dist:.6f}', f'{self.total_dist:.6f}',
        ])

        self.count += 1
        if self.count % 25 == 0:   # keep the file usable if you Ctrl-C
            self.fh.flush()

    def destroy_node(self):
        self.fh.flush()
        self.fh.close()
        self.get_logger().info(f'wrote {self.count} samples to {self.path}')
        return super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = PoseLogger()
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
