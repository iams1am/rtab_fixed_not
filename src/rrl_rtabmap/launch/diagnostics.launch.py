#!/usr/bin/env python3
"""
Diagnostics Launch File
Launches monitoring tools to verify sensor data is being received correctly
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import ExecuteProcess, TimerAction, LogInfo
from launch_ros.actions import Node


def generate_launch_description():
    """Generate diagnostics launch description."""
    
    # ============================================
    # Topic monitors (check if data is flowing)
    # ============================================
    
    # Check scan topic
    check_scan = TimerAction(
        period=2.0,
        actions=[
            ExecuteProcess(
                cmd=['ros2', 'topic', 'hz', '/scan', '--window', '5'],
                output='screen',
                shell=False
            )
        ]
    )
    
    # Check camera color
    check_color = TimerAction(
        period=3.0,
        actions=[
            ExecuteProcess(
                cmd=['ros2', 'topic', 'hz', '/camera/camera/color/image_raw', '--window', '5'],
                output='screen',
                shell=False
            )
        ]
    )
    
    # Check depth
    check_depth = TimerAction(
        period=4.0,
        actions=[
            ExecuteProcess(
                cmd=['ros2', 'topic', 'hz', '/camera/camera/aligned_depth_to_color/image_raw', '--window', '5'],
                output='screen',
                shell=False
            )
        ]
    )
    
    # Check odometry
    check_odom = TimerAction(
        period=5.0,
        actions=[
            ExecuteProcess(
                cmd=['ros2', 'topic', 'hz', '/odom', '--window', '5'],
                output='screen',
                shell=False
            )
        ]
    )
    
    # Check IMU
    check_imu = TimerAction(
        period=6.0,
        actions=[
            ExecuteProcess(
                cmd=['ros2', 'topic', 'hz', '/imu/data', '--window', '5'],
                output='screen',
                shell=False
            )
        ]
    )
    
    # List all topics
    list_topics = TimerAction(
        period=1.0,
        actions=[
            LogInfo(msg="\n\n========== AVAILABLE TOPICS ==========\n"),
            ExecuteProcess(
                cmd=['ros2', 'topic', 'list'],
                output='screen',
                shell=False
            )
        ]
    )
    
    # Check TF tree
    check_tf = TimerAction(
        period=10.0,
        actions=[
            LogInfo(msg="\n\n========== TF TREE ==========\n"),
            ExecuteProcess(
                cmd=['ros2', 'run', 'tf2_tools', 'view_frames'],
                output='screen',
                shell=False
            )
        ]
    )

    return LaunchDescription([
        LogInfo(msg="\n\n========== SENSOR DIAGNOSTICS ==========\n"),
        LogInfo(msg="Checking sensor topics and TF tree...\n"),
        list_topics,
        check_scan,
        check_color,
        check_depth,
        check_odom,
        check_imu,
        check_tf,
    ])
