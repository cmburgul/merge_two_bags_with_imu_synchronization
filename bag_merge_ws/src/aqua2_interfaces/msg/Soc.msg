# © Copyright Independent Robotics Inc. 2023
#
# State of Charge message
#	Integrates with aqua2_powmon package
################################################################################

# Level Constants
# (Ensure this matches enum in aqua2_powmon)
uint8 LEVEL_EMPTY=0
uint8 LEVEL_LOW=1
uint8 LEVEL_MID=2
uint8 LEVEL_HIGH=3
uint8 LEVEL_FULL=4
uint8 LEVEL_OVER=5

# Header
std_msgs/Header header

# SoC Fields
uint8 level	# semantic meaning (see constants)
float64 soc	#  as percentage [0.0, 100.0]
