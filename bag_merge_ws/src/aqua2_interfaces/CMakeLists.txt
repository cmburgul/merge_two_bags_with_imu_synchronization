cmake_minimum_required(VERSION 3.5)
project(aqua2_interfaces)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# find dependencies
find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)

# uncomment the following section in order to fill in
# further dependencies manually.
# find_package(<dependency> REQUIRED)
find_package(geographic_msgs REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(std_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)

rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/Command.msg"
  "msg/Health.msg"
  "msg/AutopilotCommand.msg"
  "msg/AutopilotTargets.msg"
  "msg/AutopilotOutput.msg"
  "msg/AutopilotPIDComponents.msg"
  "msg/PeriodicLegCommand.msg"
  "msg/LegState.msg"
  "msg/Waypoint.msg"
  "msg/RobodevelState.msg"
  "msg/BBox.msg"
  "msg/TagFeedback.msg"
  "msg/OUIText.msg"
  "msg/OUILinesDisplay.msg"
  "msg/OUIStatusIndicator.msg"
  "msg/OUITagReceipt.msg"
  "msg/OUIEdgeDisplay.msg"
  "msg/OUIFullCentralDisplay.msg"
  "msg/OUIFlashIndicatorDisplay.msg"
  "msg/AudioData.msg"
  "msg/LedCreateGroup.msg"
  "msg/LedAnimation.msg"
  "msg/Soc.msg"
  "msg/Distance.msg"
  "msg/BPShow.msg"
  "msg/RobotMeta.msg"
  "msg/Checkpoint.msg"
  "msg/Path.msg"
  "srv/GetAutopilotState.srv"
  "srv/GetBool.srv"
  "srv/GetNamedBool.srv"
  "srv/GetNamedFloat.srv"
  "srv/GetNamedInt.srv"
  "srv/GetString.srv"
  "srv/MissionUpdate.srv"
  "srv/OUIGetSonemes.srv"
  "srv/OUIPlaySoneme.srv"
  "srv/OUIPlayTone.srv"
  "srv/OUISpeakText.srv"
  "srv/SetAutopilotMode.srv"
  "srv/SetBool.srv"
  "srv/SetFloat.srv"
  "srv/SetInt.srv"
  "srv/SetLegParams.srv"
  "srv/SetNamedBool.srv"
  "srv/SetNamedFloat.srv"
  "srv/SetNamedInt.srv"
  "srv/SetNamedString.srv"
  "srv/SetString.srv"
  "srv/Window.srv"
  "srv/TextOverride.srv"
  "srv/RecordTopics.srv"
  "srv/SetModule.srv"
  "srv/RemoveModule.srv"
  DEPENDENCIES geographic_msgs std_msgs geometry_msgs
)

ament_export_dependencies(rosidl_default_runtime)

ament_package()
