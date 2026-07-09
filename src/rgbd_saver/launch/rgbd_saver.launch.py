from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

def generate_launch_description() -> LaunchDescription:
    saving_directory_string = "saving_directory"
    rgb_topic_string = "rgb_topic"
    depth_topic_string = "depth_topic"
    imu_topic_string = "imu_topic"
    odom_topic_string = "odom_topic"

    saving_directory_argument = DeclareLaunchArgument(saving_directory_string, description="directory where the data from the turtlebot will be saved. Any contents in the directory that collide with items being saved by this node will be overridden")
    rgb_topic_argument = DeclareLaunchArgument(rgb_topic_string, description="name of topic of type sensor_msgs/msg/Image for rgb camera data")
    depth_topic_argument = DeclareLaunchArgument(depth_topic_string, description="name of topic of type sensor_msgs/msg/Image for depth data")
    imu_topic_argument = DeclareLaunchArgument(imu_topic_string, description="name of topic of type sensor_msgs/msg/Imu for accelerometer data")
    odom_topic_argument = DeclareLaunchArgument(odom_topic_string, description="name of the odom topic; used to get a position of the robot relative to the starting point")


    return LaunchDescription([
        saving_directory_argument,
        rgb_topic_argument,
        depth_topic_argument,
        imu_topic_argument,
        odom_topic_argument,
        Node(
            package="rgbd_saver",
            executable="rgbd_saver",
            parameters=[{
                saving_directory_string: LaunchConfiguration(saving_directory_string),
                rgb_topic_string: LaunchConfiguration(rgb_topic_string),
                depth_topic_string: LaunchConfiguration(depth_topic_string),
                imu_topic_string: LaunchConfiguration(imu_topic_string),
                odom_topic_string: LaunchConfiguration(odom_topic_string)
            }]
        )
    ])