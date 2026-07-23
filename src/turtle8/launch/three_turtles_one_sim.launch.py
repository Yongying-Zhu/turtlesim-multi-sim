from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, RegisterEventHandler
from launch.conditions import IfCondition
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    teleop = Node(
        package='turtle8', executable='three_turtle_teleop',
        name='three_turtle_teleop', output='screen',
        condition=IfCondition(LaunchConfiguration('teleop')))

    return LaunchDescription([
        DeclareLaunchArgument('teleop', default_value='true'),
        Node(package='turtlesim', executable='turtlesim_node',
             name='turtlesim_node', output='screen'),
        Node(package='turtle8', executable='multi_turtle_spawner',
             name='multi_turtle_spawner', output='screen'),
        teleop,
        RegisterEventHandler(OnProcessExit(
            target_action=teleop,
            on_exit=[EmitEvent(event=Shutdown(reason='keyboard node exited'))])),
    ])
