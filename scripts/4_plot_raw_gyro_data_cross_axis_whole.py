#!/usr/bin/env python3

import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

def plot_gyro_data():
    """Plot gyroscope data from both IMU topics."""
    
    # Load CSV files
    tube1_csv = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/merge_files') / 'imu_data_csv' / 'tube1_imu_data.csv'
    a6_csv = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/merge_files') / 'imu_data_csv' / 'a6_imu_filtered_data.csv'
    # Output path for the plot
    output_path = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/merge_files') / 'imu_data_csv' / 'gyro_cross_axis_unsync_comparison.png'
    
    print("Loading data...")
    df_tube1 = pd.read_csv(tube1_csv)
    df_a6 = pd.read_csv(a6_csv)
    
    # Create combined timestamp in seconds
    df_tube1['time'] = df_tube1['timestamp_sec'] + df_tube1['timestamp_nsec'] / 1e9
    df_a6['time'] = df_a6['timestamp_sec'] + df_a6['timestamp_nsec'] / 1e9
    
    # Normalize time to start from 0
    df_tube1['time'] = df_tube1['time'] - df_tube1['time'].min()
    df_a6['time'] = df_a6['time'] - df_a6['time'].min()
    
    print(f"Tube1 IMU: {len(df_tube1)} samples")
    print(f"A6 IMU: {len(df_a6)} samples")
    
    # Create figure with 3 subplots
    fig, axes = plt.subplots(3, 1, figsize=(14, 10))
    fig.suptitle('IMU Gyroscope Data Comparison', fontsize=16, fontweight='bold')
    
    # Plot Aqua gyro_x with Tube gyro_y
    axes[0].plot(df_tube1['time'], df_tube1['gyro_y'], label='Tube Gyro Y', alpha=0.8, linewidth=0.5,  color='#1f77b4')
    axes[0].plot(df_a6['time'], df_a6['gyro_x'], label='Aqua Gyro X', alpha=0.8, linewidth=0.5, color='#ff7f0e')
    axes[0].set_ylabel('Angular Velocity (rad/s)', fontsize=11, fontweight='bold')
    axes[0].legend(loc='upper right')
    axes[0].grid(True, alpha=0.3)
    axes[0].set_title('Aqua Gyro X vs Tube Gyro Y', fontsize=12)
    
    # Plot gyro_y
    axes[1].plot(df_tube1['time'], df_tube1['gyro_x'], label='Tube Gyro X', alpha=0.8, linewidth=0.5, color='#2ca02c')
    axes[1].plot(df_a6['time'], df_a6['gyro_y'], label='Aqua Gyro Y', alpha=0.8, linewidth=0.5, color='#d62728')
    axes[1].set_ylabel('Angular Velocity (rad/s)', fontsize=11, fontweight='bold')
    axes[1].legend(loc='upper right')
    axes[1].grid(True, alpha=0.3)
    axes[1].set_title('Aqua Gyro Y vs Tube Gyro X', fontsize=12)
    
    # Plot gyro_z
    axes[2].plot(df_tube1['time'], df_tube1['gyro_z'], label='Tube Gyro Z', alpha=0.8, linewidth=0.5, color='#9467bd')
    axes[2].plot(df_a6['time'], df_a6['gyro_z'], label='Aqua Gyro Z', alpha=0.8, linewidth=0.5, color='#8c564b')
    axes[2].set_ylabel('Angular Velocity (rad/s)', fontsize=11, fontweight='bold')
    axes[2].set_xlabel('Time (seconds)', fontsize=11, fontweight='bold')
    axes[2].legend(loc='upper right')
    axes[2].grid(True, alpha=0.3)
    axes[2].set_title('Aqua Gyro Z vs Tube Gyro Z', fontsize=12)
    
    plt.tight_layout()
    
    # Save figure
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    print(f"\nPlot saved to: {output_path}")
    
    plt.show()

if __name__ == '__main__':
    plot_gyro_data()
