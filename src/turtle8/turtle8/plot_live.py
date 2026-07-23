#!/usr/bin/env python3
"""Real-time plot of the turtle's spatial coordinates."""

import math
import threading

import matplotlib.pyplot as plt
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32, Int32
from turtlesim.msg import Pose

CANVAS = (0.0, 11.09)   # turtlesim window extent


class PoseTap(Node):
    """Accumulates pose samples and odometer readings for the plotter."""

    def __init__(self):
        super().__init__('plot_live')
        self.lock = threading.Lock()
        self.t, self.x, self.y, self.th = [], [], [], []
        self.t0 = None
        self.lap = 0
        self.lap_dist = 0.0
        self.total_dist = 0.0

        self.create_subscription(Pose, 'turtle1/pose', self.on_pose, 10)
        self.create_subscription(
            Int32, 'turtle8/lap', self._set('lap'), 10)
        self.create_subscription(
            Float32, 'turtle8/lap_distance', self._set('lap_dist'), 10)
        self.create_subscription(
            Float32, 'turtle8/total_distance', self._set('total_dist'), 10)

    def _set(self, attr):
        """Build a callback that stores msg.data into the named attribute."""
        def cb(msg):
            with self.lock:
                setattr(self, attr, msg.data)
        return cb

    def on_pose(self, msg):
        now = self.get_clock().now().nanoseconds * 1e-9
        if self.t0 is None:
            self.t0 = now
        with self.lock:
            self.t.append(now - self.t0)
            self.x.append(msg.x)
            self.y.append(msg.y)
            self.th.append(msg.theta)

    def snap(self):
        with self.lock:
            return (list(self.t), list(self.x), list(self.y), list(self.th),
                    self.lap, self.lap_dist, self.total_dist)


def main(args=None):
    rclpy.init(args=args)
    node = PoseTap()

    # matplotlib demands the main thread on most backends, so ROS gets
    # relegated to a background thread.
    threading.Thread(target=rclpy.spin, args=(node,), daemon=True).start()

    plt.ion()
    fig, ax = plt.subplots(figsize=(6.5, 6.5))
    trail, = ax.plot([], [], lw=1.6, label='path')
    dot, = ax.plot([], [], 'o', ms=9, label='turtle')
    arrow = ax.annotate('', xy=(0, 0), xytext=(0, 0),
                        arrowprops=dict(arrowstyle='->', lw=1.4))

    ax.set_xlim(*CANVAS)
    ax.set_ylim(*CANVAS)
    ax.set_aspect('equal')
    ax.grid(alpha=0.3)
    ax.set_xlabel('x')
    ax.set_ylabel('y')
    ax.legend(loc='upper right')

    # Odometer readout, pinned to the top-left of the canvas.
    readout = ax.text(
        0.03, 0.97, '', transform=ax.transAxes,
        va='top', ha='left', family='monospace', fontsize=11,
        bbox=dict(boxstyle='round,pad=0.5', fc='w', ec='0.6', alpha=0.85))

    try:
        while rclpy.ok() and plt.fignum_exists(fig.number):
            t, x, y, th, lap, lap_dist, total_dist = node.snap()
            if x:
                trail.set_data(x, y)
                dot.set_data([x[-1]], [y[-1]])
                arrow.set_position((x[-1], y[-1]))
                arrow.xy = (x[-1] + 0.9 * math.cos(th[-1]),
                            y[-1] + 0.9 * math.sin(th[-1]))
                readout.set_text(
                    f'lap        {lap:d}\n'
                    f'this lap   {lap_dist:7.3f}\n'
                    f'total      {total_dist:7.3f}')
                ax.set_title(f't={t[-1]:6.2f}s   x={x[-1]:5.2f}   y={y[-1]:5.2f}')
            plt.pause(0.05)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
