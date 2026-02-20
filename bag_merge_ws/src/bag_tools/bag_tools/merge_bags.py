#!/usr/bin/env python3
"""
Merge Aqua and Tube ROS2 bags with timestamp synchronization.

Uses a streaming two-pointer merge so that only two messages are in memory
at any time — no matter how large the bags are.

Uses the Aqua bag's time window and applies a computed offset to Tube timestamps.
"""

import sys
import csv
import yaml
import argparse
from pathlib import Path

import rclpy
import rosbag2_py


def load_time_offset(csv_path: Path) -> dict:
    """
    Load the timestamp offset from a CSV file produced by sync_imu_gyro.py.

    Returns a dict with keys:
        offset_sec   (int)  - seconds component of offset
        offset_nsec  (int)  - nanoseconds component of offset
        leading_bag  (str)  - which bag's clock is ahead ('Tube' or 'Aqua')
        lagging_bag  (str)  - which bag's clock is behind
        relationship (str)  - human-readable description
    """
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Time offset CSV not found: {csv_path}\n"
            f"Run sync_imu_gyro.py first to generate it."
        )

    with open(csv_path, 'r') as f:
        reader = csv.DictReader(f)
        row = next(reader)

    offset_sec = int(row['offset_sec'])
    offset_nsec = int(row['offset_nsec'])
    leading_bag = row['leading_bag']
    lagging_bag = row['lagging_bag']
    relationship = row['relationship']
    offset_total_sec = float(row['offset_total_sec'])
    best_corr = float(row['best_correlation'])

    print(f"  Loaded time offset from: {csv_path}")
    print(f"    {relationship}")
    print(f"    leading bag (clock ahead) = {leading_bag}")
    print(f"    lagging bag (clock behind) = {lagging_bag}")
    print(f"    offset_sec  = {offset_sec}")
    print(f"    offset_nsec = {offset_nsec}")
    print(f"    total       = {offset_total_sec:+.9f} s")
    print(f"    best correlation = {best_corr:.6f}")

    return {
        'offset_sec': offset_sec,
        'offset_nsec': offset_nsec,
        'leading_bag': leading_bag,
        'lagging_bag': lagging_bag,
        'relationship': relationship,
    }


def read_bag_metadata(bag_path: Path):
    """Read start time and duration from bag's metadata.yaml file."""
    metadata_file = bag_path / 'metadata.yaml'
    if not metadata_file.exists():
        raise FileNotFoundError(f"metadata.yaml not found in {bag_path}")

    with open(metadata_file, 'r') as f:
        metadata = yaml.safe_load(f)

    bag_info = metadata['rosbag2_bagfile_information']
    start_ns = bag_info['starting_time']['nanoseconds_since_epoch']
    duration_ns = bag_info['duration']['nanoseconds']
    message_count = bag_info['message_count']

    return start_ns, duration_ns, message_count


def timestamp_to_ns(sec, nsec):
    """Convert sec + nsec to nanoseconds."""
    return sec * 1_000_000_000 + nsec


def ns_to_timestamp(ns):
    """Convert nanoseconds to (sec, nsec)."""
    sec = ns // 1_000_000_000
    nsec = ns % 1_000_000_000
    return sec, nsec


def get_rosbag_options(path, storage_id=''):
    """Get storage and converter options."""
    storage_options = rosbag2_py.StorageOptions(
        uri=str(path),
        storage_id=storage_id)

    converter_options = rosbag2_py.ConverterOptions(
        input_serialization_format='cdr',
        output_serialization_format='cdr')

    return storage_options, converter_options


def merge_bags(aqua_bag_path: Path, tube_bag_path: Path, output_bag_path: Path,
               offset_csv_path: Path = None):
    """
    Merge Aqua and Tube bags with timestamp synchronization.

    Uses a streaming two-pointer merge: reads one message from each bag at a
    time, writes the earlier one, and advances that reader. Memory usage is
    constant regardless of bag size.
    """
    print(f"\n{'='*70}")
    print(f"Merging ROS2 Bags with Timestamp Synchronization")
    print(f"  (streaming mode — constant memory usage)")
    print(f"{'='*70}")
    print(f"\nAqua bag: {aqua_bag_path}")
    print(f"Tube bag: {tube_bag_path}")
    print(f"Output:   {output_bag_path}")

    # ── Load time offset ──────────────────────────────────────────────
    print(f"\nLoading timestamp offset...")
    offset_info = load_time_offset(offset_csv_path)
    OFFSET_SEC = offset_info['offset_sec']
    OFFSET_NSEC = offset_info['offset_nsec']
    leading_bag = offset_info['leading_bag']
    lagging_bag = offset_info['lagging_bag']

    offset_ns = timestamp_to_ns(OFFSET_SEC, OFFSET_NSEC)
    offset_total = OFFSET_SEC + OFFSET_NSEC / 1e9
    print(f"\nTimestamp correction:")
    print(f"  {offset_info['relationship']}")
    print(f"  Action: subtract {offset_total:+.6f} s from {leading_bag} timestamps")
    print(f"          to align with {lagging_bag}")
    sys.stdout.flush()

    # ── Phase 1: Read metadata and determine time windows ─────────────
    print(f"\n{'─'*70}")
    print("Phase 1: Reading metadata and determining time windows...")
    print(f"{'─'*70}")

    aqua_start_ns, aqua_duration_ns, aqua_msg_count = read_bag_metadata(aqua_bag_path)
    aqua_end_ns = aqua_start_ns + aqua_duration_ns

    aqua_start_sec, aqua_start_nsec = ns_to_timestamp(aqua_start_ns)
    aqua_end_sec, aqua_end_nsec = ns_to_timestamp(aqua_end_ns)

    print(f"\n  Aqua time range:")
    print(f"    Start: {aqua_start_sec}.{aqua_start_nsec:09d}")
    print(f"    End:   {aqua_end_sec}.{aqua_end_nsec:09d}")
    print(f"    Duration: {aqua_duration_ns / 1e9:.2f} seconds")
    print(f"    Messages: {aqua_msg_count:,}")

    tube_start_ns = aqua_start_ns + offset_ns
    tube_end_ns = aqua_end_ns + offset_ns

    tube_start_sec, tube_start_nsec = ns_to_timestamp(tube_start_ns)
    tube_end_sec, tube_end_nsec = ns_to_timestamp(tube_end_ns)

    print(f"\n  Tube time window to extract (before offset):")
    print(f"    Start: {tube_start_sec}.{tube_start_nsec:09d}")
    print(f"    End:   {tube_end_sec}.{tube_end_nsec:09d}")
    sys.stdout.flush()

    # ── Phase 2: Collect topic metadata from both bags ────────────────
    print(f"\n{'─'*70}")
    print("Phase 2: Collecting topic metadata...")
    print(f"{'─'*70}")

    topic_info = {}

    storage_options, converter_options = get_rosbag_options(aqua_bag_path)
    aqua_reader = rosbag2_py.SequentialReader()
    aqua_reader.open(storage_options, converter_options)

    metadata = aqua_reader.get_metadata()
    for topic_meta in metadata.topics_with_message_count:
        topic_name = topic_meta.topic_metadata.name
        topic_info[topic_name] = {
            'type': topic_meta.topic_metadata.type,
            'serialization_format': topic_meta.topic_metadata.serialization_format,
            'offered_qos_profiles': topic_meta.topic_metadata.offered_qos_profiles,
        }

    storage_options, converter_options = get_rosbag_options(tube_bag_path)
    tube_reader = rosbag2_py.SequentialReader()
    tube_reader.open(storage_options, converter_options)

    metadata = tube_reader.get_metadata()
    for topic_meta in metadata.topics_with_message_count:
        topic_name = topic_meta.topic_metadata.name
        if topic_name not in topic_info:
            topic_info[topic_name] = {
                'type': topic_meta.topic_metadata.type,
                'serialization_format': topic_meta.topic_metadata.serialization_format,
                'offered_qos_profiles': topic_meta.topic_metadata.offered_qos_profiles,
            }

    print(f"  Found {len(topic_info)} unique topics across both bags")
    sys.stdout.flush()

    # ── Phase 3: Open writer and create topics ────────────────────────
    print(f"\n{'─'*70}")
    print("Phase 3: Creating output bag...")
    print(f"{'─'*70}")

    final_output = output_bag_path
    counter = 1
    while final_output.exists():
        final_output = Path(str(output_bag_path) + f"_{counter}")
        counter += 1

    if final_output != output_bag_path:
        print(f"\n  Output exists, using: {final_output.name}")

    print(f"\n  Creating bag at: {final_output}")
    sys.stdout.flush()

    out_storage = rosbag2_py.StorageOptions(
        uri=str(final_output),
        storage_id='sqlite3')
    out_converter = rosbag2_py.ConverterOptions(
        input_serialization_format='cdr',
        output_serialization_format='cdr')

    writer = rosbag2_py.SequentialWriter()
    writer.open(out_storage, out_converter)

    topic_id = 0
    for topic_name, info in topic_info.items():
        topic_metadata = rosbag2_py.TopicMetadata(
            id=topic_id,
            name=topic_name,
            type=info['type'],
            serialization_format='cdr',
            offered_qos_profiles=[],
            type_description_hash='')
        writer.create_topic(topic_metadata)
        topic_id += 1

    print(f"  Created {len(topic_info)} topics")
    sys.stdout.flush()

    # ── Phase 4: Streaming two-pointer merge ──────────────────────────
    print(f"\n{'─'*70}")
    print("Phase 4: Streaming merge (constant memory)...")
    print(f"{'─'*70}")
    sys.stdout.flush()

    # Helper: advance Tube reader to next valid message (within time window,
    # with offset applied). Returns (adjusted_ts, topic, data) or None.
    def next_tube_msg():
        while tube_reader.has_next():
            topic_name, data, timestamp = tube_reader.read_next()
            if timestamp < tube_start_ns:
                continue
            if timestamp > tube_end_ns:
                return None
            adjusted_ts = timestamp - offset_ns
            return (adjusted_ts, topic_name, data)
        return None

    # Helper: advance Aqua reader. Returns (ts, topic, data) or None.
    def next_aqua_msg():
        if aqua_reader.has_next():
            topic_name, data, timestamp = aqua_reader.read_next()
            return (timestamp, topic_name, data)
        return None

    # Read first message from each
    aqua_msg = next_aqua_msg()
    tube_msg = next_tube_msg()

    aqua_count = 0
    tube_count = 0
    written = 0
    errors = 0
    first_ts = None
    last_ts = None

    while aqua_msg is not None or tube_msg is not None:
        # Pick the message with the earlier timestamp
        if aqua_msg is not None and (tube_msg is None or aqua_msg[0] <= tube_msg[0]):
            ts, topic, data = aqua_msg
            try:
                writer.write(topic, data, int(ts))
                written += 1
                aqua_count += 1
            except Exception as e:
                errors += 1
                if errors <= 5:
                    print(f"    Error writing Aqua message to {topic}: {e}")
            aqua_msg = next_aqua_msg()
        else:
            ts, topic, data = tube_msg
            try:
                writer.write(topic, data, int(ts))
                written += 1
                tube_count += 1
            except Exception as e:
                errors += 1
                if errors <= 5:
                    print(f"    Error writing Tube message to {topic}: {e}")
            tube_msg = next_tube_msg()

        if first_ts is None:
            first_ts = ts
        last_ts = ts

        if written % 100000 == 0:
            print(f"    Written {written:,} messages "
                  f"(Aqua: {aqua_count:,}, Tube: {tube_count:,})...")
            sys.stdout.flush()

    # ── Close writer ──────────────────────────────────────────────────
    print(f"\n  Closing writer...")
    sys.stdout.flush()
    del writer

    duration = (last_ts - first_ts) / 1e9 if (first_ts and last_ts) else 0.0

    # ── Summary ───────────────────────────────────────────────────────
    print(f"\n{'='*70}")
    print("Merge Complete!")
    print(f"{'='*70}")
    print(f"\nOutput bag: {final_output}")
    print(f"  Total messages written: {written:,}")
    if errors:
        print(f"  Write errors: {errors:,}")
    print(f"  Total topics: {len(topic_info)}")
    print(f"  Duration: {duration:.2f} seconds ({duration/60:.2f} minutes)")

    print(f"\n  Messages by source:")
    if written > 0:
        print(f"    Aqua: {aqua_count:,} ({aqua_count/written*100:.1f}%)")
        print(f"    Tube: {tube_count:,} ({tube_count/written*100:.1f}%)")
    else:
        print(f"    Aqua: 0")
        print(f"    Tube: 0")

    return final_output


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Merge Aqua and Tube ROS2 bags with timestamp synchronization.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Typical usage — provide bag paths and time offset CSV:
  ros2 run bag_tools merge_bags \\
      --aqua /path/to/Aqua/ManualRecord2026-01-28__15_23 \\
      --tube /path/to/Tube/tube1_2026_01_28-10_22_37 \\
      --output /path/to/synchronized_merge_bag \\
      --offset-csv /path/to/imu_data_csv/time_offset.csv

Custom message packages (built in this workspace):
  aqua2_interfaces, flir_camera_msgs, inertiallabs_msgs, sensor_interfaces
""")

    parser.add_argument('--aqua', type=str, required=True,
                        help='Path to the Aqua ROS2 bag directory')
    parser.add_argument('--tube', type=str, required=True,
                        help='Path to the Tube ROS2 bag directory')
    parser.add_argument('--output', type=str, required=True,
                        help='Path for the output merged bag')
    parser.add_argument('--offset-csv', type=str, required=True,
                        help='Path to time_offset.csv produced by sync_imu_gyro.py')

    # Strip ROS2 remapping arguments (e.g. --ros-args ...) before parsing
    argv = sys.argv[1:]
    try:
        ros_args_idx = argv.index('--ros-args')
        argv = argv[:ros_args_idx]
    except ValueError:
        pass

    args = parser.parse_args(argv)

    aqua_bag = Path(args.aqua).resolve()
    tube_bag = Path(args.tube).resolve()
    output_bag = Path(args.output).resolve()
    offset_csv = Path(args.offset_csv).resolve()

    rclpy.init()

    if not aqua_bag.exists():
        print(f"Error: Aqua bag not found at {aqua_bag}")
        rclpy.shutdown()
        return 1

    if not tube_bag.exists():
        print(f"Error: Tube bag not found at {tube_bag}")
        rclpy.shutdown()
        return 1

    if not offset_csv.exists():
        print(f"Error: Time offset CSV not found at {offset_csv}")
        print(f"  Run sync_imu_gyro.py first to generate it.")
        rclpy.shutdown()
        return 1

    try:
        merge_bags(aqua_bag, tube_bag, output_bag, offset_csv)
    except KeyboardInterrupt:
        print("\n\nMerge interrupted by user.")
        rclpy.shutdown()
        return 1
    except Exception as e:
        print(f"\n\nMerge failed with error: {e}")
        import traceback
        traceback.print_exc()
        rclpy.shutdown()
        return 1

    rclpy.shutdown()
    return 0


if __name__ == '__main__':
    sys.exit(main())
