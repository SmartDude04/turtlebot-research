from pathlib import Path
import numpy as np
import cv2
import depthai as dai
from cv_bridge import CvBridge

import rclpy
from rclpy.node import Node
from rcl_interfaces.msg import ParameterDescriptor
from sensor_msgs.msg import Imu, Image
from nav_msgs.msg import Odometry

class RgbdSaver(Node):
    def __init__(self):
        super().__init__("rgbd_saver")

        # Initialize CvBridge
        self.bridge = CvBridge()

        # Manually set camera focus
        pipeline = dai.Pipeline()
        rgbCam = pipeline.create(dai.node.ColorCamera)
        rgbCam.initialControl.setManualFocus(100) # 0..255

        saving_directory_string = "saving_directory"
        rgb_topic_string = "rgb_topic"
        depth_topic_string = "depth_topic"
        imu_topic_string = "imu_topic"
        odom_topic_string = "odom_topic"


        # Initialize parasmeter for topics
        self.declare_parameter(saving_directory_string, "", ParameterDescriptor(description="directory where the data from the turtlebot will be saved. Any contents in the directory that collide with items being saved by this node will be overridden"))
        self.declare_parameter(rgb_topic_string, "", ParameterDescriptor(description="name of topic of type sensor_msgs/msg/Image for rgb camera data"))
        self.declare_parameter(depth_topic_string, "", ParameterDescriptor(description="name of topic of type sensor_msgs/msg/Image for depth data"))
        self.declare_parameter(imu_topic_string, "", ParameterDescriptor(description="name of topic of type sensor_msgs/msg/Imu for accelerometer data"))
        self.declare_parameter(odom_topic_string, "", ParameterDescriptor(description="name of the odom topic; used to get a position of the robot relative to the starting point"))

        # Get parameter values
        self.saving_directory = self.get_parameter(saving_directory_string).get_parameter_value().string_value
        self.rgb_topic = self.get_parameter(rgb_topic_string).get_parameter_value().string_value
        self.depth_topic = self.get_parameter(depth_topic_string).get_parameter_value().string_value
        self.imu_topic = self.get_parameter(imu_topic_string).get_parameter_value().string_value
        self.odom_topic = self.get_parameter(odom_topic_string).get_parameter_value().string_value

        if (self.saving_directory == "" or self.rgb_topic == "" or self.depth_topic == "" or self.imu_topic == "" or self.odom_topic == ""):
            fatal_message = "All parameters must be set to non-empty strings. Exiting..."
            self.get_logger().fatal(fatal_message)
            raise RuntimeError(fatal_message)
            
        
        # Initialize subscription node
        self.rgb_topic_subscription = self.create_subscription(Image, self.rgb_topic, self.rgb_topic_callback, 10)
        self.depth_topic_subscription = self.create_subscription(Image, self.depth_topic, self.depth_topic_callback, 10)
        self.imu_topic_subscription = self.create_subscription(Imu, self.imu_topic, self.imu_topic_callback, 10)
        self.odom_topic_subscription = self.create_subscription(Odometry, self.odom_topic, self.odom_topic_callback, 10)

        # Check base directory and create if it doesn't exist
        self.dir_path = Path(self.saving_directory)
        self.get_logger().info(f"Saving data in directory {self.dir_path.resolve()}")
        if not self.dir_path.exists():
            self.get_logger().info(f"Directory {self.saving_directory} does not exist. Creating it...")
            self.dir_path.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories for rgb and depth images
        self.rgb_dir_path = self.dir_path / "rgb"
        self.depth_dir_path = self.dir_path / "depth"
        self.object_mask_dir_path = self.dir_path / "object_mask"
        if not self.rgb_dir_path.exists():
            self.get_logger().info(f"Directory {self.rgb_dir_path.resolve()} does not exist. Creating it...")
            self.rgb_dir_path.mkdir(parents=True, exist_ok=True)
        if not self.depth_dir_path.exists():
            self.get_logger().info(f"Directory {self.depth_dir_path.resolve()} does not exist. Creating it...")
            self.depth_dir_path.mkdir(parents=True, exist_ok=True)
        if not self.object_mask_dir_path.exists():
            self.get_logger().info(f"Directory {self.object_mask_dir_path.resolve()} does not exist. Creating it...")
            self.object_mask_dir_path.mkdir(parents=True, exist_ok=True)
        
        # If files exist, delete them to avoid appending to old data
        self.accelerometer_file_dir = self.dir_path / "accelerometer.txt"
        if self.accelerometer_file_dir.exists():
            self.accelerometer_file_dir.unlink()

        self.odometry_file_dir = self.dir_path / "groundtruth.txt"
        if self.odometry_file_dir.exists():
            self.odometry_file_dir.unlink()

        self.rgb_file_dir = self.dir_path / "rgb.txt"
        if self.rgb_file_dir.exists():
            self.rgb_file_dir.unlink()
        
        self.depth_file_dir = self.dir_path / "depth.txt"
        if self.depth_file_dir.exists():
            self.depth_file_dir.unlink()
        
        self.object_mask_file_dir = self.dir_path / "object_mask.txt"
        if self.object_mask_file_dir.exists():
            self.object_mask_file_dir.unlink()

        for file_path in self.rgb_dir_path.glob("*.png"):
            file_path.unlink()

        for file_path in self.depth_dir_path.glob("*.png"):
            file_path.unlink()
        
        for file_path in self.object_mask_dir_path.glob("*.png"):
            file_path.unlink()
    
    
    def rgb_topic_callback(self, msg: Image) -> None:
        '''Saves rgb image as png in rgb/ directory and save marker in rgb.txt file'''

        time_string = f"{msg.header.stamp.sec}.{msg.header.stamp.nanosec:09d}"

        # Convert image to OpenCV format
        cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")

        # Filename is in format: "{unix.seconds}.{unix-nanoseconds}.png"
        output_filename = self.rgb_dir_path / f"{time_string}.png"

        # Save image to the file
        cv2.imwrite(str(output_filename), cv_image)

        # Save marker in rgb.txt file
        with open(self.rgb_file_dir, "a") as f:
            f.write(f"{time_string} rgb/{time_string}.png\n")
        
        self.mask_objects(msg, cv_image, time_string)

    def depth_topic_callback(self, msg: Image) -> None:
        '''Saves depth image as png in depth/ directory and save marker in depth.txt file'''

        time_string = f"{msg.header.stamp.sec}.{msg.header.stamp.nanosec:09d}"

        # Convert image to OpenCV format
        cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding="passthrough")

        # Filename is in format: "{unix.seconds}.{unix-nanoseconds}.png"
        output_filename = self.depth_dir_path / f"{time_string}.png"

        # Save image to the file
        cv2.imwrite(str(output_filename), cv_image)

        # Save marker in depth.txt
        with open(self.depth_file_dir, "a") as f:
            f.write(f"{time_string} depth/{time_string}.png\n")

    def imu_topic_callback(self, msg: Imu) -> None:
        '''Saves accelerometer data in accelerometer.txt'''
        
        # Each callback execution will append a new line in the format: timestamp ax ay az
        with open(self.accelerometer_file_dir, "a") as f:
            f.write(f"{msg.header.stamp.sec}.{msg.header.stamp.nanosec:09d} {msg.linear_acceleration.x} {msg.linear_acceleration.y} {msg.linear_acceleration.z}\n")

    def odom_topic_callback(self, msg: Odometry) -> None:
        '''Saves odometry data in groundtruth.txt'''
        
        # Each callback execution will append a new line in the format: timestamp tx ty tz qx qy qz qw
        with open(self.odometry_file_dir, "a") as f:
            f.write(f"{msg.header.stamp.sec}.{msg.header.stamp.nanosec:09d} {msg.pose.pose.position.x} {msg.pose.pose.position.y} {msg.pose.pose.position.z} {msg.pose.pose.orientation.x} {msg.pose.pose.orientation.y} {msg.pose.pose.orientation.z} {msg.pose.pose.orientation.w}\n")

    def mask_objects(self, image: Image, cv_image: np.ndarray, time_string: str) -> None:
        '''Takes in a sensor_msgs/msg/Image and saves an image with objects in different colors'''

        # For now, just make an image of the same size with all zeros
        # This forces it to be single-channel grayscale
        mask_image = np.zeros(shape=(image.height, image.width), dtype=np.uint8)

        # Save the mask image to the file
        output_filename = self.object_mask_dir_path / f"{time_string}.png"
        cv2.imwrite(str(output_filename), mask_image)

        # Save marker in object_mask.txt
        with open(self.object_mask_file_dir, "a") as f:
            f.write(f"{time_string} object_mask/{time_string}.png\n")

def main(args=None):
    rclpy.init(args=args)

    rgbd_saver = RgbdSaver()

    rclpy.spin(rgbd_saver)

    rgbd_saver.destroy_node()
    rclpy.shutdown()

if __name__ == "__main__":
    main()