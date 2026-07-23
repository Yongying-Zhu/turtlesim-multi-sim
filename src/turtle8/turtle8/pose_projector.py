#!/usr/bin/env python3
"""Mirror sim2 and sim3 turtle poses as penless turtles inside sim1."""

import rclpy
from rclpy.node import Node
from turtlesim.msg import Pose
from turtlesim.srv import SetPen, Spawn, TeleportAbsolute


class ProjectedTurtle:

    def __init__(self, owner, source_topic, target_name, initial_xy,
                 trail_color):
        self.owner = owner
        self.name = target_name
        self.pose = None
        self.teleport_busy = False
        self.ready = False
        self.spawn_sent = False
        self.trail_enabled = False
        self.trail_color = trail_color

        owner.create_subscription(Pose, source_topic, self.on_pose, 10)
        self.spawn_client = owner.create_client(Spawn, '/sim1/spawn')
        self.pen_client = owner.create_client(
            SetPen, f'/sim1/{target_name}/set_pen')
        self.teleport_client = owner.create_client(
            TeleportAbsolute, f'/sim1/{target_name}/teleport_absolute')
        self.initial_xy = initial_xy

    def on_pose(self, msg):
        self.pose = msg

    def setup(self):
        if self.spawn_sent or not self.spawn_client.service_is_ready():
            return
        request = Spawn.Request()
        request.name = self.name
        request.x, request.y = self.initial_xy
        request.theta = 0.0
        self.spawn_sent = True
        self.spawn_client.call_async(request).add_done_callback(self.on_spawned)

    def on_spawned(self, future):
        try:
            future.result()
        except Exception as exc:
            self.owner.get_logger().error(
                f'failed to create projection {self.name}: {exc}')
            return
        if not self.pen_client.wait_for_service(timeout_sec=2.0):
            self.owner.get_logger().error(
                f'set_pen unavailable for projection {self.name}')
            return
        request = SetPen.Request()
        request.off = 1
        self.pen_client.call_async(request).add_done_callback(self.on_pen_disabled)

    def on_pen_disabled(self, future):
        try:
            future.result()
            self.ready = True
            self.owner.get_logger().info(f'projection {self.name} is ready')
        except Exception as exc:
            self.owner.get_logger().error(
                f'failed to disable pen for {self.name}: {exc}')

    def update(self):
        if (not self.ready or self.pose is None or self.teleport_busy or
                not self.teleport_client.service_is_ready()):
            return
        request = TeleportAbsolute.Request()
        request.x = float(self.pose.x)
        request.y = float(self.pose.y)
        request.theta = float(self.pose.theta)
        self.teleport_busy = True
        self.teleport_client.call_async(request).add_done_callback(
            self.on_teleported)

    def on_teleported(self, future):
        try:
            future.result()
        except Exception as exc:
            self.teleport_busy = False
            self.owner.get_logger().warn(
                f'projection update failed for {self.name}: {exc}')
            return

        # The first teleport is performed with the pen off, avoiding a false
        # line from the arbitrary spawn point. Enable the identity color only
        # after the projection is sitting on its real source pose.
        if not self.trail_enabled:
            request = SetPen.Request()
            request.r, request.g, request.b = self.trail_color
            request.width = 4
            request.off = 0
            self.pen_client.call_async(request).add_done_callback(
                self.on_trail_enabled)
            return
        self.teleport_busy = False

    def on_trail_enabled(self, future):
        self.teleport_busy = False
        try:
            future.result()
            self.trail_enabled = True
            self.owner.get_logger().info(
                f'projection trail enabled for {self.name}')
        except Exception as exc:
            self.owner.get_logger().error(
                f'failed to enable projection trail for {self.name}: {exc}')


class PoseProjector(Node):

    def __init__(self):
        super().__init__('pose_projector')
        self.projections = [
            ProjectedTurtle(
                self, '/sim2/turtle1/pose', 'projected_turtle2',
                (3.0, 8.0), (55, 190, 85)),
            ProjectedTurtle(
                self, '/sim3/turtle1/pose', 'projected_turtle3',
                (8.0, 3.0), (45, 125, 235)),
        ]
        # turtlesim cannot recolor the turtle sprite through ROS services.
        # Use fixed red/green/blue pens so each real turtle has an unambiguous
        # visual identity in its own simulator window.
        self.source_pens = [
            (self.create_client(SetPen, '/sim1/turtle1/set_pen'),
             (230, 60, 60), 'turtle1/red'),
            (self.create_client(SetPen, '/sim2/turtle1/set_pen'),
             (55, 190, 85), 'turtle2/green'),
            (self.create_client(SetPen, '/sim3/turtle1/set_pen'),
             (45, 125, 235), 'turtle3/blue'),
        ]
        self.pen_requests_sent = [False, False, False]
        self.create_timer(0.2, self.setup)
        self.create_timer(0.05, self.update)

    def setup(self):
        for projection in self.projections:
            projection.setup()
        for index, (client, color, label) in enumerate(self.source_pens):
            if self.pen_requests_sent[index] or not client.service_is_ready():
                continue
            request = SetPen.Request()
            request.r, request.g, request.b = color
            request.width = 4
            request.off = 0
            self.pen_requests_sent[index] = True
            client.call_async(request).add_done_callback(
                lambda future, name=label: self.on_source_pen_set(future, name))

    def on_source_pen_set(self, future, label):
        try:
            future.result()
            self.get_logger().info(f'visual identity ready: {label} pen')
        except Exception as exc:
            self.get_logger().error(f'failed to set {label} pen: {exc}')

    def update(self):
        for projection in self.projections:
            projection.update()


def main(args=None):
    rclpy.init(args=args)
    node = PoseProjector()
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
