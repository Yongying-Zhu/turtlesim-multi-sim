#!/usr/bin/env python3
"""Spawn turtle2 and turtle3 in a single turtlesim instance."""

import rclpy
from rclpy.node import Node
from turtlesim.srv import Spawn


class MultiTurtleSpawner(Node):

    def __init__(self):
        super().__init__('multi_turtle_spawner')
        self.client = self.create_client(Spawn, '/spawn')
        self.requests = [
            ('turtle2', 3.0, 8.0, 0.0),
            ('turtle3', 8.0, 3.0, 0.0),
        ]
        self.busy = False
        self.timer = self.create_timer(0.2, self.try_spawn)

    def try_spawn(self):
        if self.busy or not self.requests or not self.client.service_is_ready():
            return
        name, x, y, theta = self.requests.pop(0)
        request = Spawn.Request()
        request.name = name
        request.x = x
        request.y = y
        request.theta = theta
        self.busy = True
        future = self.client.call_async(request)
        future.add_done_callback(lambda result, n=name: self.on_spawned(result, n))

    def on_spawned(self, future, name):
        self.busy = False
        try:
            future.result()
            self.get_logger().info(f'spawned {name}')
        except Exception as exc:
            self.get_logger().error(f'failed to spawn {name}: {exc}')
        if not self.requests:
            self.timer.cancel()


def main(args=None):
    rclpy.init(args=args)
    node = MultiTurtleSpawner()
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
