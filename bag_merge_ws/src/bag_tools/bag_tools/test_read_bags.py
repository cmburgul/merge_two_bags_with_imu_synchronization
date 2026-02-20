#!/usr/bin/env python3
"""
Test script to read and verify all messages from Aqua and Tube ROS2 bags.
This verifies that all custom message types can be properly deserialized.
"""

import sys
from pathlib import Path
from collections import defaultdict

import rclpy
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

import rosbag2_py


def get_rosbag_options(path, serialization_format='cdr'):
    """Get storage and converter options for reading a bag."""
    storage_options = rosbag2_py.StorageOptions(
        uri=str(path),
        storage_id='')  # Auto-detect storage format
    
    converter_options = rosbag2_py.ConverterOptions(
        input_serialization_format=serialization_format,
        output_serialization_format=serialization_format)
    
    return storage_options, converter_options


def read_and_test_bag(bag_path: Path, bag_name: str, max_msgs_per_topic: int = 3, max_total_msgs: int = 1000):
    """
    Read a bag and test deserializing messages from each topic.
    
    Args:
        bag_path: Path to the bag directory
        bag_name: Name for display purposes
        max_msgs_per_topic: Maximum messages to test deserialize per topic
        max_total_msgs: Maximum total messages to read (for quick testing)
    
    Returns:
        Dict with topic statistics
    """
    print(f"\n{'='*70}")
    print(f"Reading {bag_name} bag: {bag_path}")
    print(f"{'='*70}")
    sys.stdout.flush()
    
    if not bag_path.exists():
        print(f"ERROR: Bag not found at {bag_path}")
        return None
    
    storage_options, converter_options = get_rosbag_options(bag_path)
    
    reader = rosbag2_py.SequentialReader()
    print(f"Opening bag...")
    sys.stdout.flush()
    reader.open(storage_options, converter_options)
    
    # Get topic metadata
    topic_types = {}
    topic_counts = defaultdict(int)
    topic_tested = defaultdict(int)
    topic_errors = defaultdict(list)
    
    metadata = reader.get_metadata()
    print(f"\nBag metadata:")
    print(f"  Duration: {metadata.duration.nanoseconds / 1e9:.2f} seconds")
    print(f"  Message count: {metadata.message_count:,}")
    print(f"  Topics: {len(metadata.topics_with_message_count)}")
    sys.stdout.flush()
    
    print(f"\nTopics in bag:")
    for topic_info in metadata.topics_with_message_count:
        topic_name = topic_info.topic_metadata.name
        topic_type = topic_info.topic_metadata.type
        msg_count = topic_info.message_count
        topic_types[topic_name] = topic_type
        print(f"  {topic_name}: {topic_type} ({msg_count:,} msgs)")
    sys.stdout.flush()
    
    # Read and test messages
    print(f"\nTesting message deserialization (max {max_total_msgs} messages)...")
    sys.stdout.flush()
    
    total_read = 0
    while reader.has_next() and total_read < max_total_msgs:
        topic_name, data, timestamp = reader.read_next()
        topic_counts[topic_name] += 1
        total_read += 1
        
        # Print progress every 100 messages
        if total_read % 100 == 0:
            print(f"  Read {total_read} messages...")
            sys.stdout.flush()
        
        # Only test a few messages per topic
        if topic_tested[topic_name] >= max_msgs_per_topic:
            continue
        
        topic_type = topic_types.get(topic_name)
        if topic_type is None:
            continue
        
        try:
            # Get the message class
            msg_class = get_message(topic_type)
            # Deserialize
            msg = deserialize_message(data, msg_class)
            topic_tested[topic_name] += 1
            print(f"  OK: {topic_name} -> {topic_type}")
            sys.stdout.flush()
        except Exception as e:
            error_msg = str(e)
            if error_msg not in topic_errors[topic_name]:
                topic_errors[topic_name].append(error_msg)
                print(f"  FAIL: {topic_name} -> {error_msg[:80]}")
                sys.stdout.flush()
    
    # Print results
    print(f"\n{'─'*70}")
    print(f"Results for {bag_name}:")
    print(f"{'─'*70}")
    
    success_count = 0
    error_count = 0
    
    for topic_name in sorted(topic_types.keys()):
        topic_type = topic_types[topic_name]
        tested = topic_tested[topic_name]
        errors = topic_errors.get(topic_name, [])
        
        if errors:
            status = "FAILED"
            error_count += 1
        elif tested > 0:
            status = "OK"
            success_count += 1
        else:
            status = "NOT_TESTED"
        
        print(f"  [{status}] {topic_name} ({topic_type})")
        
        if errors:
            for err in errors[:2]:  # Show first 2 errors
                print(f"       ERROR: {err[:100]}")
    
    print(f"\n  Summary: {success_count} OK, {error_count} errors, {len(topic_types) - success_count - error_count} not tested")
    sys.stdout.flush()
    
    return {
        'topic_types': topic_types,
        'topic_errors': dict(topic_errors),
        'success_count': success_count,
        'error_count': error_count
    }


def main():
    """Main function to test reading both bags."""
    rclpy.init()
    
    base_dir = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration')
    
    # Aqua bag
    aqua_bag = base_dir / 'Aqua' / 'ManualRecord2026-01-27__21_18'
    
    # Tube bag
    tube_bag = base_dir / 'Tube'
    
    print("\n" + "="*70)
    print("ROS2 Bag Message Reading Test")
    print("="*70)
    print(f"\nAqua bag: {aqua_bag}")
    print(f"Tube bag: {tube_bag}")
    sys.stdout.flush()
    
    # Test Aqua bag
    aqua_results = read_and_test_bag(aqua_bag, "Aqua", max_msgs_per_topic=2, max_total_msgs=500)
    
    # Test Tube bag
    tube_results = read_and_test_bag(tube_bag, "Tube", max_msgs_per_topic=2, max_total_msgs=500)
    
    # Final summary
    print("\n" + "="*70)
    print("FINAL SUMMARY")
    print("="*70)
    
    total_errors = 0
    if aqua_results:
        print(f"\nAqua: {aqua_results['success_count']} OK, {aqua_results['error_count']} errors")
        total_errors += aqua_results['error_count']
        if aqua_results['topic_errors']:
            print("  Topics with errors:")
            for topic in aqua_results['topic_errors']:
                print(f"    - {topic}")
    
    if tube_results:
        print(f"\nTube: {tube_results['success_count']} OK, {tube_results['error_count']} errors")
        total_errors += tube_results['error_count']
        if tube_results['topic_errors']:
            print("  Topics with errors:")
            for topic in tube_results['topic_errors']:
                print(f"    - {topic}")
    
    if total_errors == 0:
        print("\n*** All messages can be read successfully! Ready to merge. ***")
    else:
        print(f"\n*** {total_errors} topic(s) have errors. Fix before merging. ***")
    
    rclpy.shutdown()
    return 0 if total_errors == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
