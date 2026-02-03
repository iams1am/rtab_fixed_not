#!/usr/bin/env python3
"""
Camera ONLY launch - Start this FIRST and wait for it to stabilize.
"""

from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    # RealSense with minimal settings
    realsense_node = Node(
        package='realsense2_camera',
        executable='realsense2_camera_node',
        name='camera',
        namespace='camera',
        parameters=[{
            # Minimum viable settings for USB 2.0
            'depth_module.depth_profile': '320x240x6',
            'rgb_camera.color_profile': '320x240x6',
            'enable_color': True,
            'enable_depth': True,
            'enable_infra1': False,
            'enable_infra2': False,
            'enable_gyro': False,
            'enable_accel': False,
            'align_depth.enable': True,
            'pointcloud.enable': False,
            'publish_tf': False,
            'depth_module.emitter_enabled': 1,
        }],
        output='screen'
    )

    return LaunchDescription([realsense_node])
