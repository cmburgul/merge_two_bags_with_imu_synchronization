#!/usr/bin/env python3
"""
Extract IMU data from the synchronized merged bag to separate CSV files.

Uses direct SQLite3 access to read the .db3 file, bypassing rosbags library
hash validation issues with geometry_msgs/msg/PoseWithCovarianceStamped.

The synchronized bag already has the time offset applied (3.856249770 s
subtracted from Tube timestamps), so no additional offset is needed here.

Tube gyroscope is converted from deg/s to rad/s during extraction.
"""

from pathlib import Path
from rosbags.typesys import Stores, get_typestore
import sqlite3
import csv
import math

typestore = get_typestore(Stores.ROS2_HUMBLE)


def extract_imu_from_db3(db3_path, output_dir, convert_tube_gyro=True):
    """
    Extract IMU data from a .db3 SQLite3 file to separate CSV files.

    Args:
        db3_path: Path to the .db3 database file
        output_dir: Output directory for CSV files
        convert_tube_gyro: If True, convert Tube gyro from deg/s to rad/s
    """
    print(f"\n  DB3 file: {db3_path.name}")
    if convert_tube_gyro:
        print(f"  Converting Tube gyroscope: deg/s -> rad/s")

    conn = sqlite3.connect(str(db3_path))
    cursor = conn.cursor()

    # Find topic IDs for IMU topics
    cursor.execute("SELECT id, name, type FROM topics")
    topics = cursor.fetchall()

    aqua_topic_id = None
    tube_topic_id = None

    for tid, name, ttype in topics:
        if name == '/a6/imu/filtered_data':
            aqua_topic_id = tid
            print(f"    Topic id={tid}: {name} ({ttype})")
        elif name == '/tube1/imu/data':
            tube_topic_id = tid
            print(f"    Topic id={tid}: {name} ({ttype})")

    if aqua_topic_id is None:
        print("  ✗ /a6/imu/filtered_data topic not found!")
        conn.close()
        return 0, 0
    if tube_topic_id is None:
        print("  ✗ /tube1/imu/data topic not found!")
        conn.close()
        return 0, 0

    # Prepare output CSV files
    aqua_csv = output_dir / 'a6_imu_filtered_data.csv'
    tube_csv = output_dir / 'tube1_imu_data.csv'

    header = [
        'timestamp_sec', 'timestamp_nsec',
        'gyro_x', 'gyro_y', 'gyro_z',
        'accel_x', 'accel_y', 'accel_z'
    ]

    aqua_file = open(aqua_csv, 'w', newline='')
    tube_file = open(tube_csv, 'w', newline='')
    aqua_writer = csv.writer(aqua_file)
    tube_writer = csv.writer(tube_file)
    aqua_writer.writerow(header)
    tube_writer.writerow(header)

    aqua_count = 0
    tube_count = 0

    # Query all IMU messages ordered by timestamp
    print("\n  Processing messages...")
    cursor.execute(
        "SELECT topic_id, timestamp, data FROM messages "
        "WHERE topic_id IN (?, ?) ORDER BY timestamp",
        (aqua_topic_id, tube_topic_id)
    )

    imu_msgtype = 'sensor_msgs/msg/Imu'

    for topic_id, timestamp, rawdata in cursor:
        try:
            msg = typestore.deserialize_cdr(rawdata, imu_msgtype)
        except Exception as e:
            continue

        timestamp_sec = timestamp // 1_000_000_000
        timestamp_nsec = timestamp % 1_000_000_000

        gyro_x = msg.angular_velocity.x
        gyro_y = msg.angular_velocity.y
        gyro_z = msg.angular_velocity.z
        accel_x = msg.linear_acceleration.x
        accel_y = msg.linear_acceleration.y
        accel_z = msg.linear_acceleration.z

        if topic_id == aqua_topic_id:
            aqua_writer.writerow([
                timestamp_sec, timestamp_nsec,
                gyro_x, gyro_y, gyro_z,
                accel_x, accel_y, accel_z
            ])
            aqua_count += 1
            if aqua_count % 10000 == 0:
                print(f"    Aqua: {aqua_count:,} messages")

        elif topic_id == tube_topic_id:
            # Convert Tube gyro from deg/s to rad/s
            if convert_tube_gyro:
                gyro_x = gyro_x * math.pi / 180.0
                gyro_y = gyro_y * math.pi / 180.0
                gyro_z = gyro_z * math.pi / 180.0

            tube_writer.writerow([
                timestamp_sec, timestamp_nsec,
                gyro_x, gyro_y, gyro_z,
                accel_x, accel_y, accel_z
            ])
            tube_count += 1
            if tube_count % 10000 == 0:
                print(f"    Tube: {tube_count:,} messages")

    aqua_file.close()
    tube_file.close()
    conn.close()

    print(f"\n  ✓ Aqua: {aqua_count:,} messages -> {aqua_csv.name}")
    print(f"  ✓ Tube: {tube_count:,} messages -> {tube_csv.name}")

    return aqua_count, tube_count


def main():
    # Synchronized bag path (one level up from merge_bags)
    bag_dir = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/synchronized_merge_bag_21_18')
    db3_file = bag_dir / 'synchronized_merge_bag_21_18_0.db3'

    output_dir = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/merge_files') / 'sync_data_csv'
    output_dir.mkdir(exist_ok=True)

    print("=" * 70)
    print("Extract IMU Data from Synchronized Bag (SQLite3)")
    print("=" * 70)

    if not db3_file.exists():
        print(f"\n✗ DB3 file not found: {db3_file}")
        print("\nMake sure apply_time_offset.py has been run first.")
        return

    aqua_count, tube_count = extract_imu_from_db3(db3_file, output_dir, convert_tube_gyro=True)

    # Summary
    print("\n" + "=" * 70)
    print("Extraction Complete")
    print("=" * 70)
    print(f"\n  Aqua IMU:  {aqua_count:,} messages -> sync_data_csv/a6_imu_filtered_data.csv")
    print(f"  Tube IMU:  {tube_count:,} messages -> sync_data_csv/tube1_imu_data.csv")
    if convert_tube_gyro := True:
        print(f"  Tube gyro converted from deg/s to rad/s")
    print(f"\n  Output: {output_dir}")
    print(f"\n  Note: Timestamps are already synchronized")
    print(f"        (offset applied by apply_time_offset.py)")
    print(f"\n  Next step: python3 plot_sync_gyro.py")


if __name__ == '__main__':
    main()
