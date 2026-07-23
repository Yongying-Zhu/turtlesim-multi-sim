from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    amplitude = LaunchConfiguration('amplitude')
    period = LaunchConfiguration('period')
    laps = LaunchConfiguration('laps')
    closed_loop = LaunchConfiguration('closed_loop')
    output = LaunchConfiguration('output')
    live_plot = LaunchConfiguration('live_plot')

    return LaunchDescription([
        DeclareLaunchArgument('amplitude', default_value='3.0',
                              description='size of the eight'),
        DeclareLaunchArgument('period', default_value='20.0',
                              description='seconds per full eight'),
        DeclareLaunchArgument('laps', default_value='0.0',
                              description='0.0 = run forever'),
        DeclareLaunchArgument('closed_loop', default_value='true'),
        DeclareLaunchArgument('output', default_value='turtle_pose.csv'),
        DeclareLaunchArgument('live_plot', default_value='true'),

        Node(package='turtlesim', executable='turtlesim_node',
             name='turtlesim_node'),

        Node(package='turtle8', executable='eight_driver',
             name='eight_driver', output='screen',
             parameters=[{'amplitude': amplitude,
                          'period': period,
                          'laps': laps,
                          'closed_loop': closed_loop}]),

        Node(package='turtle8', executable='pose_logger',
             name='pose_logger', output='screen',
             parameters=[{'output': output}]),

        Node(package='turtle8', executable='plot_live',
             name='plot_live', output='screen',
             condition=IfCondition(live_plot)),
    ])
