#!/usr/bin/env python3

import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

def plot_gyro_separate():
    """Plot gyroscope data from both IMU topics in separate figures."""
    
    # Load CSV files
    tube1_csv = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/merge_files') / 'imu_data_csv' / 'tube1_imu_data.csv'
    a6_csv = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/merge_files') / 'imu_data_csv' / 'a6_imu_filtered_data.csv'
    
    print("Loading data...")
    df_tube1 = pd.read_csv(tube1_csv)
    df_a6 = pd.read_csv(a6_csv)
    
    # Create combined timestamp in seconds
    df_tube1['time'] = df_tube1['timestamp_sec'] + df_tube1['timestamp_nsec'] / 1e9
    df_a6['time'] = df_a6['timestamp_sec'] + df_a6['timestamp_nsec'] / 1e9
    
    # Normalize time to start from 0
    df_tube1['time'] = df_tube1['time'] - df_tube1['time'].min()
    df_a6['time'] = df_a6['time'] - df_a6['time'].min()
    
    print(f"Tube1 IMU: {len(df_tube1)} samples, Duration: {df_tube1['time'].max():.2f} seconds")
    print(f"A6 IMU: {len(df_a6)} samples, Duration: {df_a6['time'].max():.2f} seconds")
    
    # ===== TUBE1 IMU PLOT =====
    fig1, axes1 = plt.subplots(3, 1, figsize=(14, 10))
    fig1.suptitle('Tube1 IMU Gyroscope Data (/tube1/imu/data)', fontsize=16, fontweight='bold')
    
    # Plot gyro_x
    axes1[0].plot(df_tube1['time'], df_tube1['gyro_x'], color='#1f77b4', linewidth=0.8)
    axes1[0].set_ylabel('Gyro X (rad/s)', fontsize=11, fontweight='bold')
    axes1[0].grid(True, alpha=0.3)
    axes1[0].set_title('Angular Velocity - X Axis', fontsize=12)
    
    # Plot gyro_y
    axes1[1].plot(df_tube1['time'], df_tube1['gyro_y'], color='#ff7f0e', linewidth=0.8)
    axes1[1].set_ylabel('Gyro Y (rad/s)', fontsize=11, fontweight='bold')
    axes1[1].grid(True, alpha=0.3)
    axes1[1].set_title('Angular Velocity - Y Axis', fontsize=12)
    
    # Plot gyro_z
    axes1[2].plot(df_tube1['time'], df_tube1['gyro_z'], color='#2ca02c', linewidth=0.8)
    axes1[2].set_ylabel('Gyro Z (rad/s)', fontsize=11, fontweight='bold')
    axes1[2].set_xlabel('Time (seconds)', fontsize=11, fontweight='bold')
    axes1[2].grid(True, alpha=0.3)
    axes1[2].set_title('Angular Velocity - Z Axis', fontsize=12)
    
    plt.tight_layout()
    
    # Save tube1 figure
    output_path1 = Path(__file__).parent / 'imu_data_csv' / 'tube1_gyro_plot.png'
    fig1.savefig(output_path1, dpi=150, bbox_inches='tight')
    print(f"\nTube1 plot saved to: {output_path1}")
    
    
    # ===== A6 IMU PLOT =====
    fig2, axes2 = plt.subplots(3, 1, figsize=(14, 10))
    fig2.suptitle('Aqua (A6) IMU Gyroscope Data (/a6/imu/filtered_data)', fontsize=16, fontweight='bold')
    
    # Plot gyro_x
    axes2[0].plot(df_a6['time'], df_a6['gyro_x'], color='#1f77b4', linewidth=0.8)
    axes2[0].set_ylabel('Gyro X (rad/s)', fontsize=11, fontweight='bold')
    axes2[0].grid(True, alpha=0.3)
    axes2[0].set_title('Angular Velocity - X Axis', fontsize=12)
    
    # Plot gyro_y
    axes2[1].plot(df_a6['time'], df_a6['gyro_y'], color='#ff7f0e', linewidth=0.8)
    axes2[1].set_ylabel('Gyro Y (rad/s)', fontsize=11, fontweight='bold')
    axes2[1].grid(True, alpha=0.3)
    axes2[1].set_title('Angular Velocity - Y Axis', fontsize=12)
    
    # Plot gyro_z
    axes2[2].plot(df_a6['time'], df_a6['gyro_z'], color='#2ca02c', linewidth=0.8)
    axes2[2].set_ylabel('Gyro Z (rad/s)', fontsize=11, fontweight='bold')
    axes2[2].set_xlabel('Time (seconds)', fontsize=11, fontweight='bold')
    axes2[2].grid(True, alpha=0.3)
    axes2[2].set_title('Angular Velocity - Z Axis', fontsize=12)
    
    plt.tight_layout()
    
    # Save a6 figure
    output_path2 = Path(__file__).parent / 'imu_data_csv' / 'a6_gyro_plot.png'
    fig2.savefig(output_path2, dpi=150, bbox_inches='tight')
    print(f"A6 plot saved to: {output_path2}")
    
    plt.show()

if __name__ == '__main__':
    plot_gyro_separate()
