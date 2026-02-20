#!/usr/bin/env python3
"""
Convert ROS2 bag (version 9) to ROS1 bag.
Reads directly from SQLite to bypass version check,
then uses rosbags typestore for proper CDR -> ROS1 serialization.
"""
import sqlite3
import struct
import time
import sys
import traceback
from pathlib import Path

import yaml
from rosbags.rosbag1 import Writer as Rosbag1Writer
from rosbags.typesys import get_typestore, Stores

# Full canonical ROS1 message definitions (sub-messages separated by ===... lines)
ROS1_MSG_DEFS = {
    'sensor_msgs/CompressedImage': {
        'md5sum': '8f7a12909da2c9d3332d540a0977563f',
        'msgdef': (
            "Header header\n"
            "string format\n"
            "uint8[] data\n"
            "\n"
            "================================================================================\n"
            "MSG: std_msgs/Header\n"
            "uint32 seq\n"
            "time stamp\n"
            "string frame_id\n"
        ),
    },
    'sensor_msgs/Imu': {
        'md5sum': '6a62c6daae103f4ff57a132d6f95cec2',
        'msgdef': (
            "Header header\n"
            "geometry_msgs/Quaternion orientation\n"
            "float64[9] orientation_covariance\n"
            "geometry_msgs/Vector3 angular_velocity\n"
            "float64[9] angular_velocity_covariance\n"
            "geometry_msgs/Vector3 linear_acceleration\n"
            "float64[9] linear_acceleration_covariance\n"
            "\n"
            "================================================================================\n"
            "MSG: std_msgs/Header\n"
            "uint32 seq\n"
            "time stamp\n"
            "string frame_id\n"
            "================================================================================\n"
            "MSG: geometry_msgs/Quaternion\n"
            "float64 x\n"
            "float64 y\n"
            "float64 z\n"
            "float64 w\n"
            "================================================================================\n"
            "MSG: geometry_msgs/Vector3\n"
            "float64 x\n"
            "float64 y\n"
            "float64 z\n"
        ),
    },
}


def ros2_to_ros1_type(msgtype):
    """sensor_msgs/msg/Imu  ->  sensor_msgs/Imu"""
    parts = msgtype.split('/')
    if len(parts) == 3 and parts[1] == 'msg':
        return f"{parts[0]}/{parts[2]}"
    return msgtype


# ── Manual ROS1 binary serializers ──
# ROS2 Header lacks 'seq'; ROS1 Header has uint32 seq + time stamp + string frame_id.
# typestore.serialize_ros1() uses ROS2 layout (no seq), so ROS1 tools get buffer errors.

def _pack_ros1_header(header):
    """Serialize a ROS2 std_msgs/msg/Header to ROS1 binary (with seq=0)."""
    frame_id = header.frame_id.encode('utf-8')
    return (
        struct.pack('<I', 0)                                    # seq
        + struct.pack('<iI', header.stamp.sec, header.stamp.nanosec)  # time
        + struct.pack('<I', len(frame_id)) + frame_id           # frame_id
    )


def _pack_ros1_compressed_image(msg):
    buf = _pack_ros1_header(msg.header)
    fmt = msg.format.encode('utf-8')
    buf += struct.pack('<I', len(fmt)) + fmt
    data = bytes(msg.data)
    buf += struct.pack('<I', len(data)) + data
    return buf


def _pack_ros1_imu(msg):
    buf = _pack_ros1_header(msg.header)
    buf += struct.pack('<4d', msg.orientation.x, msg.orientation.y,
                       msg.orientation.z, msg.orientation.w)
    buf += struct.pack('<9d', *msg.orientation_covariance)
    buf += struct.pack('<3d', msg.angular_velocity.x,
                       msg.angular_velocity.y, msg.angular_velocity.z)
    buf += struct.pack('<9d', *msg.angular_velocity_covariance)
    buf += struct.pack('<3d', msg.linear_acceleration.x,
                       msg.linear_acceleration.y, msg.linear_acceleration.z)
    buf += struct.pack('<9d', *msg.linear_acceleration_covariance)
    return buf


ROS1_SERIALIZERS = {
    'sensor_msgs/CompressedImage': _pack_ros1_compressed_image,
    'sensor_msgs/Imu':             _pack_ros1_imu,
}


def convert_bag(input_path, output_path, limit=None):
    input_path = Path(input_path)
    output_path = Path(output_path)

    # ── metadata ──
    with open(input_path / 'metadata.yaml') as f:
        meta = yaml.safe_load(f)
    print(f"Bag version : {meta['rosbag2_bagfile_information']['version']}")

    # ── open sqlite ──
    db_files = list(input_path.glob('*.db3'))
    if not db_files:
        raise FileNotFoundError(f"No .db3 file in {input_path}")
    print(f"Database    : {db_files[0].name}")

    conn = sqlite3.connect(str(db_files[0]))
    cur = conn.cursor()

    # ── topics ──
    cur.execute("SELECT id, name, type, serialization_format FROM topics")
    topics = {}
    for tid, name, mtype, ser in cur.fetchall():
        topics[tid] = {
            'name': name,
            'ros2type': mtype,
            'ros1type': ros2_to_ros1_type(mtype),
            'ser': ser,
        }
        print(f"  topic {tid}: {name}  [{mtype}]")

    # ── typestores for CDR <-> ROS1 conversion ──
    typestore = get_typestore(Stores.ROS2_HUMBLE)

    # ── open writer, register connections ──
    writer = Rosbag1Writer(output_path)
    writer.open()

    bag_conns = {}   # topic_id -> Connection
    for tid, info in topics.items():
        ros1t = info['ros1type']
        ros2t = info['ros2type']   # e.g. sensor_msgs/msg/CompressedImage
        if ros1t not in ROS1_MSG_DEFS:
            print(f"  SKIP {info['name']} – no ROS1 def for {ros1t}")
            continue
        defn = ROS1_MSG_DEFS[ros1t]
        try:
            # rosbags Writer expects ROS2-style type (it converts internally)
            c = writer.add_connection(
                info['name'],
                ros2t,
                msgdef=defn['msgdef'],
                md5sum=defn['md5sum'],
                latching=0,
            )
            bag_conns[tid] = c
            print(f"  OK   {info['name']}")
        except Exception as e:
            print(f"  FAIL {info['name']}: {e}")
            traceback.print_exc()

    if not bag_conns:
        print("\nNo topics registered – aborting.")
        writer.close(); conn.close()
        return

    # ── count ──
    cur.execute("SELECT COUNT(*) FROM messages")
    total = cur.fetchone()[0]
    target = min(total, limit) if limit else total
    print(f"\nMessages in bag: {total}")
    if limit:
        print(f"Limiting to first {limit} messages")

    # ── stream & convert ──
    if limit:
        cur.execute("SELECT topic_id, timestamp, data FROM messages ORDER BY timestamp LIMIT ?", (limit,))
    else:
        cur.execute("SELECT topic_id, timestamp, data FROM messages ORDER BY timestamp")
    written = 0
    errors = 0
    t0 = time.time()

    for topic_id, timestamp, raw_cdr in cur:
        if topic_id not in bag_conns:
            continue
        try:
            ros2type = topics[topic_id]['ros2type']
            ros1type = topics[topic_id]['ros1type']

            # 1) deserialize CDR (ROS2) -> python object
            msg = typestore.deserialize_cdr(raw_cdr, ros2type)

            # 2) serialize to proper ROS1 binary (with Header.seq)
            ros1_bytes = ROS1_SERIALIZERS[ros1type](msg)

            # 3) write to ROS1 bag
            writer.write(bag_conns[topic_id], timestamp, ros1_bytes)
            written += 1

            if written % 5000 == 0:
                elapsed = time.time() - t0
                pct = written / target * 100
                rate = written / elapsed if elapsed else 0
                eta = (target - written) / rate if rate else 0
                print(f"  {written:>8}/{target} ({pct:5.1f}%)  "
                      f"{rate:7.0f} msg/s  ETA {eta:.0f}s")

        except Exception as e:
            errors += 1
            if errors <= 10:
                print(f"  err #{errors} [{topics[topic_id]['name']}]: {e}")

    writer.close()
    conn.close()

    elapsed = time.time() - t0
    size_mb = output_path.stat().st_size / 1e6 if output_path.exists() else 0
    print(f"\n{'='*60}")
    print(f"Done in {elapsed:.1f}s")
    print(f"Written : {written}")
    print(f"Errors  : {errors}")
    print(f"Output  : {output_path}  ({size_mb:.1f} MB)")
    print(f"{'='*60}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description='Convert ROS2 bag to ROS1 bag')
    parser.add_argument('input', help='ROS2 bag directory')
    parser.add_argument('output', help='Output ROS1 .bag file')
    parser.add_argument('--limit', type=int, default=None,
                        help='Max number of messages to convert')
    args = parser.parse_args()
    try:
        convert_bag(args.input, args.output, limit=args.limit)
    except Exception:
        traceback.print_exc()
        sys.exit(1)
