#!/usr/bin/env python3
"""
Clip ROS2 bag to specific time range
"""

import rosbag2_py
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

# Configuration
INPUT_BAG = "/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/synchronized_merge_bag_21_18_filtered"
OUTPUT_BAG = "/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/synchronized_merge_bag_21_18_filtered_clipped"

START_TIME_SECS = 1769549817
START_TIME_NSECS = 262951135
END_TIME_SECS = 1769549965
END_TIME_NSECS = 313032150

def timestamp_to_nsecs(secs, nsecs):
    """Convert seconds and nanoseconds to total nanoseconds"""
    return secs * 1_000_000_000 + nsecs

def main():
    # Calculate start and end times in nanoseconds
    start_time_ns = timestamp_to_nsecs(START_TIME_SECS, START_TIME_NSECS)
    end_time_ns = timestamp_to_nsecs(END_TIME_SECS, END_TIME_NSECS)
    
    print(f"Clipping ROS2 bag: {INPUT_BAG}")
    print(f"Output bag: {OUTPUT_BAG}")
    print(f"Time range: {START_TIME_SECS}.{START_TIME_NSECS} to {END_TIME_SECS}.{END_TIME_NSECS}")
    print()
    
    # Open input bag for reading
    storage_options_in = rosbag2_py.StorageOptions(uri=INPUT_BAG, storage_id='sqlite3')
    converter_options = rosbag2_py.ConverterOptions(
        input_serialization_format='cdr',
        output_serialization_format='cdr'
    )
    
    reader = rosbag2_py.SequentialReader()
    reader.open(storage_options_in, converter_options)
    
    # Get topic types
    topic_types = reader.get_all_topics_and_types()
    
    print("Topics in input bag:")
    for topic in topic_types:
        print(f"  {topic.name}: {topic.type}")
    print()
    
    # Open output bag for writing
    storage_options_out = rosbag2_py.StorageOptions(uri=OUTPUT_BAG, storage_id='sqlite3')
    writer = rosbag2_py.SequentialWriter()
    writer.open(storage_options_out, converter_options)
    
    # Create topics in output bag
    for topic_metadata in topic_types:
        writer.create_topic(topic_metadata)
    
    message_count = 0
    filtered_before = 0
    filtered_after = 0
    total_messages = 0
    first_timestamp = None
    last_timestamp = None
    
    print("Processing messages...")
    print(f"Looking for messages between {start_time_ns} and {end_time_ns} ns")
    print()
    
    try:
        while reader.has_next():
            (topic, data, timestamp_ns) = reader.read_next()
            total_messages += 1
            
            # Track first and last timestamps
            if first_timestamp is None:
                first_timestamp = timestamp_ns
            last_timestamp = timestamp_ns
            
            # Filter by time range
            if timestamp_ns < start_time_ns:
                filtered_before += 1
                if total_messages % 5000 == 0:
                    time_sec = timestamp_ns / 1_000_000_000
                    print(f"Total: {total_messages} | Current time: {time_sec:.2f} | Before range: {filtered_before} | In range: {message_count}", end='\r')
                continue
                
            if timestamp_ns > end_time_ns:
                filtered_after += 1
                if filtered_after == 1:
                    print(f"\nReached end of time range at message {total_messages}")
                if total_messages % 5000 == 0:
                    print(f"Total: {total_messages} | After range: {filtered_after} | Messages saved: {message_count}", end='\r')
                continue
            
            # Write to output bag
            writer.write(topic, data, timestamp_ns)
            
            message_count += 1
            if message_count % 500 == 0:
                time_sec = timestamp_ns / 1_000_000_000
                print(f"Total: {total_messages} | Saved: {message_count} | Current time: {time_sec:.2f}", end='\r')
        
        print(f"\n\nClipping complete!")
        print(f"Total messages processed: {total_messages}")
        print(f"Messages written: {message_count}")
        print(f"Messages before time range: {filtered_before}")
        print(f"Messages after time range: {filtered_after}")
        if first_timestamp:
            print(f"First message timestamp: {first_timestamp / 1_000_000_000:.6f} s")
        if last_timestamp:
            print(f"Last message timestamp: {last_timestamp / 1_000_000_000:.6f} s")
        print(f"\nOutput bag: {OUTPUT_BAG}")
        
    finally:
        del writer
        del reader

if __name__ == '__main__':
    main()
