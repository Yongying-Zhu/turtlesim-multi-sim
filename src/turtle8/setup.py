import os
from glob import glob

from setuptools import setup

package_name = 'turtle8'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        (os.path.join('share', package_name), ['package.xml']),
        (os.path.join('share', package_name, 'launch'),
            glob(os.path.join('launch', '*.launch.py'))),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Yongying-Zhu',
    maintainer_email='Yongying-Zhu@users.noreply.github.com',
    description='Multi-turtle and multi-simulator ROS 2 turtlesim demos.',
    license='MIT',
    entry_points={
        'console_scripts': [
            'eight_driver = turtle8.eight_driver:main',
            'pose_logger  = turtle8.pose_logger:main',
            'plot_live    = turtle8.plot_live:main',
            'plot_csv     = turtle8.plot_csv:main',
            'three_turtle_teleop = turtle8.three_turtle_teleop:main',
            'multi_turtle_spawner = turtle8.multi_turtle_spawner:main',
            'pose_projector = turtle8.pose_projector:main',
            'alignment_visualizer = turtle8.alignment_visualizer:main',
        ],
    },
)
