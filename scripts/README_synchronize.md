# IMU Gyroscope Data Plotting Guide

This directory contains several Python scripts for visualizing and analyzing gyroscope data from synchronized ROS2 IMU sensors. The scripts are designed to compare data from two platforms: **Aqua (A6)** and **Tube1**.

## Overview

The plotting tools help verify time synchronization between two IMU sensors and analyze their gyroscope measurements across different axes. These scripts are particularly useful for:

- Verifying timestamp synchronization after bag merging
- Comparing gyroscope measurements between platforms
- Analyzing cross-axis correlations (e.g., Aqua X-axis vs Tube Y-axis)
- Visualizing individual sensor data

## Prerequisites

### Required Python Packages

```bash
pip install pandas matplotlib numpy rosbags
```

### Required Data Files

All scripts expect CSV data files in the `imu_data_csv/` directory:

- `synchronized_imu_data.csv` - Combined synchronized data from both IMUs
- `a6_imu_filtered_data.csv` - Aqua IMU data from `/a6/imu/filtered_data` topic
- `tube1_imu_data.csv` - Tube IMU data from `/tube1/imu/data` topic

## 1. Extracting IMU Data from Tube and Aqua ROS2 Bags

Before plotting, you need to extract IMU data from your ROS2 bag files into CSV format.

### `1_extract_individual_bags_to_csv.py`

**Purpose:** Extract IMU data from separate Aqua and Tube (converts degree/sec to rad/sec) ROS2 bags to CSV files.

**Input Bags:**
- Aqua: `/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/Aqua/ManualRecord2026-01-27__21_18`
- Tube: `/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/Tube`

**Output:**
- `imu_data_csv/a6_imu_filtered_data.csv` - Aqua IMU data (gyro + accel)
- `imu_data_csv/tube1_imu_data.csv` - Tube IMU data (gyro + accel)

**Topics Extracted:**
- Aqua: `/a6/imu/filtered_data` (sensor_msgs/msg/Imu)
- Tube: `/tube1/imu/data` (sensor_msgs/msg/Imu)

**CSV Format:**
Each CSV contains 8 columns:
- `timestamp_sec` - Timestamp seconds component
- `timestamp_nsec` - Timestamp nanoseconds component  
- `gyro_x`, `gyro_y`, `gyro_z` - Gyroscope angular velocity (rad/s)
- `accel_x`, `accel_y`, `accel_z` - Accelerometer linear acceleration (m/s²)

**Usage:**
```bash
python3 extract_individual_bags_to_csv.py
```

**Expected Output:**
```
======================================================================
Extract IMU Data from Individual Bags to CSV
======================================================================

Extracting from: .../Aqua/ManualRecord2026-01-27__21_18
  Topic: /a6/imu/filtered_data
    Processed 10,000 messages...
    Processed 20,000 messages...
  ✓ Extracted 46,498 messages
  ✓ Saved to: imu_data_csv/a6_imu_filtered_data.csv

Extracting from: .../Tube
  Topic: /tube1/imu/data
    Processed 10,000 messages...
  ✓ Extracted 186,523 messages
  ✓ Saved to: imu_data_csv/tube1_imu_data.csv
```

**Notes:**
- The script automatically creates the `imu_data_csv/` directory if it doesn't exist
- Paths are configurable in the script's `main()` function
- Uses `rosbags` library to read ROS2 bag files (MCAP and SQLite3 formats)
- Timestamps are preserved from the original bag files (not synchronized)

---

## 2. Plot raw gyro into two separate plots `2_plot_raw_gyro_separate.py`

**Purpose:** Creates separate plots for Tube1 and Aqua IMU data side-by-side.

**Input:**
- `imu_data_csv/a6_imu_filtered_data.csv`
- `imu_data_csv/tube1_imu_data.csv`

**Output:**
- `imu_data_csv/tube1_gyro_plot.png`
- `imu_data_csv/a6_gyro_plot.png`

**Features:**
- Independent visualization of each sensor
- 3 subplots per sensor (X, Y, Z axes)
- Duration and sample count statistics

**Usage:**
```bash
./plot_gyro_separate.py
```

**When to use:** To analyze each sensor independently or generate separate figures for reports.

---

## 3. Plot cross axis mathcing `3_plot_gyro_cross_axis_clipped.py`

**Purpose:** Matches timestamps between separate Aqua and Tube datasets and creates cross-axis comparison plots.

**Input:** 
- `imu_data_csv/a6_imu_filtered_data.csv`
- `imu_data_csv/tube1_imu_data.csv`

**Output:** `imu_data_csv/gyro_cross_axis_comparison.png`

**Features:**
- Uses timestamp matching with 50ms tolerance
- Cross-axis comparisons (same as synchronized version)
- Correlation analysis
- Works with unsynchronized raw data

**Usage:**
```bash
./plot_gyro_cross_axis.py
```

**When to use:** When working with separate CSV files before synchronization, or to compare timestamp matching quality.

---

## 4. Plot the whole raw_gyro data cross axis `4_plot_raw_gyro_data_cross_axis_whole.py`

**Purpose:** Overlays gyroscope data from both IMUs for direct axis-to-axis comparison.

**Input:**
- `imu_data_csv/a6_imu_filtered_data.csv`
- `imu_data_csv/tube1_imu_data.csv`

**Output:** `imu_data_csv/gyro_comparison_plot.png`

**Features:**
- 3 subplots showing same axes overlaid:
  - Tube X vs Aqua X
  - Tube Y vs Aqua Y
  - Tube Z vs Aqua Z
- Each IMU's time normalized to start from 0
- Useful for identifying phase differences

**Usage:**
```bash
./plot_gyro_data.py
```

**When to use:** To compare same-axis gyroscope measurements and identify sensor differences or calibration issues.

---

## 5. Find Time Offset Between Two IMU Datasets `5_sync_imu_gyro.py`

### `sync_imu_gyro.py`

**Purpose:** Automatically discovers the time offset between Aqua and Tube IMU data using cross-correlation analysis. This script computes the precise time lag needed to synchronize the two datasets and generates synchronized CSV output.

**Input:**
- `imu_data_csv/a6_imu_filtered_data.csv` - Aqua IMU (from individual bag)
- `imu_data_csv/tube1_imu_data.csv` - Tube IMU (from individual bag)

**Output:**
- `imu_data_csv/synchronized_imu_data.csv` - Synchronized IMU data with both sensors aligned
- `imu_data_csv/sync_cross_correlation.png` - Cross-correlation plots showing lag detection
- `imu_data_csv/sync_gyro_overlay.png` - Full synchronized overlay plot
- `imu_data_csv/sync_gyro_zoomed_30s.png` - Zoomed view of first 30 seconds

**How It Works:**

1. **Loads both datasets** - Builds high-precision ROS timestamps from sec + nsec fields
2. **Resamples to uniform grid** - Both signals resampled to 200 Hz for correlation analysis
3. **Cross-correlation per axis pair** - Computes correlation between matched axes:
   - A6 Gyro X ↔ Tube Gyro Y
   - A6 Gyro Y ↔ Tube Gyro X
   - A6 Gyro Z ↔ Tube Gyro Z
4. **Finds consensus lag** - Weighted average of high-quality pairs (correlation ≥ 0.5)
5. **Applies lag** - Shifts Tube timestamps by the consensus lag
6. **Interpolates** - Tube data interpolated onto A6 time grid
7. **Saves output** - Synchronized CSV with both sensors aligned in time

**Usage:**
```bash
python3 sync_imu_gyro.py
```

**Expected Output:**
```
Loading IMU data...
  A6  :   46,498 samples | t=[1738009108.598, 1738009574.891]
  Tube:  186,523 samples | t=[1738009112.454, 1738009578.747]

  Overlap window: 462.44 seconds [1738009112.454 .. 1738009574.891]

  Resampling to 200 Hz uniform grid [1738009108.598 .. 1738009578.747]...

  Cross-correlation results (positive lag = Tube is ahead of A6):
  --------------------------------------------------------------
    A6_GX vs Tube_GY          lag =    +3.8562 s   corr = 0.987234
    A6_GY vs Tube_GX          lag =    +3.8563 s   corr = 0.991456
    A6_GZ vs Tube_GZ          lag =    +3.8561 s   corr = 0.989123

  High-quality pairs (corr >= 0.5): 3 / 3
  Consensus lag (weighted by corr): +3.8562 s  (+3856.2 ms)
  Lag spread (HQ pairs): 0.2 ms

  Interpolating Tube1 data onto A6 time grid...
  Synchronized samples: 46,321
  Duration: 462.29 s

  Saved: imu_data_csv/synchronized_imu_data.csv
  Saved: imu_data_csv/sync_cross_correlation.png
  Saved: imu_data_csv/sync_gyro_overlay.png
  Saved: imu_data_csv/sync_gyro_zoomed_30s.png
  Saved: imu_data_csv/time_offset.csv

  Done!
```

**Interpreting Results:**

**Lag Sign Convention:**
- **Positive lag** (e.g., +3.856 s): Tube's clock is ahead of A6's clock by that amount
- **Negative lag** (e.g., -2.500 s): Tube's clock is behind A6's clock

**Quality Indicators:**

✅ **Excellent synchronization detection:**
- Correlation > 0.95 on all three axis pairs
- Lag spread < 5 ms (all pairs agree closely)
- Consensus lag based on 3/3 high-quality pairs
- Clean correlation peak in plots

⚠️ **Marginal synchronization detection:**
- Correlation 0.5 - 0.8 on some pairs
- Lag spread 5-50 ms (some disagreement between pairs)
- May indicate noisy data or limited motion overlap

❌ **Poor synchronization detection:**
- Correlation < 0.5 on multiple pairs
- Lag spread > 100 ms (large disagreement)
- Multiple correlation peaks of similar height
- May indicate insufficient overlapping motion or data quality issues

**Using the Consensus Lag:**

The consensus lag (e.g., +3.8562 s) can be used in several ways:

1. **For `apply_time_offset.py`**: Use this value as the OFFSET_SECONDS to synchronize bags
   ```python
   OFFSET_SECONDS = 3.856249770  # From sync_imu_gyro.py consensus lag
   ```

2. **For manual verification**: Check that cross-correlation plots show clear single peaks

3. **For CSV synchronization**: The script already generates `synchronized_imu_data.csv` with aligned data

**Cross-Correlation Plots:**

The `sync_cross_correlation.png` shows three subplots:
- **Red dashed line**: Best lag for each individual axis pair
- **Green dotted line**: Consensus lag (weighted average)
- **Peak height**: Correlation value (higher = better alignment)
- **Single sharp peak**: Good synchronization detection
- **Multiple peaks or flat**: Poor/ambiguous synchronization

**When to use:** 
- Before synchronizing ROS bags with `apply_time_offset.py` to determine the correct offset
- To verify that two IMU datasets have sufficient overlapping motion for synchronization
- To generate synchronized CSV for plotting analysis without modifying bags

**Prerequisites:**
- Both IMU datasets must have overlapping time periods (≥10 seconds recommended)
- Both sensors should experience correlated motions (platform movement)
- Tube gyro must be converted to rad/s (handled by `extract_individual_bags_to_csv.py`)

---

## After this step follow bag_merge_ws/README.md  to merge both bags using the time_offset.csv computed then proceed with STEP 6 for verification

`
ros2 run bag_tools merge_bags \
    --aqua /media/cmb/WorkingData1/Barbados_2026/2026-01-28-carlisle-bay/Aqua/ManualRecord2026-01-28__15_23 \
    --tube /media/cmb/WorkingData1/Barbados_2026/2026-01-28-carlisle-bay/Tube/tube1_2026_01_28-10_22_37 \
    --output /media/cmb/WorkingData1/Barbados_2026/2026-01-28-carlisle-bay/synchronized_merge_bag \
    --offset-csv /media/cmb/WorkingData1/Barbados_2026/2026-01-28-carlisle-bay/merged_bags/imu_data_csv/time_offset.csv
`

## 6. Extract Data from Synchronized Merged Bag `6_extract_synchronized_bag_to_csv.py`

### `6_extract_synchronized_bag_to_csv.py`

**Purpose:** Extracts IMU data from the synchronized merged bag into separate CSV files using direct SQLite3 access.

**Input:**
- `/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/synchronized_merge_bag/synchronized_merge_bag_0.db3`

**Output:**
- `sync_data_csv/a6_imu_filtered_data.csv` - Aqua IMU (gyro in rad/s)
- `sync_data_csv/tube1_imu_data.csv` - Tube IMU (gyro converted to rad/s)

**Key Features:**
- **Direct SQLite3 access**: Bypasses rosbags library hash validation errors
- **Tube gyro conversion**: Automatically converts Tube gyroscope from deg/s to rad/s using `gyro * π/180`
- **Aqua gyro**: No conversion needed, already in rad/s
- **Timestamps**: Already synchronized (3.856s offset applied by `apply_time_offset.py`)
- **Ordered extraction**: Messages extracted in timestamp order

**Usage:**
```bash
python3 extract_synchronized_bag_to_csv.py
```

**Expected Output:**
```
======================================================================
Extract IMU Data from Synchronized Bag (SQLite3)
======================================================================

  DB3 file: synchronized_merge_bag_0.db3
  Converting Tube gyroscope: deg/s -> rad/s
    Topic id=4: /a6/imu/filtered_data (sensor_msgs/msg/Imu)
    Topic id=26: /tube1/imu/data (sensor_msgs/msg/Imu)

  Processing messages...
    Aqua: 130,000 messages

  ✓ Aqua: 133,134 messages -> a6_imu_filtered_data.csv
  ✓ Tube: 186,523 messages -> tube1_imu_data.csv

======================================================================
Extraction Complete
======================================================================

  Aqua IMU:  133,134 messages -> sync_data_csv/a6_imu_filtered_data.csv
  Tube IMU:  186,523 messages -> sync_data_csv/tube1_imu_data.csv
  Tube gyro converted from deg/s to rad/s

  Output: sync_data_csv/
```

**Important Notes:**
- **Tube gyro conversion is automatic**: The script multiplies Tube gyroscope values by π/180 to convert from degrees/second to radians/second
- **Enabled by default**: `convert_tube_gyro=True` parameter is set in the code
- **Why needed?**: Tube IMU outputs gyroscope in deg/s while Aqua outputs in rad/s (standard ROS convention)
- **Applied during extraction**: Conversion happens as messages are read from the database

---

## 7. Plot Synchronized Gyroscope Data with Cross-Axis Comparison

### `7_plot_sync_gyro.py`

**Purpose:** Plots synchronized gyroscope data from both IMUs with cross-axis comparison and correlation analysis. Verifies that the time synchronization was successful.

**Input:**
- `sync_data_csv/a6_imu_filtered_data.csv`
- `sync_data_csv/tube1_imu_data.csv`

**Output:** `sync_data_csv/synchronized_gyro_plot.png`

**Features:**
- **Timestamp matching**: Uses `pandas.merge_asof` with 10 ms tolerance to align samples
- **Cross-axis comparison**: Three subplots showing the expected axis mappings:
  1. Aqua Gyro X vs Tube Gyro Y
  2. Aqua Gyro Y vs Tube Gyro X
  3. Aqua Gyro Z vs Tube Gyro Z
- **Correlation analysis**: Computes Pearson correlation coefficients for each axis pair
- **Visual alignment**: Overlays signals to verify time synchronization quality
- **High-quality output**: 150 DPI PNG with grid, legends, and clear labeling

**Why Cross-Axis Comparison?**
The Aqua and Tube platforms have different IMU sensor orientations:
- Aqua X-axis corresponds to Tube Y-axis
- Aqua Y-axis corresponds to Tube X-axis  
- Aqua Z-axis corresponds to Tube Z-axis

High correlation (>0.8) in these cross-axis pairs confirms proper synchronization.

**Usage:**
```bash
python3 plot_sync_gyro.py
```

**Expected Output:**
```
Loading data...
  Aqua:  133,134 samples, 1331.27 s
  Tube:  186,523 samples, 1331.26 s
  Matched: 71,320 samples

Plot saved to: sync_data_csv/synchronized_gyro_plot.png

Correlation Analysis:
  Aqua Gyro X vs Tube Gyro Y: 0.9832
  Aqua Gyro Y vs Tube Gyro X: -0.9914
  Aqua Gyro Z vs Tube Gyro Z: 0.9897
```

**Interpreting Results:**

**Excellent Synchronization (Example Above):**
- ✅ **Correlation > 0.95**: Very high correlation indicates excellent time alignment
- ✅ **Aqua Y vs Tube X = -0.99**: Negative correlation indicates opposite rotation direction (expected based on sensor mounting)
- ✅ **71,320 matched samples**: Good timestamp alignment within 10 ms tolerance
- ✅ **Visual overlay**: Peaks and valleys align perfectly in the plot

**Good Synchronization:**
- ✅ Correlation > 0.80
- ✅ Minimal visible lag between signals
- ✅ Matching peaks and valleys

**Poor Synchronization:**
- ❌ Correlation < 0.50
- ❌ Visible time lag or phase shift
- ❌ Misaligned peaks and valleys
- ❌ Low number of matched samples

**Troubleshooting Low Correlation:**
1. Check that you extracted from `synchronized_merge_bag` (not individual bags)
2. Verify `apply_time_offset.py` ran successfully with correct offset (3.856250 s)
3. Ensure Tube gyro was converted from deg/s to rad/s
4. Check that both CSV files are from the same synchronized bag

**When to use:** After extracting CSV files from the synchronized bag to verify the time synchronization quality and confirm proper sensor alignment.

---