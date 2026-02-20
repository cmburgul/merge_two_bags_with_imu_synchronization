#!/usr/bin/env python3

import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
import numpy as np

def match_timestamps_and_plot():
    """Match timestamps between Aqua and Tube IMU data and create comparison plots."""
    
    # Load CSV files
    tube1_csv = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/merge_files') / 'imu_data_csv' / 'tube1_imu_data.csv'
    a6_csv = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/merge_files') / 'imu_data_csv' / 'a6_imu_filtered_data.csv'
    # Output path for the plot
    output_path = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/merge_files') / 'imu_data_csv' / 'gyro_cross_axis_unsync_comparison.png'
    
    print("Loading data...")
    df_tube1 = pd.read_csv(tube1_csv)
    df_a6 = pd.read_csv(a6_csv)
    
    # Create combined timestamp in nanoseconds for precise matching
    df_tube1['timestamp_ns'] = df_tube1['timestamp_sec'] * 1e9 + df_tube1['timestamp_nsec']
    df_a6['timestamp_ns'] = df_a6['timestamp_sec'] * 1e9 + df_a6['timestamp_nsec']
    
    # Sort by timestamp
    df_tube1 = df_tube1.sort_values('timestamp_ns').reset_index(drop=True)
    df_a6 = df_a6.sort_values('timestamp_ns').reset_index(drop=True)
    
    print(f"Tube1 IMU: {len(df_tube1)} samples")
    print(f"A6 IMU: {len(df_a6)} samples")
    print(f"\nTube1 time range: {df_tube1['timestamp_ns'].min():.0f} to {df_tube1['timestamp_ns'].max():.0f}")
    print(f"A6 time range: {df_a6['timestamp_ns'].min():.0f} to {df_a6['timestamp_ns'].max():.0f}")
    
    # Merge dataframes based on nearest timestamp (within tolerance)
    # Using merge_asof for time-series data alignment
    print("\nMatching timestamps...")
    merged_df = pd.merge_asof(
        df_a6.sort_values('timestamp_ns'),
        df_tube1.sort_values('timestamp_ns'),
        on='timestamp_ns',
        direction='nearest',
        tolerance=50_000_000,  # 50ms tolerance
        suffixes=('_a6', '_tube1')
    )
    
    # Remove rows where no match was found
    merged_df = merged_df.dropna()
    
    print(f"Matched samples: {len(merged_df)}")
    
    if len(merged_df) == 0:
        print("ERROR: No matching timestamps found!")
        return
    
    # Create time in seconds for plotting (relative to start)
    merged_df['time'] = (merged_df['timestamp_ns'] - merged_df['timestamp_ns'].min()) / 1e9
    
    print(f"Time span: {merged_df['time'].max():.2f} seconds")
    
    # Create figure with 3 subplots
    fig, axes = plt.subplots(3, 1, figsize=(14, 12))
    fig.suptitle('IMU Gyroscope Cross-Axis Comparison (Timestamp Matched)', fontsize=16, fontweight='bold')
    
    # Subplot 1: Aqua gyro_x with Tube gyro_y
    axes[0].plot(merged_df['time'], merged_df['gyro_x_a6'], label='Aqua Gyro X', alpha=0.8, linewidth=0.8, color='#1f77b4')
    axes[0].plot(merged_df['time'], merged_df['gyro_y_tube1'], label='Tube Gyro Y', alpha=0.8, linewidth=0.8, color='#ff7f0e')
    axes[0].set_ylabel('Angular Velocity (rad/s)', fontsize=11, fontweight='bold')
    axes[0].legend(loc='upper right')
    axes[0].grid(True, alpha=0.3)
    axes[0].set_title('Aqua Gyro X vs Tube Gyro Y', fontsize=12)
    
    # Subplot 2: Aqua gyro_y with Tube gyro_x
    axes[1].plot(merged_df['time'], merged_df['gyro_y_a6'], label='Aqua Gyro Y', alpha=0.8, linewidth=0.8, color='#2ca02c')
    axes[1].plot(merged_df['time'], merged_df['gyro_x_tube1'], label='Tube Gyro X', alpha=0.8, linewidth=0.8, color='#d62728')
    axes[1].set_ylabel('Angular Velocity (rad/s)', fontsize=11, fontweight='bold')
    axes[1].legend(loc='upper right')
    axes[1].grid(True, alpha=0.3)
    axes[1].set_title('Aqua Gyro Y vs Tube Gyro X', fontsize=12)
    
    # Subplot 3: Aqua gyro_z with Tube gyro_z
    axes[2].plot(merged_df['time'], merged_df['gyro_z_a6'], label='Aqua Gyro Z', alpha=0.8, linewidth=0.8, color='#9467bd')
    axes[2].plot(merged_df['time'], merged_df['gyro_z_tube1'], label='Tube Gyro Z', alpha=0.8, linewidth=0.8, color='#8c564b')
    axes[2].set_ylabel('Angular Velocity (rad/s)', fontsize=11, fontweight='bold')
    axes[2].set_xlabel('Time (seconds)', fontsize=11, fontweight='bold')
    axes[2].legend(loc='upper right')
    axes[2].grid(True, alpha=0.3)
    axes[2].set_title('Aqua Gyro Z vs Tube Gyro Z', fontsize=12)
    
    plt.tight_layout()
    
    # Save figure
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    print(f"\nPlot saved to: {output_path}")
    
    # Calculate and print correlation statistics
    print("\nCorrelation Analysis:")
    print(f"  Aqua Gyro X vs Tube Gyro Y: {merged_df['gyro_x_a6'].corr(merged_df['gyro_y_tube1']):.4f}")
    print(f"  Aqua Gyro Y vs Tube Gyro X: {merged_df['gyro_y_a6'].corr(merged_df['gyro_x_tube1']):.4f}")
    print(f"  Aqua Gyro Z vs Tube Gyro Z: {merged_df['gyro_z_a6'].corr(merged_df['gyro_z_tube1']):.4f}")
    
    plt.show()

if __name__ == '__main__':
    match_timestamps_and_plot()
