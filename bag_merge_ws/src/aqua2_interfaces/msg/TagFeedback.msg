# © Copyright Independent Robotics Inc. 2023

uint64 im_width_px
uint64 im_height_px

uint64 num_tags
uint64[] tag_corners_px # should have numTags*8 elements: TopLeftX, TopLeftY, TopRightX, TopRightY, BottomRightX, BottomRightY, BottomLeftX, BottomLeftY

string msg
