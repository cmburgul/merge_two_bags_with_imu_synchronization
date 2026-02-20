# ROS2 Bag Merge Workspace

This workspace provides tools to merge ROS2 bags from Aqua and Tube robots with timestamp synchronization.

## Overview

The workspace contains:
- **Custom message packages**: `aqua2_interfaces`, `sensor_interfaces`, `inertiallabs_msgs`, `flir_camera_msgs`
- **bag_tools package**: Python tools for testing and merging bags

## Prerequisites

- ROS2 Jazzy
- Python 3.12+

## Building the Workspace

```bash
# Source ROS2
source /opt/ros/jazzy/setup.bash

# Navigate to workspace
cd /media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/merge_bags/bag_merge_ws

# Build (without symlinks due to filesystem limitations)
colcon build

# Source the workspace
source install/setup.bash
```

## Available Tools

### 1. Test Reading Bags (`test_read_bags`)

Quick test to verify messages can be deserialized from both bags.

```bash
ros2 run bag_tools test_read_bags
```

**Output**: Tests first 500 messages from each bag, reports OK/FAIL per topic.

### 2. Test All Topics (`test_all_topics`)

Comprehensive test that reads until at least one message from every topic is tested.

```bash
ros2 run bag_tools test_all_topics
```

**Output**: Tests all topics with data, skips empty topics (0 messages).

### 3. Merge Bags (`merge_bags`)

Merges Aqua and Tube bags with timestamp synchronization.

```bash
ros2 run bag_tools merge_bags \
    --aqua /path/to/Aqua/bag_directory \
    --tube /path/to/Tube/bag_directory \
    --output /path/to/synchronized_merge_bag \
    --offset-csv /path/to/imu_data_csv/time_offset.csv
```

**Arguments**:
| Argument | Description |
|----------|-------------|
| `--aqua` | Path to the Aqua ROS2 bag directory |
| `--tube` | Path to the Tube ROS2 bag directory |
| `--output` | Path for the output merged bag |
| `--offset-csv` | Path to `time_offset.csv` produced by `sync_imu_gyro.py` |

**Example** (Carlisle Bay dive):
```bash
ros2 run bag_tools merge_bags \
    --aqua /media/cmb/WorkingData1/Barbados_2026/2026-01-28-carlisle-bay/Aqua/ManualRecord2026-01-28__15_23 \
    --tube /media/cmb/WorkingData1/Barbados_2026/2026-01-28-carlisle-bay/Tube/tube1_2026_01_28-10_22_37 \
    --output /media/cmb/WorkingData1/Barbados_2026/2026-01-28-carlisle-bay/synchronized_merge_bag \
    --offset-csv /media/cmb/WorkingData1/Barbados_2026/2026-01-28-carlisle-bay/merged_bags/imu_data_csv/time_offset.csv
```

**What it does**:
1. Reads time offset from `time_offset.csv` (which bag is leading/lagging)
2. Reads Aqua bag's time window from `metadata.yaml`
3. Extracts Tube messages within that time window
4. Applies timestamp offset to align Tube with Aqua
5. Sorts all messages by timestamp
6. Writes merged bag

## Timestamp Synchronization

The timestamp offset is computed by `sync_imu_gyro.py` using IMU gyroscope cross-correlation and saved to `time_offset.csv`. The CSV includes:
- `offset_sec` / `offset_nsec` — the offset in ROS timestamp format
- `leading_bag` / `lagging_bag` — which bag's clock is ahead/behind
- `relationship` — human-readable description (e.g. "Tube clock is 3.856250 s ahead of Aqua")

## Input Bags

| Bag | Location | Format | Duration |
|-----|----------|--------|----------|
| Aqua | `.../Aqua/ManualRecord2026-01-27__21_18` | MCAP | 22.19 min |
| Tube | `.../Tube` | SQLite3 | 63.18 min |

## Output Bag

| Property | Value |
|----------|-------|
| Location | `.../merge_bags/synchronized_merge_bag` |
| Format | SQLite3 |
| Size | ~29 GiB |
| Messages | 1,884,156 |
| Topics | 27 |
| Duration | 22.19 min (Aqua's window) |

## Custom Message Types

### From Aqua bag:
- `aqua2_interfaces/msg/RobodevelState`
- `aqua2_interfaces/msg/LegState`
- `aqua2_interfaces/msg/Health`
- `sensor_interfaces/msg/DvlInfo`

### From Tube bag:
- `inertiallabs_msgs/msg/GnssData`
- `inertiallabs_msgs/msg/GpsData`
- `inertiallabs_msgs/msg/InsData`
- `inertiallabs_msgs/msg/MarineData`
- `inertiallabs_msgs/msg/SensorData`
- `flir_camera_msgs/msg/ImageMetaData`

## Workspace Structure

```
bag_merge_ws/
├── src/
│   ├── aqua2_interfaces/      # Aqua robot custom messages
│   ├── sensor_interfaces/     # DVL sensor messages
│   ├── inertiallabs_msgs/     # Inertial Labs INS messages
│   ├── flir_camera_msgs/      # FLIR camera messages
│   └── bag_tools/             # Merge and test tools
│       ├── bag_tools/
│       │   ├── __init__.py
│       │   ├── test_read_bags.py
│       │   ├── test_all_topics.py
│       │   └── merge_bags.py
│       ├── package.xml
│       ├── setup.py
│       └── setup.cfg
├── build/                     # Build artifacts
├── install/                   # Installed packages
└── README.md                  # This file
```

## Workflow

1. **Extract IMU data** from both bags to CSV (using `extract_individual_bags_to_csv.py`)
2. **Run synchronization** (`sync_imu_gyro.py`) — produces `time_offset.csv`
3. **Merge bags** (`ros2 run bag_tools merge_bags --aqua ... --tube ... --output ... --offset-csv ...`)

No code changes needed between dives — just pass different paths.

After any code changes, rebuild:
```bash
colcon build --packages-select bag_tools
source install/setup.bash
```

## Troubleshooting

### "Cannot find message type"
Ensure workspace is built and sourced:
```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
```

### Out of memory during merge
The merge loads all messages into memory for sorting. For very large bags, consider:
- Increasing swap space
- Processing in smaller time chunks

### Permission errors
The external drive may not support symlinks. Build without `--symlink-install`:
```bash
colcon build  # Not: colcon build --symlink-install
```

## Verifying the Merged Bag

```bash
# Check bag info
ros2 bag info /path/to/synchronized_merge_bag

# Play the bag
ros2 bag play /path/to/synchronized_merge_bag

# Echo a specific topic
ros2 bag play /path/to/synchronized_merge_bag &
ros2 topic echo /a6/imu/filtered_data
```
