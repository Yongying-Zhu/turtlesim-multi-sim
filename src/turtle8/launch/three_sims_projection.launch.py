from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, RegisterEventHandler
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch_ros.actions import Node


def simulator(namespace, background):
    r, g, b = background
    return Node(
        package='turtlesim', executable='turtlesim_node',
        namespace=namespace, name='turtlesim_node', output='screen',
        parameters=[{
            'background_r': r,
            'background_g': g,
            'background_b': b,
        }])


def generate_launch_description():
    teleop = Node(
        package='turtle8', executable='three_turtle_teleop',
        name='three_turtle_teleop', output='screen',
        condition=IfCondition(LaunchConfiguration('teleop')),
        parameters=[{'cmd_topics': [
            '/sim1/turtle1/cmd_vel',
            '/sim2/turtle1/cmd_vel',
            '/sim3/turtle1/cmd_vel',
        ]}])

    return LaunchDescription([
        DeclareLaunchArgument('teleop', default_value='true'),
        DeclareLaunchArgument('visualization', default_value='true'),
        simulator('sim1', (45, 60, 90)),
        simulator('sim2', (45, 90, 60)),
        simulator('sim3', (90, 55, 55)),
        Node(package='turtle8', executable='pose_projector',
             name='pose_projector', output='screen'),
        Node(package='turtle8', executable='alignment_visualizer',
             name='alignment_visualizer', output='screen',
             condition=IfCondition(LaunchConfiguration('visualization'))),
        teleop,
        RegisterEventHandler(OnProcessExit(
            target_action=teleop,
            on_exit=[EmitEvent(event=Shutdown(reason='keyboard node exited'))])),
    ])
