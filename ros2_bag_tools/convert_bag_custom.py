#!/usr/bin/env python3
"""
Custom ROS2 to ROS1 bag converter that handles message type issues.
"""
from pathlib import Path
from rosbags.rosbag2 import Reader as Rosbag2Reader
from rosbags.rosbag1 import Writer as Rosbag1Writer
from rosbags.typesys import get_types_from_msg, register_types

# Register common sensor_msgs types
SENSOR_MSGS = """
uint8[] data
"""

def convert_bag(input_path, output_path, topics_to_include=None):
    """Convert ROS2 bag to ROS1 bag."""
    input_path = Path(input_path)
    output_path = Path(output_path)
    
    print(f"Converting {input_path} to {output_path}")
    
    with Rosbag2Reader(input_path) as reader, Rosbag1Writer(output_path) as writer:
        # Get connections
        connections = {}
        
        for connection in reader.connections:
            topic = connection.topic
            
            # Filter topics if specified
            if topics_to_include and topic not in topics_to_include:
                continue
                
            print(f"Adding connection: {topic} ({connection.msgtype})")
            connections[connection.id] = writer.add_connection(
                topic,
                connection.msgtype,
                latching=False,
            )
        
        # Copy messages
        msg_count = 0
        error_count = 0
        
        for connection, timestamp, rawdata in reader.messages():
            if connection.id not in connections:
                continue
            
            try:
                writer.write(connections[connection.id], timestamp, rawdata)
                msg_count += 1
                if msg_count % 10000 == 0:
                    print(f"Processed {msg_count} messages...")
            except Exception as e:
                error_count += 1
                if error_count < 10:
                    print(f"Error writing message on {connection.topic}: {e}")
                elif error_count == 10:
                    print("Further errors suppressed...")
        
        print(f"\nConversion complete!")
        print(f"Total messages: {msg_count}")
        print(f"Errors: {error_count}")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 3:
        print("Usage: python convert_bag_custom.py <input_ros2_bag> <output_ros1_bag> [topic1 topic2 ...]")
        sys.exit(1)
    
    input_bag = sys.argv[1]
    output_bag = sys.argv[2]
    topics = sys.argv[3:] if len(sys.argv) > 3 else None
    
    convert_bag(input_bag, output_bag, topics)
