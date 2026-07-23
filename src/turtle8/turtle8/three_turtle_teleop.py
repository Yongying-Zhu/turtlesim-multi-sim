#!/usr/bin/env python3
"""Control three turtles from one terminal without requiring an X key listener."""

import fcntl
import math
import os
import sys
import termios
import time
import tty
from datetime import datetime

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from turtlesim.msg import Pose


KEY_GROUPS = (
    {'1': (1.0, 0.0), '2': (-1.0, 0.0),
     '3': (0.0, 1.0), '4': (0.0, -1.0)},
    {'w': (1.0, 0.0), 's': (-1.0, 0.0),
     'a': (0.0, 1.0), 'd': (0.0, -1.0)},
    {'7': (1.0, 0.0), '8': (-1.0, 0.0),
     '9': (0.0, 1.0), '0': (0.0, -1.0)},
)


class ThreeTurtleTeleop(Node):

    def __init__(self):
        super().__init__('three_turtle_teleop')
        self.declare_parameter(
            'cmd_topics',
            ['/turtle1/cmd_vel', '/turtle2/cmd_vel', '/turtle3/cmd_vel'])
        self.declare_parameter('linear_speed', 2.0)
        self.declare_parameter('angular_speed', 2.0)
        self.declare_parameter('key_timeout', 0.30)
        self.declare_parameter('mode', 'single')

        self.mode = str(self.get_parameter('mode').value)
        topics = list(self.get_parameter('cmd_topics').value)
        if self.mode == 'projection':
            topics = ['/sim1/turtle1/cmd_vel', '/sim2/turtle1/cmd_vel',
                      '/sim3/turtle1/cmd_vel']
        if len(topics) != 3:
            raise ValueError('cmd_topics must contain exactly three topics')
        self.linear_speed = float(self.get_parameter('linear_speed').value)
        self.angular_speed = float(self.get_parameter('angular_speed').value)
        self.key_timeout = float(self.get_parameter('key_timeout').value)
        self.publishers_ = [self.create_publisher(Twist, topic, 10)
                            for topic in topics]
        self.deadlines = [0.0, 0.0, 0.0]
        self.moving = [False, False, False]
        self.last_diag_time = [0.0, 0.0, 0.0]
        self.last_diag_key = ['', '', '']

        # turtlesim/Pose has no Header. Record a ROS-clock receive timestamp
        # locally so the two timing models can still be inspected.
        self.source_samples = [None, None, None]
        self.projected_samples = [None, None, None]
        if self.mode == 'projection':
            pose_topics = ['/sim1/turtle1/pose', '/sim2/turtle1/pose',
                           '/sim3/turtle1/pose']
        else:
            pose_topics = ['/turtle1/pose', '/turtle2/pose', '/turtle3/pose']
        self.pose_subscriptions = []
        for index, topic in enumerate(pose_topics):
            self.pose_subscriptions.append(self.create_subscription(
                Pose, topic,
                lambda msg, i=index: self.record_pose(msg, i, False), 10))
        if self.mode == 'projection':
            for index, topic in (
                    (1, '/sim1/projected_turtle2/pose'),
                    (2, '/sim1/projected_turtle3/pose')):
                self.pose_subscriptions.append(self.create_subscription(
                    Pose, topic,
                    lambda msg, i=index: self.record_pose(msg, i, True), 10))

        try:
            self.owns_tty_file = not sys.stdin.isatty()
            self.tty_file = (open('/dev/tty', 'rb', buffering=0)
                             if self.owns_tty_file else sys.stdin.buffer)
            self.tty_fd = self.tty_file.fileno()
            self.old_termios = termios.tcgetattr(self.tty_fd)
            self.old_flags = fcntl.fcntl(self.tty_fd, fcntl.F_GETFL)
            tty.setcbreak(self.tty_fd)
            fcntl.fcntl(
                self.tty_fd, fcntl.F_SETFL, self.old_flags | os.O_NONBLOCK)
        except (OSError, termios.error) as exc:
            raise RuntimeError(
                'cannot open /dev/tty; run the launch command in a terminal') from exc

        self.get_logger().info(
            'controls: turtle1 [1 up, 2 down, 3 left, 4 right] | '
            'turtle2 [W S A D] | turtle3 [7 8 9 0] | Q quit')
        if self.mode == 'projection':
            self.get_logger().info(
                '[ALIGN-MODE] Three independent turtlesim instances. '
                'pose_projector periodically teleports the SIM2/SIM3 poses '
                'onto their SIM1 projections. Key presses report timing and error.')
        else:
            self.get_logger().info(
                '[SHARED-MODE] Three turtles share one turtlesim process, '
                'canvas, and ROS clock domain. No projection step is required.')
        self.get_logger().info(
            '[TIMESTAMP-NOTE] turtlesim/Pose has no Header. pose_rx is the '
            'local ROS receive time, not a source-provided sample timestamp.')
        self.timer = self.create_timer(0.02, self.poll_keyboard)

    def record_pose(self, msg, index, projected):
        sample = (msg, self.get_clock().now().nanoseconds)
        if projected:
            self.projected_samples[index] = sample
        else:
            self.source_samples[index] = sample

    @staticmethod
    def format_ros_time(nanoseconds):
        seconds, nanos = divmod(nanoseconds, 1_000_000_000)
        return f'{seconds}.{nanos:09d}'

    @staticmethod
    def age_ms(now_ns, sample):
        if sample is None:
            return None
        return (now_ns - sample[1]) / 1_000_000.0

    @staticmethod
    def fmt_ms(value):
        return 'N/A' if value is None else f'{value:.2f}ms'

    def log_timing_diagnostic(self, index, key, linear, angular):
        monotonic_now = time.monotonic()
        if (key == self.last_diag_key[index] and
                monotonic_now - self.last_diag_time[index] < 0.15):
            return
        self.last_diag_time[index] = monotonic_now
        self.last_diag_key[index] = key

        now_ns = self.get_clock().now().nanoseconds
        wall = datetime.now().astimezone().isoformat(timespec='milliseconds')
        command = (f'wall={wall} ros_cmd={self.format_ros_time(now_ns)} '
                   f'key={key.upper()} turtle={index + 1} '
                   f'cmd(v={linear:.1f},w={angular:.1f})')

        if self.mode != 'projection':
            target = self.source_samples[index]
            available = [sample[1] for sample in self.source_samples
                         if sample is not None]
            span_ms = ((max(available) - min(available)) / 1_000_000.0
                       if len(available) == 3 else None)
            self.get_logger().info(
                f'[SHARED] {command} '
                f'target_pose_rx_age={self.fmt_ms(self.age_ms(now_ns, target))} '
                f'three_pose_rx_span={self.fmt_ms(span_ms)} '
                'mechanism=one-process/one-canvas/shared-clock/no-projection')
            return

        source = self.source_samples[index]
        if index == 0:
            self.get_logger().info(
                f'[ALIGN-LOCAL] {command} '
                f'pose_rx_age={self.fmt_ms(self.age_ms(now_ns, source))} '
                'mechanism=SIM1-local-turtle/no-projection')
            return

        projected = self.projected_samples[index]
        src_age = self.age_ms(now_ns, source)
        proj_age = self.age_ms(now_ns, projected)
        rx_skew = None
        position_error = None
        heading_error = None
        source_rx = 'N/A'
        projected_rx = 'N/A'
        if source is not None:
            source_rx = self.format_ros_time(source[1])
        if projected is not None:
            projected_rx = self.format_ros_time(projected[1])
        if source is not None and projected is not None:
            rx_skew = abs(source[1] - projected[1]) / 1_000_000.0
            position_error = math.hypot(
                source[0].x - projected[0].x,
                source[0].y - projected[0].y)
            heading_error = abs(math.atan2(
                math.sin(source[0].theta - projected[0].theta),
                math.cos(source[0].theta - projected[0].theta)))

        pos_text = 'N/A' if position_error is None else f'{position_error:.4f}'
        heading_text = ('N/A' if heading_error is None
                        else f'{heading_error:.4f}rad')
        self.get_logger().info(
            f'[FORCED-ALIGN] {command} source_pose_rx={source_rx} '
            f'projected_pose_rx={projected_rx} source_age={self.fmt_ms(src_age)} '
            f'projected_age={self.fmt_ms(proj_age)} '
            f'rx_skew={self.fmt_ms(rx_skew)} position_error={pos_text} '
            f'heading_error={heading_text} '
            'mechanism=SIM2-or-SIM3-pose/to-SIM1-periodic-teleport')

    def publish_motion(self, index, key, linear_sign, angular_sign):
        msg = Twist()
        msg.linear.x = linear_sign * self.linear_speed
        msg.angular.z = angular_sign * self.angular_speed
        self.publishers_[index].publish(msg)
        self.deadlines[index] = time.monotonic() + self.key_timeout
        self.moving[index] = True
        self.log_timing_diagnostic(
            index, key, msg.linear.x, msg.angular.z)

    def stop(self, index):
        self.publishers_[index].publish(Twist())
        self.moving[index] = False

    def poll_keyboard(self):
        while True:
            try:
                raw = os.read(self.tty_fd, 32)
            except BlockingIOError:
                break
            if not raw:
                break
            for byte in raw:
                key = chr(byte).lower()
                if key == 'q':
                    self.get_logger().info('Q pressed, shutting down')
                    rclpy.shutdown()
                    return
                for index, mapping in enumerate(KEY_GROUPS):
                    motion = mapping.get(key)
                    if motion is not None:
                        self.publish_motion(index, key, *motion)
                        break

        now = time.monotonic()
        for index in range(3):
            if self.moving[index] and now >= self.deadlines[index]:
                self.stop(index)

    def close_terminal(self):
        if not hasattr(self, 'tty_file'):
            return
        for index in range(3):
            self.stop(index)
        termios.tcsetattr(self.tty_fd, termios.TCSADRAIN, self.old_termios)
        fcntl.fcntl(self.tty_fd, fcntl.F_SETFL, self.old_flags)
        if self.owns_tty_file:
            self.tty_file.close()
        del self.tty_file

    def destroy_node(self):
        self.close_terminal()
        return super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = ThreeTurtleTeleop()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
