#!/usr/bin/env python3
"""Live visual explanation of shared-canvas vs forced pose alignment."""

import math
import threading
from collections import deque

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle
import rclpy
from rclpy.node import Node
from turtlesim.msg import Pose


COLORS = ('#e53935', '#43a047', '#1e88e5')
LABELS = ('T1 / RED', 'T2 / GREEN', 'T3 / BLUE')
CANVAS = (0.0, 11.09)


class AlignmentTap(Node):

    def __init__(self):
        super().__init__('alignment_visualizer')
        self.lock = threading.Lock()
        self.sources = [None, None, None]
        self.projected = [None, None, None]
        self.trails = [deque(maxlen=500) for _ in range(3)]
        self.subscriptions_ = []
        for index, topic in enumerate((
                '/sim1/turtle1/pose', '/sim2/turtle1/pose',
                '/sim3/turtle1/pose')):
            self.subscriptions_.append(self.create_subscription(
                Pose, topic,
                lambda msg, i=index: self.on_pose(msg, i, False), 10))
        for index, topic in (
                (1, '/sim1/projected_turtle2/pose'),
                (2, '/sim1/projected_turtle3/pose')):
            self.subscriptions_.append(self.create_subscription(
                Pose, topic,
                lambda msg, i=index: self.on_pose(msg, i, True), 10))

    def on_pose(self, msg, index, projected):
        sample = (float(msg.x), float(msg.y), float(msg.theta),
                  self.get_clock().now().nanoseconds)
        with self.lock:
            if projected:
                self.projected[index] = sample
            else:
                self.sources[index] = sample
                self.trails[index].append((sample[0], sample[1]))

    def snap(self):
        with self.lock:
            return (list(self.sources), list(self.projected),
                    [list(trail) for trail in self.trails])


def configure_pose_axis(axis, title):
    axis.set_xlim(*CANVAS)
    axis.set_ylim(*CANVAS)
    axis.set_aspect('equal')
    axis.grid(alpha=0.25)
    axis.set_xlabel('x')
    axis.set_ylabel('y')
    axis.set_title(title, fontweight='bold')


def draw_mechanism(axis):
    axis.set_xlim(0.0, 1.0)
    axis.set_ylim(0.0, 1.0)
    axis.axis('off')

    axis.add_patch(Rectangle((0.01, 0.12), 0.40, 0.76,
                             fc='#f5f5f5', ec='#555555', lw=1.5))
    axis.text(0.21, 0.80, 'SIMULATION 1', ha='center', fontweight='bold')
    axis.text(0.21, 0.65, 'ONE PROCESS / ONE CANVAS / ONE CLOCK',
              ha='center', fontsize=9)
    for x, color, label in zip((0.10, 0.21, 0.32), COLORS, LABELS):
        axis.add_patch(Circle((x, 0.38), 0.035, fc=color, ec='black'))
        axis.text(x, 0.22, label.split('/')[0], ha='center', fontsize=8)
    axis.text(0.21, 0.05, 'No projection step', ha='center', fontsize=9)

    axis.text(0.70, 0.95, 'SIMULATION 2: FORCED ALIGNMENT',
              ha='center', va='top', fontweight='bold')
    boxes = ((0.47, 'SIM1', COLORS[0]),
             (0.68, 'SIM2', COLORS[1]),
             (0.86, 'SIM3', COLORS[2]))
    for x, name, color in boxes:
        axis.add_patch(Rectangle((x, 0.34), 0.12, 0.34,
                                 fc='white', ec=color, lw=2.5))
        axis.add_patch(Circle((x + 0.06, 0.48), 0.025, fc=color, ec='black'))
        axis.text(x + 0.06, 0.60, name, ha='center', fontweight='bold')
    for start in ((0.68, 0.48), (0.86, 0.42)):
        axis.add_patch(FancyArrowPatch(
            start, (0.59, 0.48), arrowstyle='-|>', mutation_scale=14,
            color='#6a1b9a', lw=2, connectionstyle='arc3,rad=0.15'))
    axis.text(0.73, 0.18, 'pose -> 20 Hz TELEPORT -> SIM1 projection',
              ha='center', color='#6a1b9a', fontsize=9, fontweight='bold')


def main(args=None):
    rclpy.init(args=args)
    node = AlignmentTap()
    threading.Thread(target=rclpy.spin, args=(node,), daemon=True).start()

    plt.ion()
    fig = plt.figure(figsize=(12.5, 8.0))
    fig.canvas.manager.set_window_title('Turtlesim Alignment Visualizer')
    grid = fig.add_gridspec(2, 2, height_ratios=(1.0, 3.2))
    mechanism = fig.add_subplot(grid[0, :])
    source_axis = fig.add_subplot(grid[1, 0])
    aligned_axis = fig.add_subplot(grid[1, 1])
    draw_mechanism(mechanism)
    configure_pose_axis(source_axis, 'Independent source poses (comparison overlay)')
    configure_pose_axis(aligned_axis, 'SIM1 view: local + forced projections')

    source_dots = []
    source_arrows = []
    trail_lines = []
    aligned_dots = []
    source_outlines = []
    error_lines = []
    for color, label in zip(COLORS, LABELS):
        trail, = source_axis.plot([], [], color=color, lw=1.4, alpha=0.65)
        dot, = source_axis.plot([], [], 'o', color=color, mec='black',
                                ms=10, label=label)
        arrow, = source_axis.plot([], [], color=color, lw=2)
        trail_lines.append(trail)
        source_dots.append(dot)
        source_arrows.append(arrow)

        aligned, = aligned_axis.plot([], [], 'o', color=color, mec='black',
                                     ms=11, label=label)
        outline, = aligned_axis.plot([], [], 'x', color=color, ms=11, mew=2)
        error, = aligned_axis.plot([], [], '--', color=color, lw=1.2)
        aligned_dots.append(aligned)
        source_outlines.append(outline)
        error_lines.append(error)

    source_axis.legend(loc='upper right', fontsize=8)
    aligned_axis.legend(loc='upper right', fontsize=8)
    readout = aligned_axis.text(
        0.02, 0.98, '', transform=aligned_axis.transAxes,
        va='top', family='monospace', fontsize=9,
        bbox=dict(boxstyle='round,pad=0.4', fc='white', alpha=0.88))
    fig.text(0.5, 0.015,
             'solid dot = SIM1 displayed turtle | x = source pose | '
             'dashed segment = residual alignment error',
             ha='center', fontsize=9)
    fig.tight_layout(rect=(0, 0.035, 1, 1))

    try:
        while rclpy.ok() and plt.fignum_exists(fig.number):
            sources, projected, trails = node.snap()
            rows = ['FORCED ALIGNMENT (receive-time instrumentation)']
            now_ns = node.get_clock().now().nanoseconds
            for index in range(3):
                if trails[index]:
                    xs, ys = zip(*trails[index])
                    trail_lines[index].set_data(xs, ys)
                source = sources[index]
                if source is None:
                    continue
                x, y, theta, source_ns = source
                source_dots[index].set_data([x], [y])
                source_arrows[index].set_data(
                    [x, x + 0.65 * math.cos(theta)],
                    [y, y + 0.65 * math.sin(theta)])

                display = source if index == 0 else projected[index]
                if display is None:
                    continue
                px, py, _, projected_ns = display
                aligned_dots[index].set_data([px], [py])
                source_outlines[index].set_data([x], [y])
                error_lines[index].set_data([x, px], [y, py])
                if index == 0:
                    rows.append('T1 RED   local turtle (no projection)')
                else:
                    error = math.hypot(x - px, y - py)
                    skew_ms = abs(source_ns - projected_ns) / 1e6
                    age_ms = (now_ns - projected_ns) / 1e6
                    rows.append(
                        f'T{index + 1} {LABELS[index].split("/")[1].strip():5s} '
                        f'err={error:6.4f} skew={skew_ms:6.2f}ms '
                        f'age={age_ms:6.2f}ms')
            readout.set_text('\n'.join(rows))
            plt.pause(0.05)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
