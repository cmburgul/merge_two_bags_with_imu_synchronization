#!/usr/bin/env python3
"""
Test script to verify ALL topics can be deserialized, including those that appear later.
"""

import sys
from pathlib import Path

import rclpy
from rclpy.serialization import deserialize_message
from rosidl_runtime_py.utilities import get_message

import rosbag2_py


def test_all_topics(bag_path: Path, bag_name: str):
    """Read bag until at least one message from each topic is tested."""
    print(f"\n{'='*70}")
    print(f"Testing ALL topics in {bag_name} bag")
    print(f"{'='*70}")
    print(f"Path: {bag_path}")
    sys.stdout.flush()
    
    storage_options = rosbag2_py.StorageOptions(uri=str(bag_path), storage_id='')
    converter_options = rosbag2_py.ConverterOptions(
        input_serialization_format='cdr', output_serialization_format='cdr')
    
    reader = rosbag2_py.SequentialReader()
    reader.open(storage_options, converter_options)
    
    # Get all topics
    metadata = reader.get_metadata()
    topic_types = {}
    topic_msg_counts = {}
    
    print(f"\nTopics to test:")
    for topic_info in metadata.topics_with_message_count:
        topic_name = topic_info.topic_metadata.name
        topic_type = topic_info.topic_metadata.type
        msg_count = topic_info.message_count
        topic_types[topic_name] = topic_type
        topic_msg_counts[topic_name] = msg_count
        print(f"  {topic_name}: {topic_type} ({msg_count:,} msgs)")
    sys.stdout.flush()
    
    # Track which topics have been tested
    tested_topics = set()
    failed_topics = {}
    topics_to_test = {t for t, c in topic_msg_counts.items() if c > 0}
    
    print(f"\nReading messages until all {len(topics_to_test)} topics with data are tested...")
    sys.stdout.flush()
    
    msg_count = 0
    while reader.has_next() and tested_topics != topics_to_test:
        topic_name, data, timestamp = reader.read_next()
        msg_count += 1
        
        if topic_name in tested_topics:
            continue
        
        topic_type = topic_types.get(topic_name)
        if topic_type is None:
            continue
        
        try:
            msg_class = get_message(topic_type)
            msg = deserialize_message(data, msg_class)
            tested_topics.add(topic_name)
            print(f"  OK: {topic_name} -> {topic_type}")
            sys.stdout.flush()
        except Exception as e:
            failed_topics[topic_name] = str(e)
            tested_topics.add(topic_name)  # Don't retry
            print(f"  FAIL: {topic_name} -> {str(e)[:60]}")
            sys.stdout.flush()
    
    # Summary
    print(f"\n{'─'*70}")
    print(f"Results for {bag_name}:")
    print(f"{'─'*70}")
    print(f"  Messages read: {msg_count:,}")
    print(f"  Topics tested: {len(tested_topics)}")
    print(f"  Topics OK: {len(tested_topics) - len(failed_topics)}")
    print(f"  Topics FAILED: {len(failed_topics)}")
    
    if failed_topics:
        print(f"\n  Failed topics:")
        for topic, error in failed_topics.items():
            print(f"    {topic}: {error[:80]}")
    
    # Topics with 0 messages
    empty_topics = [t for t, c in topic_msg_counts.items() if c == 0]
    if empty_topics:
        print(f"\n  Topics with 0 messages (skipped):")
        for topic in empty_topics:
            print(f"    {topic}")
    
    return len(failed_topics) == 0


def main():
    rclpy.init()
    
    base_dir = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration')
    aqua_bag = base_dir / 'Aqua' / 'ManualRecord2026-01-27__21_18'
    tube_bag = base_dir / 'Tube'
    
    print("\n" + "="*70)
    print("Testing ALL Topics from Both Bags")
    print("="*70)
    
    aqua_ok = test_all_topics(aqua_bag, "Aqua")
    tube_ok = test_all_topics(tube_bag, "Tube")
    
    print("\n" + "="*70)
    print("FINAL RESULT")
    print("="*70)
    
    if aqua_ok and tube_ok:
        print("\n*** ALL TOPICS CAN BE READ! Ready to merge. ***")
    else:
        print("\n*** SOME TOPICS FAILED! Check errors above. ***")
    
    rclpy.shutdown()
    return 0 if (aqua_ok and tube_ok) else 1


if __name__ == '__main__':
    sys.exit(main())
