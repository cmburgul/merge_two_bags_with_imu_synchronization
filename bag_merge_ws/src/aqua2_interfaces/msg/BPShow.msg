# Message for controlling the Aqua2 LED Backpack Display

int32 bpidx 0

# Fields for section colours and animation styles
bool update_left false	# defaults to false for convenience
std_msgs/ColorRGBA left_colour
int32 left_anim

bool update_centre false	# defaults to false for convenience
std_msgs/ColorRGBA centre_colour
int32 centre_anim

bool update_right false	# defaults to false for convenience
std_msgs/ColorRGBA right_colour
int32 right_anim

# Animation Style Contants
# (For use with <left|centre|right>_anim)
int32 ANIM_SOLID=0
int32 ANIM_FLASH=1
int32 ANIM_PULSE=2
int32 ANIM_CHASE_UP=3
int32 ANIM_CHASE_DOWN=4
int32 ANIM_CHASE_OUT=5
int32 ANIM_PROG_BAR=6
