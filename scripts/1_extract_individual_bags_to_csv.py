#!/usr/bin/env python3
"""
Extract IMU data from individual Aqua and Tube ROS2 bags to CSV files.
"""

from pathlib import Path
from rosbags.rosbag2 import Reader
from rosbags.typesys import Stores, get_typestore
import csv
import math
import sqlite3
import os
import shutil
import tempfile
from mcap.reader import make_reader

typestore = get_typestore(Stores.ROS2_HUMBLE)


def extract_imu_from_bag(bag_path, topic_name, output_csv, convert_gyro_to_rad=False):
    """
    Extract IMU data from a single ROS2 bag to CSV.
    
    Args:
        bag_path: Path to the ROS2 bag directory
        topic_name: IMU topic to extract
        output_csv: Output CSV file path
        convert_gyro_to_rad: If True, convert gyroscope from deg/s to rad/s
    """
    print(f"\nExtracting from: {bag_path}")
    print(f"  Topic: {topic_name}")
    if convert_gyro_to_rad:
        print(f"  Converting gyroscope from deg/s to rad/s")
    
    with open(output_csv, 'w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        
        # Write header
        writer.writerow([
            'timestamp_sec',
            'timestamp_nsec',
            'gyro_x',
            'gyro_y',
            'gyro_z',
            'accel_x',
            'accel_y',
            'accel_z'
        ])
        
        message_count = 0
        
        try:
            with Reader(bag_path) as reader:
                for connection, timestamp, rawdata in reader.messages():
                    if connection.topic == topic_name:
                        try:
                            msg = typestore.deserialize_cdr(rawdata, connection.msgtype)
                            
                            # Convert timestamp from nanoseconds to sec + nsec
                            timestamp_sec = timestamp // 1_000_000_000
                            timestamp_nsec = timestamp % 1_000_000_000
                            
                            # Extract gyroscope data (angular velocity)
                            gyro_x = msg.angular_velocity.x
                            gyro_y = msg.angular_velocity.y
                            gyro_z = msg.angular_velocity.z
                            
                            # Convert from deg/s to rad/s if needed
                            if convert_gyro_to_rad:
                                gyro_x = gyro_x * math.pi / 180.0
                                gyro_y = gyro_y * math.pi / 180.0
                                gyro_z = gyro_z * math.pi / 180.0
                            
                            # Extract accelerometer data (linear acceleration)
                            accel_x = msg.linear_acceleration.x
                            accel_y = msg.linear_acceleration.y
                            accel_z = msg.linear_acceleration.z
                            
                            # Write row to CSV
                            writer.writerow([
                                timestamp_sec,
                                timestamp_nsec,
                                gyro_x,
                                gyro_y,
                                gyro_z,
                                accel_x,
                                accel_y,
                                accel_z
                            ])
                            
                            message_count += 1
                            
                            if message_count % 10000 == 0:
                                print(f"    Processed {message_count:,} messages...")
                                
                        except Exception as e:
                            if message_count == 0:
                                print(f"    Error deserializing IMU message: {e}")
                            continue
                            
        except Exception as e:
            print(f"    Error reading bag: {e}")
            return 0
    
    print(f"  ✓ Extracted {message_count:,} messages")
    print(f"  ✓ Saved to: {output_csv}")
    
    return message_count


def extract_imu_from_bag_sqlite(bag_path, topic_name, output_csv, convert_gyro_to_rad=False):
    """
    Extract IMU data from a ROS2 bag using direct SQLite3 access.
    
    This bypasses rosbags library issues with corrupted WAL/SHM files.
    Creates a temp directory with only the .db3 file (no WAL/SHM) and
    opens in read-only mode.
    
    Args:
        bag_path: Path to the ROS2 bag directory
        topic_name: IMU topic to extract
        output_csv: Output CSV file path
        convert_gyro_to_rad: If True, convert gyroscope from deg/s to rad/s
    """
    print(f"\nExtracting from: {bag_path} (SQLite3 direct access)")
    print(f"  Topic: {topic_name}")
    if convert_gyro_to_rad:
        print(f"  Converting gyroscope from deg/s to rad/s")
    
    # Find the .db3 file
    db_files = list(Path(bag_path).glob("*.db3"))
    if not db_files:
        print(f"  ✗ No .db3 file found in {bag_path}")
        return 0
    db_file = db_files[0]
    
    # Create a temp directory with only the .db3 (no stale WAL/SHM files)
    tmp_dir = tempfile.mkdtemp(prefix='bag_fix_')
    tmp_db = os.path.join(tmp_dir, db_file.name)
    os.symlink(str(db_file), tmp_db)
    print(f"  DB3 file: {db_file.name} (bypassing stale WAL/SHM)")
    
    imu_msgtype = 'sensor_msgs/msg/Imu'
    
    with open(output_csv, 'w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow([
            'timestamp_sec', 'timestamp_nsec',
            'gyro_x', 'gyro_y', 'gyro_z',
            'accel_x', 'accel_y', 'accel_z'
        ])
        
        message_count = 0
        
        try:
            conn = sqlite3.connect(f'file:{tmp_db}?mode=ro', uri=True)
            cur = conn.cursor()
            
            # Find topic ID
            cur.execute("SELECT id, type FROM topics WHERE name = ?", (topic_name,))
            result = cur.fetchone()
            if not result:
                print(f"  ✗ Topic {topic_name} not found in bag")
                conn.close()
                shutil.rmtree(tmp_dir)
                return 0
            
            topic_id, msg_type = result
            print(f"    Topic id={topic_id}, type={msg_type}")
            
            # Read messages ordered by timestamp
            cur.execute(
                "SELECT timestamp, data FROM messages WHERE topic_id = ? ORDER BY timestamp",
                (topic_id,)
            )
            
            for timestamp, rawdata in cur:
                try:
                    msg = typestore.deserialize_cdr(rawdata, imu_msgtype)
                    
                    timestamp_sec = timestamp // 1_000_000_000
                    timestamp_nsec = timestamp % 1_000_000_000
                    
                    gyro_x = msg.angular_velocity.x
                    gyro_y = msg.angular_velocity.y
                    gyro_z = msg.angular_velocity.z
                    
                    if convert_gyro_to_rad:
                        gyro_x = gyro_x * math.pi / 180.0
                        gyro_y = gyro_y * math.pi / 180.0
                        gyro_z = gyro_z * math.pi / 180.0
                    
                    accel_x = msg.linear_acceleration.x
                    accel_y = msg.linear_acceleration.y
                    accel_z = msg.linear_acceleration.z
                    
                    writer.writerow([
                        timestamp_sec, timestamp_nsec,
                        gyro_x, gyro_y, gyro_z,
                        accel_x, accel_y, accel_z
                    ])
                    
                    message_count += 1
                    
                    if message_count % 10000 == 0:
                        print(f"    Processed {message_count:,} messages...")
                        
                except Exception as e:
                    if message_count == 0:
                        print(f"    Error deserializing IMU message: {e}")
                    continue
            
            conn.close()
            
        except Exception as e:
            print(f"    Error reading bag: {e}")
            shutil.rmtree(tmp_dir)
            return 0
    
    shutil.rmtree(tmp_dir)
    print(f"  ✓ Extracted {message_count:,} messages")
    print(f"  ✓ Saved to: {output_csv}")
    
    return message_count


def extract_imu_from_bag_mcap(bag_path, topic_name, output_csv, convert_gyro_to_rad=False):
    """
    Extract IMU data from a ROS2 bag stored in MCAP format.
    
    Reads the .mcap file directly using the mcap library, then
    deserializes CDR-encoded messages with the rosbags typestore.
    
    Args:
        bag_path: Path to the ROS2 bag directory (containing .mcap + metadata.yaml)
        topic_name: IMU topic to extract
        output_csv: Output CSV file path
        convert_gyro_to_rad: If True, convert gyroscope from deg/s to rad/s
    """
    print(f"\nExtracting from: {bag_path} (MCAP direct access)")
    print(f"  Topic: {topic_name}")
    if convert_gyro_to_rad:
        print(f"  Converting gyroscope from deg/s to rad/s")
    
    # Find the .mcap file
    mcap_files = list(Path(bag_path).glob("*.mcap"))
    if not mcap_files:
        print(f"  ✗ No .mcap file found in {bag_path}")
        return 0
    mcap_file = mcap_files[0]
    print(f"  MCAP file: {mcap_file.name}")
    
    imu_msgtype = 'sensor_msgs/msg/Imu'
    
    with open(output_csv, 'w', newline='') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow([
            'timestamp_sec', 'timestamp_nsec',
            'gyro_x', 'gyro_y', 'gyro_z',
            'accel_x', 'accel_y', 'accel_z'
        ])
        
        message_count = 0
        
        try:
            with open(mcap_file, 'rb') as f:
                reader = make_reader(f)
                
                for schema, channel, message in reader.iter_messages(topics=[topic_name]):
                    try:
                        msg = typestore.deserialize_cdr(message.data, imu_msgtype)
                        
                        timestamp = message.log_time  # nanoseconds
                        timestamp_sec = timestamp // 1_000_000_000
                        timestamp_nsec = timestamp % 1_000_000_000
                        
                        gyro_x = msg.angular_velocity.x
                        gyro_y = msg.angular_velocity.y
                        gyro_z = msg.angular_velocity.z
                        
                        if convert_gyro_to_rad:
                            gyro_x = gyro_x * math.pi / 180.0
                            gyro_y = gyro_y * math.pi / 180.0
                            gyro_z = gyro_z * math.pi / 180.0
                        
                        accel_x = msg.linear_acceleration.x
                        accel_y = msg.linear_acceleration.y
                        accel_z = msg.linear_acceleration.z
                        
                        writer.writerow([
                            timestamp_sec, timestamp_nsec,
                            gyro_x, gyro_y, gyro_z,
                            accel_x, accel_y, accel_z
                        ])
                        
                        message_count += 1
                        
                        if message_count % 10000 == 0:
                            print(f"    Processed {message_count:,} messages...")
                            
                    except Exception as e:
                        if message_count == 0:
                            print(f"    Error deserializing IMU message: {e}")
                        continue
                        
        except Exception as e:
            print(f"    Error reading MCAP file: {e}")
            return 0
    
    print(f"  ✓ Extracted {message_count:,} messages")
    print(f"  ✓ Saved to: {output_csv}")
    
    return message_count


def extract_imu_with_fallback(bag_path, topic_name, output_csv, convert_gyro_to_rad=False):
    """
    Try extracting IMU data using multiple methods with fallback:
      1. extract_imu_from_bag (rosbags Reader)
      2. extract_imu_from_bag_mcap (direct MCAP access)
      3. extract_imu_from_bag_sqlite (direct SQLite3 access)
    
    Returns the message count from the first method that succeeds.
    """
    methods = [
        ("rosbags Reader", extract_imu_from_bag),
        ("MCAP direct",    extract_imu_from_bag_mcap),
        ("SQLite3 direct", extract_imu_from_bag_sqlite),
    ]
    
    for name, func in methods:
        try:
            print(f"\n--- Trying: {name} ---")
            count = func(bag_path, topic_name, output_csv, convert_gyro_to_rad=convert_gyro_to_rad)
            if count > 0:
                print(f"  ✓ Success with {name}: {count:,} messages")
                return count
            else:
                print(f"  ✗ {name} returned 0 messages, trying next method...")
        except Exception as e:
            print(f"  ✗ {name} failed: {e}")
            print(f"    Trying next method...")
    
    print(f"\n  ✗ All extraction methods failed for {bag_path}")
    return 0


def main():
    # Define paths
    aqua_bag = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/Aqua/ManualRecord2026-01-27__21_18')
    tube_bag = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/Tube')
    
    output_dir = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/merge_files') / 'imu_data_csv'
    output_dir.mkdir(exist_ok=True, parents=True)
    
    print("="*70)
    print("Extract IMU Data from Individual Bags to CSV")
    print("="*70)
    
    # Extract Aqua IMU data
    aqua_csv = output_dir / 'a6_imu_filtered_data.csv'
    aqua_topic = '/a6/imu/filtered_data'
    
    if aqua_bag.exists():
        print(f"\n✓ Found Aqua bag: {aqua_bag}")
        aqua_count = extract_imu_with_fallback(aqua_bag, aqua_topic, aqua_csv)
    else:
        print(f"\n✗ Aqua bag not found: {aqua_bag}")
        aqua_count = 0
    
    # Extract Tube IMU data
    tube_csv = output_dir / 'tube1_imu_data.csv'
    tube_topic = '/tube1/imu/data'
    
    if tube_bag.exists():
        tube_count = extract_imu_with_fallback(tube_bag, tube_topic, tube_csv, convert_gyro_to_rad=True)
    else:
        print(f"\n✗ Tube bag not found: {tube_bag}")
        tube_count = 0
    
    # Summary
    print("\n" + "="*70)
    print("Extraction Complete")
    print("="*70)
    print(f"\nAqua IMU:  {aqua_count:,} messages -> {aqua_csv.name}")
    print(f"Tube IMU:  {tube_count:,} messages -> {tube_csv.name}")
    print(f"\nOutput directory: {output_dir}")

if __name__ == '__main__':
    main()
