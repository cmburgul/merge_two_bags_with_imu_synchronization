#!/usr/bin/env python3
"""
Filter a ROS2 bag to include only specified topics.

Streams messages one at a time to keep memory usage constant,
regardless of bag size.

Usage:
  ros2 run bag_tools filter_bag \
      -i /path/to/input_bag \
      -o /path/to/output_bag \
      --topics /topic1 /topic2 /topic3
"""

import sys
import argparse
from pathlib import Path

import rclpy
import rosbag2_py


def filter_bag(input_path: Path, output_path: Path, include_topics: list):
    """
    Stream-filter a ROS2 bag, writing only messages from include_topics.
    """
    print(f"\n{'='*70}")
    print("ROS2 Bag Topic Filter  (streaming — constant memory)")
    print(f"{'='*70}")
    print(f"\n  Input:  {input_path}")
    print(f"  Output: {output_path}")
    print(f"  Topics to keep ({len(include_topics)}):")
    for t in include_topics:
        print(f"    - {t}")
    sys.stdout.flush()

    # ── Open input bag ────────────────────────────────────────────────
    in_storage = rosbag2_py.StorageOptions(uri=str(input_path), storage_id='')
    in_converter = rosbag2_py.ConverterOptions(
        input_serialization_format='cdr',
        output_serialization_format='cdr')

    reader = rosbag2_py.SequentialReader()
    reader.open(in_storage, in_converter)

    metadata = reader.get_metadata()
    all_topics = {
        tm.topic_metadata.name: tm
        for tm in metadata.topics_with_message_count
    }

    print(f"\n  Input bag has {len(all_topics)} topics, "
          f"{metadata.message_count:,} total messages")

    # Validate requested topics exist
    topics_set = set(include_topics)
    missing = topics_set - set(all_topics.keys())
    if missing:
        print(f"\n  WARNING: These requested topics are not in the bag:")
        for t in sorted(missing):
            print(f"    - {t}")
        topics_set -= missing

    if not topics_set:
        print(f"\n  ERROR: None of the requested topics exist in the bag.")
        return None

    matched = topics_set & set(all_topics.keys())
    expected_msgs = sum(
        all_topics[t].topic_metadata
        and all_topics[t].message_count
        for t in matched
    )
    print(f"\n  Matched {len(matched)} topics, ~{expected_msgs:,} messages expected")
    sys.stdout.flush()

    # ── Resolve output path ───────────────────────────────────────────
    final_output = output_path
    counter = 1
    while final_output.exists():
        final_output = Path(str(output_path) + f"_{counter}")
        counter += 1

    if final_output != output_path:
        print(f"\n  Output exists, using: {final_output.name}")

    # ── Open output bag ───────────────────────────────────────────────
    out_storage = rosbag2_py.StorageOptions(
        uri=str(final_output), storage_id='sqlite3')
    out_converter = rosbag2_py.ConverterOptions(
        input_serialization_format='cdr',
        output_serialization_format='cdr')

    writer = rosbag2_py.SequentialWriter()
    writer.open(out_storage, out_converter)

    # Create only the topics we want
    topic_id = 0
    for topic_name in sorted(matched):
        tm = all_topics[topic_name].topic_metadata
        topic_metadata = rosbag2_py.TopicMetadata(
            id=topic_id,
            name=tm.name,
            type=tm.type,
            serialization_format='cdr',
            offered_qos_profiles=[],
            type_description_hash='')
        writer.create_topic(topic_metadata)
        topic_id += 1

    print(f"\n  Created {topic_id} topics in output bag")
    print(f"  Streaming messages...")
    sys.stdout.flush()

    # ── Stream filter ─────────────────────────────────────────────────
    written = 0
    skipped = 0
    errors = 0
    topic_counts = {t: 0 for t in matched}

    while reader.has_next():
        topic_name, data, timestamp = reader.read_next()

        if topic_name not in topics_set:
            skipped += 1
            continue

        try:
            writer.write(topic_name, data, timestamp)
            written += 1
            topic_counts[topic_name] += 1
        except Exception as e:
            errors += 1
            if errors <= 5:
                print(f"    Error writing {topic_name}: {e}")

        if written % 100000 == 0:
            print(f"    Written {written:,} / skipped {skipped:,}...")
            sys.stdout.flush()

    # ── Close ─────────────────────────────────────────────────────────
    print(f"\n  Closing writer...")
    sys.stdout.flush()
    del writer

    # ── Summary ───────────────────────────────────────────────────────
    total = written + skipped
    print(f"\n{'='*70}")
    print("Filter Complete!")
    print(f"{'='*70}")
    print(f"\n  Output bag: {final_output}")
    print(f"  Messages written: {written:,} / {total:,} "
          f"({written/total*100:.1f}% kept)" if total > 0 else "")
    if errors:
        print(f"  Write errors: {errors:,}")

    print(f"\n  Per-topic breakdown:")
    for topic_name in sorted(topic_counts.keys()):
        count = topic_counts[topic_name]
        print(f"    {topic_name:50s}  {count:>10,} msgs")

    return final_output


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Filter a ROS2 bag to include only specified topics.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Example:
  ros2 run bag_tools filter_bag \\
      -i /path/to/input_bag \\
      -o /path/to/output_bag \\
      --topics /tube1/flir_camera/image_raw/compressed \\
               /a6/imu/filtered_data \\
               /tube1/imu/data \\
               /a6/camera/left/image_raw/compressed \\
               /a6/camera/right/image_raw/compressed

Custom message packages (built in this workspace):
  aqua2_interfaces, flir_camera_msgs, inertiallabs_msgs, sensor_interfaces
""")

    parser.add_argument('-i', '--input', type=str, required=True,
                        help='Path to the input ROS2 bag directory')
    parser.add_argument('-o', '--output', type=str, required=True,
                        help='Path for the filtered output bag')
    parser.add_argument('--topics', type=str, nargs='+', required=True,
                        help='Topic names to include (space-separated)')

    # Strip ROS2 remapping arguments before parsing
    argv = sys.argv[1:]
    try:
        ros_args_idx = argv.index('--ros-args')
        argv = argv[:ros_args_idx]
    except ValueError:
        pass

    args = parser.parse_args(argv)

    input_bag = Path(args.input).resolve()
    output_bag = Path(args.output).resolve()

    rclpy.init()

    if not input_bag.exists():
        print(f"Error: Input bag not found at {input_bag}")
        rclpy.shutdown()
        return 1

    try:
        filter_bag(input_bag, output_bag, args.topics)
    except KeyboardInterrupt:
        print("\n\nFilter interrupted by user.")
        rclpy.shutdown()
        return 1
    except Exception as e:
        print(f"\n\nFilter failed with error: {e}")
        import traceback
        traceback.print_exc()
        rclpy.shutdown()
        return 1

    rclpy.shutdown()
    return 0


if __name__ == '__main__':
    sys.exit(main())
