# RRL RTAB-Map 3D SLAM Package

This package provides 3D SLAM capabilities using RTAB-Map with the following sensors:
- **Depth Camera**: Intel RealSense D435i
- **2D LiDAR**: RPLidar A3
- **IMU**: WIT CMP10
- **Odometry**: RF2O Laser Odometry (from laser scans)

## Prerequisites

Make sure the following packages are installed:
```bash
sudo apt install ros-jazzy-rtabmap-ros ros-jazzy-realsense2-camera ros-jazzy-imu-filter-madgwick
```

## Quick Start

### 1. Test TF Tree (without physical sensors)
```bash
source ~/rrl2026_ws/install/setup.bash
ros2 launch rrl_rtabmap test_tf.launch.py
```

### 2. Launch All Sensors
```bash
source ~/rrl2026_ws/install/setup.bash
ros2 launch rrl_rtabmap sensors_bringup.launch.py
```

### 3. Full Bringup (Sensors + RTAB-Map)
```bash
source ~/rrl2026_ws/install/setup.bash
ros2 launch rrl_rtabmap bringup.launch.py
```

### 4. RTAB-Map Only (if sensors are already running)
```bash
source ~/rrl2026_ws/install/setup.bash
ros2 launch rrl_rtabmap rtabmap_slam.launch.py
```

## Launch Arguments

### sensors_bringup.launch.py
| Argument | Default | Description |
|----------|---------|-------------|
| `use_lidar` | `true` | Enable RPLidar A3 |
| `use_camera` | `true` | Enable RealSense D435i |
| `use_imu` | `true` | Enable WIT IMU |
| `use_odometry` | `true` | Enable RF2O Laser Odometry |
| `lidar_port` | `/dev/ttyUSB0` | LiDAR serial port |
| `imu_port` | `/dev/imu_usb` | IMU serial port |

### rtabmap_slam.launch.py
| Argument | Default | Description |
|----------|---------|-------------|
| `localization` | `false` | Set `true` to use existing map |
| `rtabmap_viz` | `true` | Launch RTAB-Map visualization |
| `rviz` | `false` | Launch RViz2 |
| `database_path` | `~/.ros/rtabmap.db` | Map database location |

## USB Device Setup

### Create udev rules for consistent device names:

1. Find your device info:
```bash
udevadm info -a -n /dev/ttyUSB0 | grep -E 'ATTRS{idVendor}|ATTRS{idProduct}|ATTRS{serial}'
```

2. Create udev rules file:
```bash
sudo nano /etc/udev/rules.d/99-sensors.rules
```

3. Add rules (adjust vendor/product IDs):
```
# RPLidar
SUBSYSTEM=="tty", ATTRS{idVendor}=="10c4", ATTRS{idProduct}=="ea60", SYMLINK+="rplidar"

# WIT IMU
SUBSYSTEM=="tty", ATTRS{idVendor}=="1a86", ATTRS{idProduct}=="7523", SYMLINK+="imu_usb"
```

4. Reload rules:
```bash
sudo udevadm control --reload-rules
sudo udevadm trigger
```

## TF Frame Tree

```
map
 └── odom
      └── base_footprint
           └── base_link
                ├── laser
                ├── imu_link
                └── camera_link
                     ├── camera_depth_frame
                     │    └── camera_depth_optical_frame
                     └── camera_color_frame
                          └── camera_color_optical_frame
```

## Troubleshooting

### Red frames / broken map in RTAB-Map
1. **Check TF tree**: Ensure all frames are connected
   ```bash
   ros2 run tf2_tools view_frames
   ```
   
2. **Check sensor topics**:
   ```bash
   ros2 topic list
   ros2 topic hz /scan /camera/camera/color/image_raw /camera/camera/aligned_depth_to_color/image_raw /odom
   ```

3. **Verify odometry is publishing**:
   ```bash
   ros2 topic echo /odom --once
   ```

4. **Check time synchronization**: All sensors should have similar timestamps

### Camera not starting
```bash
# Reset RealSense
sudo systemctl restart udev
# Or physically reconnect the camera
```

### LiDAR permission denied
```bash
sudo chmod 666 /dev/ttyUSB0
# Or add user to dialout group
sudo usermod -a -G dialout $USER
# Then logout and login again
```

## Key Topics

| Topic | Type | Description |
|-------|------|-------------|
| `/scan` | sensor_msgs/LaserScan | LiDAR scan data |
| `/camera/camera/color/image_raw` | sensor_msgs/Image | RGB image |
| `/camera/camera/aligned_depth_to_color/image_raw` | sensor_msgs/Image | Depth image |
| `/camera/camera/color/camera_info` | sensor_msgs/CameraInfo | Camera intrinsics |
| `/imu/data` | sensor_msgs/Imu | Filtered IMU data |
| `/odom` | nav_msgs/Odometry | Robot odometry from RF2O |
| `/rtabmap/cloud_map` | sensor_msgs/PointCloud2 | 3D point cloud map |
| `/rtabmap/grid_map` | nav_msgs/OccupancyGrid | 2D occupancy grid |

## Sensor Mounting Notes

Adjust the positions in `urdf/robot.urdf.xacro` to match your physical setup:
- **laser**: Position relative to `base_link` (default: x=0.1, y=0, z=0.1)
- **imu_link**: Position relative to `base_link` (default: x=0, y=0, z=0.05)
- **camera_link**: Position relative to `base_link` (default: x=0.15, y=0, z=0.08)
