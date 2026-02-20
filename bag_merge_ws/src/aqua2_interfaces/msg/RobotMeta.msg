# © Copyright Independent Robotics Inc. 2023

std_msgs/Header header

int32 uid
string robot_name
string ns
string robot_type
string local_ip
int32 free_disk_space  # gb
int32 total_disk_space # gb

bool has_fl_cam
bool has_fr_cam
bool has_bb_cam
bool has_ob_cam

bool has_depth
bool has_imu
bool has_compass
bool has_dvl
bool has_gnss
bool has_usbl
bool has_sonar
