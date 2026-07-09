import rclpy
from rclpy.node import Node
from rcl_interfaces.msg import ParameterDescriptor
from sensor_msgs.msg import Imu, Image
from nav_msgs.msg import Odometry

class RgbdSaver(Node):
    def __init__(self):
        super().__init__("rgbd_saver")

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

        self.get_logger().info(f"saving data in directory {self.saving_directory}")
        
    
    def rgb_topic_callback(self, msg: Image) -> None:
        # TODO: Save rgb image as png in rgb/ directory and save marker in rgb.txt file
        self.get_logger().info("Received RGB image to save")

    def depth_topic_callback(self, msg: Image) -> None:
        # TODO: Save depth image as png in depth/ directory and save marker in depth.txt file
        self.get_logger().info("Received depth image to save")

    def imu_topic_callback(self, msg: Imu) -> None:
        # TODO: Save accelerometer data in accelerometer.txt
        self.get_logger().info("Received IMU data to save")

    def odom_topic_callback(self, msg: Odometry) -> None:
        # TODO: Save odometry data in groundtruth.txt
        self.get_logger().info("Received odometry data to save")


def main(args=None):
    rclpy.init(args=args)

    rgbd_saver = RgbdSaver()

    rclpy.spin(rgbd_saver)

    rgbd_saver.destroy_node()
    rclpy.shutdown()

if __name__ == "__main__":
    main()