# ros2 bag play /media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/synchronized_merge_bag/synchronized_merge_bag_0.db3 \
#   --start-offset 1107 \
#   --topics /tube1/sonar_raw \
#           /a6/imu/filtered_data \
#           /tube1/imu/data \
#           /a6/camera/left/image_raw/compressed \
#           /a6/camera/right/image_raw/compressed \
#           /tube1/flir_camera/image_raw/compressed

# ros2 bag play /media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/synchronized_merge_bag/synchronized_merge_bag_0.db3 \
#   --start-offset 150 \
#   --topics /tube1/sonar_raw \
#           /a6/imu/filtered_data \
#           /tube1/imu/data \
#           /a6/camera/left/image_raw/compressed \
#           /a6/camera/right/image_raw/compressed \
#           /tube1/flir_camera/image_raw/compressed \
#   --clock

ros2 bag play /media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/synchronized_merge_bag_21_55 \
  --topics /tube1/sonar_raw \
          /a6/imu/filtered_data \
          /tube1/imu/data \
          /a6/camera/left/image_raw/compressed \
          /a6/camera/right/image_raw/compressed \
          /tube1/flir_camera/image_raw/compressed \
  --clock

