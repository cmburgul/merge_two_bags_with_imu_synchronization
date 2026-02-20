#!/usr/bin/env python3
"""
Extract IMU data from the synchronized merged bag to separate CSV files.

This script reads the synchronized_merge_bag and extracts Aqua and Tube IMU data
into two separate CSV files without matching timestamps.
"""

from pathlib import Path
from rosbags.rosbag2 import Reader
from rosbags.typesys import Stores, get_typestore
import csv
import math

typestore = get_typestore(Stores.ROS2_HUMBLE)


def extract_imu_from_bag(bag_path, output_dir, convert_tube_gyro=True):
    """
    Extract IMU data from synchronized bag to separate CSV files.
    
    Args:
        bag_path: Path to the synchronized ROS2 bag directory
        output_dir: Output directory for CSV files
        convert_tube_gyro: If True, convert Tube gyro from deg/s to rad/s
    """
    print(f"\nExtracting from: {bag_path}")
    print(f"  Topics: /a6/imu/filtered_data and /tube1/imu/data")
    if convert_tube_gyro:
        print(f"  Converting Tube gyroscope from deg/s to rad/s")
    
    aqua_csv = output_dir / 'a6_imu_filtered_data.csv'
    tube_csv = output_dir / 'tube1_imu_data.csv'
    
    aqua_file = open(aqua_csv, 'w', newline='')
    tube_file = open(tube_csv, 'w', newline='')
    
    aqua_writer = csv.writer(aqua_file)
    tube_writer = csv.writer(tube_file)
    
    # Write headers
    header = [
        'timestamp_sec',
        'timestamp_nsec',
        'gyro_x',
        'gyro_y',
        'gyro_z',
        'accel_x',
        'accel_y',
        'accel_z'
    ]
    aqua_writer.writerow(header)
    tube_writer.writerow(header)
    
    aqua_count = 0
    tube_count = 0
    
    print("\nReading bag...")
    
    with Reader(bag_path) as reader:
        # Filter to only IMU topics
        imu_connections = [c for c in reader.connections 
                         if c.topic in ['/a6/imu/filtered_data', '/tube1/imu/data']]
        
        print(f"  Found {len(imu_connections)} IMU connection(s)")
        
        try:
            for connection, timestamp, rawdata in reader.messages(connections=imu_connections):
                if connection.topic == '/a6/imu/filtered_data':
                    try:
                        msg = typestore.deserialize_cdr(rawdata, connection.msgtype)
                        
                        # Convert timestamp from nanoseconds to sec + nsec
                        timestamp_sec = timestamp // 1_000_000_000
                        timestamp_nsec = timestamp % 1_000_000_000
                        
                        # Extract data (already in rad/s)
                        aqua_writer.writerow([
                            timestamp_sec,
                            timestamp_nsec,
                            msg.angular_velocity.x,
                            msg.angular_velocity.y,
                            msg.angular_velocity.z,
                            msg.linear_acceleration.x,
                            msg.linear_acceleration.y,
                            msg.linear_acceleration.z,
                        ])
                        
                        aqua_count += 1
                        if aqua_count % 10000 == 0:
                            print(f"  Aqua: {aqua_count:,} messages")
                            
                    except Exception as e:
                        if aqua_count == 0:
                            print(f"  Error deserializing A6 IMU: {e}")
                        continue
                        
                elif connection.topic == '/tube1/imu/data':
                    try:
                        msg = typestore.deserialize_cdr(rawdata, connection.msgtype)
                        
                        # Convert timestamp from nanoseconds to sec + nsec
                        timestamp_sec = timestamp // 1_000_000_000
                        timestamp_nsec = timestamp % 1_000_000_000
                        
                        # Extract gyro data
                        gyro_x = msg.angular_velocity.x
                        gyro_y = msg.angular_velocity.y
                        gyro_z = msg.angular_velocity.z
                        
                        # Convert from deg/s to rad/s if needed
                        if convert_tube_gyro:
                            gyro_x = gyro_x * math.pi / 180.0
                            gyro_y = gyro_y * math.pi / 180.0
                            gyro_z = gyro_z * math.pi / 180.0
                        
                        # Write Tube data
                        tube_writer.writerow([
                            timestamp_sec,
                            timestamp_nsec,
                            gyro_x,
                            gyro_y,
                            gyro_z,
                            msg.linear_acceleration.x,
                            msg.linear_acceleration.y,
                            msg.linear_acceleration.z,
                        ])
                        
                        tube_count += 1
                        if tube_count % 10000 == 0:
                            print(f"  Tube: {tube_count:,} messages")
                            
                    except Exception as e:
                        if tube_count == 0:
                            print(f"  Error deserializing Tube IMU: {e}")
                        continue
        except Exception as e:
            print(f"  Error during iteration: {e}")
            import traceback
            traceback.print_exc()
    
    aqua_file.close()
    tube_file.close()
    
    print(f"\n  ✓ Extracted {aqua_count:,} Aqua messages -> {aqua_csv.name}")
    print(f"  ✓ Extracted {tube_count:,} Tube messages -> {tube_csv.name}")
    
    return aqua_count, tube_count


def main():
    # Define paths
    bag_path = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/synchronized_merge_bag')
    output_dir = Path(__file__).parent / 'sync_data_csv'
    
    output_dir.mkdir(exist_ok=True)
    
    print("="*70)
    print("Extract IMU Data from Synchronized Bag to Separate CSV Files")
    print("="*70)
    
    if not bag_path.exists():
        print(f"\n✗ Synchronized bag not found: {bag_path}")
        print("\nPlease check the bag path.")
        return
    
    # Extract with Tube gyro conversion
    aqua_count, tube_count = extract_imu_from_bag(bag_path, output_dir, convert_tube_gyro=True)
    
    # Summary
    print("\n" + "="*70)
    print("Extraction Complete")
    print("="*70)
    print(f"\nAqua IMU:  {aqua_count:,} messages -> a6_imu_filtered_data.csv")
    print(f"Tube IMU:  {tube_count:,} messages -> tube1_imu_data.csv")
    print(f"\nOutput directory: {output_dir}")
    print("\nNote: Timestamps are already synchronized (time offset applied)")
    print("\nYou can now plot the data:")
    print("  python3 plot_gyro_separate.py  # (update path to sync_data_csv)")
    print("  python3 plot_gyro_data.py      # (update path to sync_data_csv)")


if __name__ == '__main__':
    main()
