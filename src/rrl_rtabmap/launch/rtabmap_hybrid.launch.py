#!/usr/bin/env python3
"""
RTAB-Map Hybrid Launch - Visual + ICP for best loop closure detection.

Strategy:
- Loop Closure Detection: Visual bag-of-words (finds candidates)
- Loop Closure Verification: Visual + ICP combined
- Odometry: External RF2O (2D laser odometry)
- 3D Map: RealSense D435i depth camera

This approach uses visual features to FIND loop closures,
then uses ICP to VERIFY and refine them.
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, SetEnvironmentVariable
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    use_sim_time = LaunchConfiguration('use_sim_time', default='false')
    
    # Fix GTK library conflict with snap
    set_gtk_path = SetEnvironmentVariable('GTK_PATH', '')
    
    # RTAB-Map parameters - Hybrid Visual + ICP
    rtabmap_parameters = {
        # Frame configuration
        'frame_id': 'base_link',
        'odom_frame_id': 'odom',
        'map_frame_id': 'map',
        'subscribe_depth': True,
        'subscribe_rgb': True,
        'subscribe_scan': True,
        'subscribe_odom_info': False,
        'approx_sync': True,
        'sync_queue_size': 10,
        'topic_queue_size': 10,
        
        # Use external odometry from RF2O
        'odom_sensor_sync': False,
        
        # TF settings (must be float, not string)
        'tf_delay': 0.05,
        'tf_tolerance': 0.1,
        'wait_for_transform': 0.5,
        
        # Database
        'database_path': '~/.ros/rtabmap.db',
        
        # ===========================================
        # HYBRID: Visual + ICP Registration
        # ===========================================
        'Reg/Strategy': '2',           # 2 = Visual + ICP combined
        'Reg/Force3DoF': 'false',      # Allow 6DoF for depth camera
        
        # ===========================================
        # Visual Features for Loop Closure DETECTION
        # ===========================================
        'Kp/DetectorStrategy': '8',    # 8 = GFTT/BRIEF (faster, works well)
        'Kp/MaxFeatures': '500',       # Moderate features
        'Kp/MaxDepth': '5.0',          # Only features within 5m (indoor)
        'Kp/MinDepth': '0.3',          
        'Kp/NNStrategy': '1',          # KNN
        'Kp/NndrRatio': '0.8',
        
        # Visual matching parameters
        'Vis/FeatureType': '8',        # GFTT/BRIEF
        'Vis/MaxFeatures': '500',
        'Vis/MaxDepth': '5.0',
        'Vis/MinDepth': '0.3',
        'Vis/MinInliers': '15',        # Minimum inliers for valid transform
        'Vis/InlierDistance': '0.1',   # 10cm inlier threshold
        'Vis/Iterations': '300',       # RANSAC iterations
        'Vis/CorNNDR': '0.8',
        'Vis/CorNNType': '1',
        'Vis/CorType': '0',            # Features matching
        
        # ===========================================
        # ICP for Loop Closure VERIFICATION
        # ===========================================
        'Icp/Strategy': '1',           # Point-to-plane
        'Icp/VoxelSize': '0.05',
        'Icp/MaxCorrespondenceDistance': '0.15',
        'Icp/Iterations': '30',
        'Icp/Epsilon': '0.001',
        'Icp/CorrespondenceRatio': '0.2',
        'Icp/PointToPlane': 'true',
        'Icp/PointToPlaneK': '5',
        'Icp/MaxTranslation': '0.5',
        'Icp/MaxRotation': '0.78',
        
        # ===========================================
        # Loop Closure Detection - MORE SENSITIVE
        # ===========================================
        'Rtabmap/DetectionRate': '2.0',
        'Rtabmap/LoopThr': '0.09',     # Lower = more loop closure candidates
        'Rtabmap/LoopRatio': '0.0',
        'Rtabmap/TimeThr': '0',
        'Rtabmap/MemoryThr': '0',
        
        # ===========================================
        # Proximity-based Loop Closure
        # ===========================================
        'RGBD/ProximityBySpace': 'true',
        'RGBD/ProximityByTime': 'false',
        'RGBD/ProximityMaxGraphDepth': '0',    # No limit
        'RGBD/ProximityPathMaxNeighbors': '10',
        'RGBD/ProximityPathFilteringRadius': '1.0',
        
        # More frequent node creation for handheld
        'RGBD/AngularUpdate': '0.1',    # ~6 degrees
        'RGBD/LinearUpdate': '0.1',     # 10cm
        
        # Neighbor link refining
        'RGBD/NeighborLinkRefining': 'true',
        
        # Graph optimization
        'RGBD/OptimizeFromGraphEnd': 'false',
        'RGBD/OptimizeMaxError': '3.0',
        
        # ===========================================
        # Memory Management
        # ===========================================
        'Mem/IncrementalMemory': 'true',
        'Mem/InitWMWithAllNodes': 'false',
        'Mem/STMSize': '30',
        'Mem/RehearsalSimilarity': '0.2',  # Lower = keep more distinct nodes
        'Mem/NotLinkedNodesKept': 'true',
        'Mem/ImagePreDecimation': '2',     # Reduce image size for faster processing
        'Mem/ImagePostDecimation': '2',
        
        # ===========================================
        # Optimizer
        # ===========================================
        'Optimizer/Strategy': '1',     # g2o
        'Optimizer/Iterations': '50',
        'Optimizer/Robust': 'true',
        'Optimizer/VarianceIgnored': 'false',
        
        # ===========================================
        # Grid/Map Generation
        # ===========================================
        'Grid/Sensor': '1',            # 1 = Use depth camera for grid
        'Grid/3D': 'true',
        'Grid/CellSize': '0.05',
        'Grid/RangeMin': '0.3',
        'Grid/RangeMax': '5.0',        # Limit range for indoor
        'Grid/MaxObstacleHeight': '2.0',
        'Grid/MaxGroundHeight': '0.1',
        'Grid/NormalsSegmentation': 'true',
        'Grid/ClusterRadius': '0.1',
        'Grid/MinClusterSize': '20',
        'Grid/FromDepth': 'true',
        
        # Point cloud filtering
        'Grid/NoiseFilteringRadius': '0.1',
        'Grid/NoiseFilteringMinNeighbors': '5',
    }
    
    # RTAB-Map SLAM node
    rtabmap_node = Node(
        package='rtabmap_slam',
        executable='rtabmap',
        name='rtabmap',
        output='screen',
        parameters=[rtabmap_parameters, {'use_sim_time': use_sim_time}],
        remappings=[
            ('rgb/image', '/camera/camera/color/image_raw'),
            ('rgb/camera_info', '/camera/camera/color/camera_info'),
            ('depth/image', '/camera/camera/aligned_depth_to_color/image_raw'),
            ('scan', '/scan'),
            ('odom', '/odom'),
        ],
        arguments=['--delete_db_on_start'],
    )
    
    # RTAB-Map visualization
    rtabmap_viz_node = Node(
        package='rtabmap_viz',
        executable='rtabmap_viz',
        name='rtabmap_viz',
        output='screen',
        parameters=[rtabmap_parameters, {'use_sim_time': use_sim_time}],
        remappings=[
            ('rgb/image', '/camera/camera/color/image_raw'),
            ('rgb/camera_info', '/camera/camera/color/camera_info'),
            ('depth/image', '/camera/camera/aligned_depth_to_color/image_raw'),
            ('scan', '/scan'),
            ('odom', '/odom'),
        ],
    )
    
    return LaunchDescription([
        set_gtk_path,
        
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='false',
            description='Use simulation time'
        ),
        
        rtabmap_node,
        rtabmap_viz_node,
    ])
