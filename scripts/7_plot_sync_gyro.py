#!/usr/bin/env python3
"""
Plot gyroscope data from the synchronized merged bag CSV files.

Reads separate Aqua and Tube CSV files from sync_data_csv/ and creates
cross-axis comparison plots with correlation analysis.
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

DATA_DIR = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/merge_files') / 'sync_data_csv'


def load_imu(csv_path):
    """Load IMU CSV and compute time in seconds from start."""
    df = pd.read_csv(csv_path)
    df['time'] = df['timestamp_sec'] + df['timestamp_nsec'] / 1e9
    df['time'] = df['time'] - df['time'].min()
    return df


def main():
    a6_csv = DATA_DIR / 'a6_imu_filtered_data.csv'
    tube_csv = DATA_DIR / 'tube1_imu_data.csv'

    print("Loading data...")
    df_a6 = load_imu(a6_csv)
    df_tube = load_imu(tube_csv)

    print(f"  Aqua:  {len(df_a6):,} samples, {df_a6['time'].max():.2f} s")
    print(f"  Tube:  {len(df_tube):,} samples, {df_tube['time'].max():.2f} s")

    # Match timestamps using merge_asof (nearest within 10 ms)
    df_a6_sorted = df_a6.sort_values('time').reset_index(drop=True)
    df_tube_sorted = df_tube.sort_values('time').reset_index(drop=True)

    merged = pd.merge_asof(
        df_a6_sorted[['time', 'gyro_x', 'gyro_y', 'gyro_z']],
        df_tube_sorted[['time', 'gyro_x', 'gyro_y', 'gyro_z']],
        on='time',
        direction='nearest',
        tolerance=0.010,  # 10 ms
        suffixes=('_a6', '_tube')
    ).dropna()

    print(f"  Matched: {len(merged):,} samples")

    # ── Plot ──────────────────────────────────────────────────────────
    fig, axes = plt.subplots(3, 1, figsize=(14, 12))
    fig.suptitle('Synchronized IMU Gyroscope Cross-Axis Comparison',
                 fontsize=16, fontweight='bold')

    # Subplot 1: Aqua X vs Tube Y
    axes[0].plot(merged['time'], merged['gyro_x_a6'],
                 label='Aqua Gyro X', alpha=0.8, linewidth=0.8, color='#1f77b4')
    axes[0].plot(merged['time'], merged['gyro_y_tube'],
                 label='Tube Gyro Y', alpha=0.8, linewidth=0.8, color='#ff7f0e')
    axes[0].set_ylabel('Angular Velocity (rad/s)', fontsize=11, fontweight='bold')
    axes[0].legend(loc='upper right', fontsize=10)
    axes[0].grid(True, alpha=0.3)
    axes[0].set_title('Aqua Gyro X vs Tube Gyro Y', fontsize=12, fontweight='bold')

    # Subplot 2: Aqua Y vs Tube X
    axes[1].plot(merged['time'], merged['gyro_y_a6'],
                 label='Aqua Gyro Y', alpha=0.8, linewidth=0.8, color='#2ca02c')
    axes[1].plot(merged['time'], merged['gyro_x_tube'],
                 label='Tube Gyro X', alpha=0.8, linewidth=0.8, color='#d62728')
    axes[1].set_ylabel('Angular Velocity (rad/s)', fontsize=11, fontweight='bold')
    axes[1].legend(loc='upper right', fontsize=10)
    axes[1].grid(True, alpha=0.3)
    axes[1].set_title('Aqua Gyro Y vs Tube Gyro X', fontsize=12, fontweight='bold')

    # Subplot 3: Aqua Z vs Tube Z
    axes[2].plot(merged['time'], merged['gyro_z_a6'],
                 label='Aqua Gyro Z', alpha=0.8, linewidth=0.8, color='#9467bd')
    axes[2].plot(merged['time'], merged['gyro_z_tube'],
                 label='Tube Gyro Z', alpha=0.8, linewidth=0.8, color='#8c564b')
    axes[2].set_ylabel('Angular Velocity (rad/s)', fontsize=11, fontweight='bold')
    axes[2].set_xlabel('Time from Start (seconds)', fontsize=11, fontweight='bold')
    axes[2].legend(loc='upper right', fontsize=10)
    axes[2].grid(True, alpha=0.3)
    axes[2].set_title('Aqua Gyro Z vs Tube Gyro Z', fontsize=12, fontweight='bold')

    plt.tight_layout()

    output_path = DATA_DIR / 'synchronized_gyro_plot.png'
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    print(f"\nPlot saved to: {output_path}")

    # ── Correlation ───────────────────────────────────────────────────
    print("\nCorrelation Analysis:")
    print(f"  Aqua Gyro X vs Tube Gyro Y: {merged['gyro_x_a6'].corr(merged['gyro_y_tube']):.4f}")
    print(f"  Aqua Gyro Y vs Tube Gyro X: {merged['gyro_y_a6'].corr(merged['gyro_x_tube']):.4f}")
    print(f"  Aqua Gyro Z vs Tube Gyro Z: {merged['gyro_z_a6'].corr(merged['gyro_z_tube']):.4f}")

    plt.show()


if __name__ == '__main__':
    main()
