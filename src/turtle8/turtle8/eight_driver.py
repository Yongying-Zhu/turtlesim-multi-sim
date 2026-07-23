#!/usr/bin/env python3
"""Drive the turtlesim turtle along a figure-eight.

Reference curve (lemniscate of Gerono), with s = 2*pi*t/T:

    x(s) = cx + a*sin(s)
    y(s) = cy + (a/2)*sin(2s)

Differentiating gives an exact feedforward (v, w) for the unicycle model that
turtlesim implements. A proportional tracking term corrects drift caused by
timing jitter.
"""

import math

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from std_msgs.msg import Float32, Int32
from std_srvs.srv import Empty
from turtlesim.msg import Pose
from turtlesim.srv import TeleportAbsolute


def wrap(angle):
    """Wrap an angle into (-pi, pi]."""
    return math.atan2(math.sin(angle), math.cos(angle))


class EightDriver(Node):

    def __init__(self):
        super().__init__('eight_driver')

        self.declare_parameter('amplitude', 3.0)      # size of the eight
        self.declare_parameter('period', 20.0)        # seconds per full eight
        self.declare_parameter('center_x', 5.544445)  # turtlesim home
        self.declare_parameter('center_y', 5.544445)
        self.declare_parameter('rate', 50.0)          # control loop Hz
        self.declare_parameter('laps', 0.0)           # 0.0 = run forever
        self.declare_parameter('closed_loop', True)

        self.a = self.get_parameter('amplitude').value
        self.T = self.get_parameter('period').value
        self.cx = self.get_parameter('center_x').value
        self.cy = self.get_parameter('center_y').value
        self.laps = self.get_parameter('laps').value
        self.closed_loop = self.get_parameter('closed_loop').value
        rate = self.get_parameter('rate').value

        # Gains for the tracking correction.
        self.k_along, self.k_cross, self.k_heading = 1.0, 4.0, 3.0

        # turtlesim's canvas is roughly [0, 11.08]^2.
        if self.cx - self.a < 0.5 or self.cx + self.a > 10.6:
            self.get_logger().warn(
                f'amplitude {self.a} may drive the turtle into a wall')

        self.pub = self.create_publisher(Twist, 'turtle1/cmd_vel', 10)
        self.create_subscription(Pose, 'turtle1/pose', self.on_pose, 10)

        # --- odometer ------------------------------------------------------
        self.lap_pub = self.create_publisher(Int32, 'turtle8/lap', 10)
        self.lap_dist_pub = self.create_publisher(
            Float32, 'turtle8/lap_distance', 10)
        self.total_dist_pub = self.create_publisher(
            Float32, 'turtle8/total_distance', 10)

        self.lap = 0            # completed laps
        self.lap_dist = 0.0     # distance this lap, reset on each lap
        self.total_dist = 0.0   # distance since start, never reset
        self.prev = None        # previous pose, for arc-length accumulation
        self.measuring = False  # ignore the teleport jump at startup

        self.pose = None
        self.t0 = None
        self.done = False
        self.rate = rate

        self._teleport_to_start()

    def _teleport_to_start(self):
        """Place the turtle exactly on the curve at s=0 before starting.

        At s=0 the tangent points at 45 degrees, but the turtle spawns facing
        0 degrees -- without this the first lap is spent recovering.
        """
        tp = self.create_client(TeleportAbsolute, 'turtle1/teleport_absolute')
        if not tp.wait_for_service(timeout_sec=5.0):
            self.get_logger().error(
                'teleport_absolute not available -- is turtlesim_node running?')
            raise SystemExit(1)

        theta0 = self.reference(0.0)[2]
        req = TeleportAbsolute.Request()
        req.x, req.y, req.theta = float(self.cx), float(self.cy), float(theta0)
        tp.call_async(req).add_done_callback(self._on_teleported)

    def _on_teleported(self, _future):
        clr = self.create_client(Empty, 'clear')
        if clr.wait_for_service(timeout_sec=2.0):
            clr.call_async(Empty.Request())   # wipe the line the teleport drew
        self.get_logger().info(
            f'tracing figure-eight: a={self.a}, T={self.T}s, '
            f'closed_loop={self.closed_loop}')
        self.prev = None
        self.measuring = True   # from here on, pose deltas are real motion
        self.create_timer(1.0 / self.rate, self.tick)

    def reference(self, t):
        """Return (x, y, theta, v, w) on the reference curve at time t."""
        k = 2.0 * math.pi / self.T
        s = k * t

        x = self.cx + self.a * math.sin(s)
        y = self.cy + 0.5 * self.a * math.sin(2.0 * s)

        dx = self.a * k * math.cos(s)
        dy = self.a * k * math.cos(2.0 * s)
        ddx = -self.a * k * k * math.sin(s)
        ddy = -2.0 * self.a * k * k * math.sin(2.0 * s)

        v = math.hypot(dx, dy)
        w = (dx * ddy - dy * ddx) / (v * v) if v > 1e-9 else 0.0
        return x, y, math.atan2(dy, dx), v, w

    def on_pose(self, msg):
        self.pose = msg

        # Odometer: sum the straight-line hops between consecutive poses.
        # At ~62 Hz the chord is a fine approximation of the arc.
        if self.measuring and self.prev is not None:
            step = math.hypot(msg.x - self.prev[0], msg.y - self.prev[1])
            if step < 0.5:      # a bigger jump means a teleport, not driving
                self.lap_dist += step
                self.total_dist += step
        self.prev = (msg.x, msg.y)

    def tick(self):
        if self.done or self.pose is None:
            return

        now = self.get_clock().now().nanoseconds * 1e-9
        if self.t0 is None:
            self.t0 = now
        t = now - self.t0

        # A lap is one full traversal of the curve, i.e. one period T.
        lap = int(t // self.T)
        if lap > self.lap:
            self.get_logger().info(
                f'lap {lap} complete: {self.lap_dist:.3f} units '
                f'(total {self.total_dist:.3f})')
            self.lap = lap
            self.lap_dist = 0.0     # trip meter back to zero

        self.lap_pub.publish(Int32(data=int(self.lap)))
        self.lap_dist_pub.publish(Float32(data=float(self.lap_dist)))
        self.total_dist_pub.publish(Float32(data=float(self.total_dist)))

        if self.laps > 0.0 and t >= self.laps * self.T:
            self.pub.publish(Twist())
            self.get_logger().info(
                f'{self.laps} lap(s) done, stopping. '
                f'total distance {self.total_dist:.3f} units')
            self.done = True
            return

        xd, yd, thd, vd, wd = self.reference(t)

        if self.closed_loop:
            x, y, th = self.pose.x, self.pose.y, self.pose.theta
            ex = math.cos(th) * (xd - x) + math.sin(th) * (yd - y)
            ey = -math.sin(th) * (xd - x) + math.cos(th) * (yd - y)
            eth = wrap(thd - th)
            v = vd * math.cos(eth) + self.k_along * ex
            w = wd + vd * (self.k_cross * ey + self.k_heading * math.sin(eth))
        else:
            v, w = vd, wd

        cmd = Twist()
        cmd.linear.x = float(v)
        cmd.angular.z = float(w)
        self.pub.publish(cmd)


def main(args=None):
    rclpy.init(args=args)
    node = EightDriver()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.pub.publish(Twist())   # never leave the turtle driving
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
