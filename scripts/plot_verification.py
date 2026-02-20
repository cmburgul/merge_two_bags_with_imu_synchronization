#!/usr/bin/env python3

"""
Verify synchronized gyroscope data from CSV.

Plots:
1. Aqua GyroX vs Tube GyroY
2. Aqua GyroZ vs Tube GyroZ  
3. Aqua GyroY vs Tube GyroX
"""

import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

def plot_synchronized_gyro(csv_file, output_file):
    """Plot gyroscope verification from synchronized CSV."""
    print(f"Reading: {csv_file}")
    
    # Read CSV
    df = pd.read_csv(csv_file)
    
    print(f"Data shape: {df.shape}")
    print(f"Columns: {df.columns.tolist()}")
    print(f"\nFirst few rows:")
    print(df.head())
    
    # Create figure with 3 subplots
    fig, axes = plt.subplots(3, 1, figsize=(14, 10))
    fig.suptitle('Synchronized Gyroscope Verification: Aqua vs Tube', fontsize=16, fontweight='bold')
    
    # Subplot 1: Aqua GyroX vs Tube GyroY
    ax1 = axes[0]
    ax1.plot(df['time_from_start'], df['a6_gyro_x'], 'b-', label='Aqua Gyro X', alpha=0.7, linewidth=0.8)
    ax1.plot(df['time_from_start'], df['tube_gyro_y'], 'r-', label='Tube Gyro Y', alpha=0.7, linewidth=0.8)
    ax1.set_xlabel('Time (s)')
    ax1.set_ylabel('Angular Velocity (rad/s)')
    ax1.set_title('Aqua Gyro X vs Tube Gyro Y')
    ax1.legend(loc='upper right')
    ax1.grid(True, alpha=0.3)
    
    # Subplot 2: Aqua GyroZ vs Tube GyroZ
    ax2 = axes[1]
    ax2.plot(df['time_from_start'], df['a6_gyro_z'], 'b-', label='Aqua Gyro Z', alpha=0.7, linewidth=0.8)
    ax2.plot(df['time_from_start'], df['tube_gyro_z'], 'r-', label='Tube Gyro Z', alpha=0.7, linewidth=0.8)
    ax2.set_xlabel('Time (s)')
    ax2.set_ylabel('Angular Velocity (rad/s)')
    ax2.set_title('Aqua Gyro Z vs Tube Gyro Z')
    ax2.legend(loc='upper right')
    ax2.grid(True, alpha=0.3)
    
    # Subplot 3: Aqua GyroY vs Tube GyroX
    ax3 = axes[2]
    ax3.plot(df['time_from_start'], df['a6_gyro_y'], 'b-', label='Aqua Gyro Y', alpha=0.7, linewidth=0.8)
    ax3.plot(df['time_from_start'], df['tube_gyro_x'], 'r-', label='Tube Gyro X', alpha=0.7, linewidth=0.8)
    ax3.set_xlabel('Time (s)')
    ax3.set_ylabel('Angular Velocity (rad/s)')
    ax3.set_title('Aqua Gyro Y vs Tube Gyro X')
    ax3.legend(loc='upper right')
    ax3.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    print(f"\nPlot saved to: {output_file}")
    plt.show()


def main():
    csv_file = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/merge_bags/imu_data_csv/synchronized_imu_data.csv')
    output_file = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/merge_bags/synchronized_verification_plot.png')
    
    if not csv_file.exists():
        print(f"ERROR: CSV file not found at {csv_file}")
        return
    
    print("="*70)
    print("Synchronized Gyroscope Verification from CSV")
    print("="*70)
    
    plot_synchronized_gyro(csv_file, output_file)
    
    print("\n" + "="*70)
    print("Verification complete!")
    print("="*70)


if __name__ == '__main__':
    main()
