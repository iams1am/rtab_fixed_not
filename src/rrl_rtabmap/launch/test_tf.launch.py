#!/usr/bin/env python3
"""
Test Launch File - For testing TF tree and topic structure
Use this to verify the setup before connecting physical sensors
"""

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, TimerAction
from launch.substitutions import LaunchConfiguration, Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    # Package directory
    pkg_rrl_rtabmap = get_package_share_directory('rrl_rtabmap')
    
    # URDF file
    urdf_file = os.path.join(pkg_rrl_rtabmap, 'urdf', 'robot.urdf.xacro')
    robot_description = ParameterValue(Command(['xacro ', urdf_file]), value_type=str)
    rviz_config = os.path.join(pkg_rrl_rtabmap, 'rviz', 'rtabmap.rviz')

    # ============================================
    # Robot State Publisher (TF tree from URDF)
    # ============================================
    robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        name='robot_state_publisher',
        parameters=[{
            'robot_description': robot_description,
            'publish_frequency': 50.0,
        }],
        output='screen'
    )

    # ============================================
    # Joint State Publisher
    # ============================================
    joint_state_publisher = Node(
        package='joint_state_publisher',
        executable='joint_state_publisher',
        name='joint_state_publisher',
        output='screen'
    )

    # ============================================
    # Static Transform: map -> odom (for testing without odom)
    # ============================================
    static_tf_map_odom = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='static_tf_map_odom',
        arguments=['0', '0', '0', '0', '0', '0', 'map', 'odom'],
        output='screen'
    )

    # ============================================
    # Static Transform: odom -> base_link (for testing without RF2O)
    # ============================================
    static_tf_odom_base = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='static_tf_odom_base',
        arguments=['0', '0', '0', '0', '0', '0', 'odom', 'base_footprint'],
        output='screen'
    )

    # ============================================
    # RViz for visualization
    # ============================================
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', rviz_config],
        output='screen'
    )

    # ============================================
    # Print TF tree after launch (delayed)
    # ============================================
    tf_tree_check = TimerAction(
        period=3.0,
        actions=[
            ExecuteProcess(
                cmd=['ros2', 'run', 'tf2_tools', 'view_frames'],
                output='screen'
            )
        ]
    )

    return LaunchDescription([
        robot_state_publisher,
        joint_state_publisher,
        static_tf_map_odom,
        static_tf_odom_base,
        rviz_node,
        tf_tree_check,
    ])
