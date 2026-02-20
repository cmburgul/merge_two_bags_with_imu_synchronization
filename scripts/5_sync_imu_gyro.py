#!/usr/bin/env python3
"""
Synchronize gyroscope data from two IMUs (A6 and Tube1) using cross-correlation.

Axis mapping (sign auto-detected):
  - A6 Gyro X  <-->  ±Tube1 Gyro Y
  - A6 Gyro Y  <-->  ±Tube1 Gyro X   (typically -1)
  - A6 Gyro Z  <-->  ±Tube1 Gyro Z

The script:
  1. Loads both CSVs and builds high-precision ROS timestamps.
  2. Resamples both signals to a common uniform grid (200 Hz) for correlation.
  3. Bandpass-filters to isolate rotation dynamics and suppress drift/noise.
  4. Computes cross-correlation on each axis pair (auto-detecting sign) to find lag.
  5. Uses gyroscope magnitude as an additional correlation channel.
  6. Reports the optimal lag per pair and the consensus lag (corr²-weighted).
  7. Applies the lag, interpolates Tube1 data onto the A6 time grid.
  8. Saves synchronized CSV and generates sign-corrected verification plots.
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import signal, interpolate
from pathlib import Path

# ──────────────────────────────────────────────────────────────────────
# Configuration
# ──────────────────────────────────────────────────────────────────────
BASE_DIR = Path('/media/cmb/WorkingData1/Barbados_2026/2026-01-27-folkestone-calibration/merge_files') / 'imu_data_csv'
A6_CSV = BASE_DIR / 'a6_imu_filtered_data.csv'
TUBE_CSV = BASE_DIR / 'tube1_imu_data.csv'
OUTPUT_DIR = BASE_DIR

# Uniform resample rate for cross-correlation (Hz)
RESAMPLE_HZ = 200

# Bandpass filter parameters (Hz) – isolate rotation dynamics
BANDPASS_LOW = 0.5
BANDPASS_HIGH = 40.0
BANDPASS_ORDER = 4


def load_imu(csv_path: Path) -> pd.DataFrame:
    """Load an IMU CSV and add a high-precision 'time' column (seconds)."""
    df = pd.read_csv(csv_path)
    df['time'] = df['timestamp_sec'].astype(np.float64) + df['timestamp_nsec'].astype(np.float64) / 1e9
    df = df.sort_values('time').reset_index(drop=True)
    return df


def resample_uniform(time: np.ndarray, values: np.ndarray, fs: float,
                     t_start: float, t_end: float) -> tuple:
    """Resample an irregularly-sampled signal onto a uniform grid."""
    n_samples = int((t_end - t_start) * fs) + 1
    t_uniform = np.linspace(t_start, t_end, n_samples)
    interp_fn = interpolate.interp1d(time, values, kind='linear',
                                      bounds_error=False, fill_value=np.nan)
    return t_uniform, interp_fn(t_uniform)


def bandpass_filter(data: np.ndarray, fs: float, low: float, high: float,
                    order: int = 4) -> np.ndarray:
    """Apply a zero-phase Butterworth bandpass filter, handling NaN edges."""
    valid = ~np.isnan(data)
    if valid.sum() < 3 * order:
        return data

    valid_idx = np.where(valid)[0]
    i_start, i_end = valid_idx[0], valid_idx[-1] + 1

    nyq = fs / 2.0
    low_n = max(low / nyq, 1e-6)
    high_n = min(high / nyq, 0.9999)

    sos = signal.butter(order, [low_n, high_n], btype='band', output='sos')

    filtered = data.copy()
    segment = data[i_start:i_end].copy()

    # Fill interior NaNs by linear interpolation so the filter can run
    nans = np.isnan(segment)
    if nans.any():
        x = np.arange(len(segment))
        segment[nans] = np.interp(x[nans], x[~nans], segment[~nans])

    filtered[i_start:i_end] = signal.sosfiltfilt(sos, segment)
    filtered[:i_start] = np.nan
    filtered[i_end:] = np.nan

    return filtered


def cross_correlate_find_lag(sig_a: np.ndarray, sig_b: np.ndarray,
                              fs: float, search_window_sec: float = 120.0,
                              try_both_signs: bool = True) -> tuple:
    """
    Find the time lag between sig_a and sig_b using normalized cross-correlation.

    Returns (lag_seconds, correlation_value, best_sign, lags_array, corr_array).
    Positive lag means sig_b should be shifted forward by that many seconds
    to align with sig_a.
    best_sign is +1 or -1 indicating whether sig_b needed inversion.
    """
    valid = ~(np.isnan(sig_a) | np.isnan(sig_b))
    sa = sig_a.copy()
    sb = sig_b.copy()
    sa[~valid] = 0.0
    sb[~valid] = 0.0

    sa = sa - np.nanmean(sa[valid])
    sb = sb - np.nanmean(sb[valid])

    corr = signal.correlate(sa, sb, mode='full', method='fft')
    lags_samples = np.arange(-(len(sb) - 1), len(sa))
    lags_seconds = lags_samples / fs

    norm = np.sqrt(np.sum(sa ** 2) * np.sum(sb ** 2))
    if norm > 0:
        corr = corr / norm

    mask = np.abs(lags_seconds) <= search_window_sec
    corr_window = corr[mask]
    lags_window = lags_seconds[mask]

    # Find best positive peak (same-sign correlation)
    best_pos_idx = np.argmax(corr_window)
    best_pos_corr = corr_window[best_pos_idx]

    if try_both_signs:
        # Also check for anti-correlation (inverted signal)
        best_neg_idx = np.argmin(corr_window)
        best_neg_corr = -corr_window[best_neg_idx]

        if best_neg_corr > best_pos_corr:
            best_idx = best_neg_idx
            best_sign = -1
            best_corr = best_neg_corr
            corr_display = -corr_window
        else:
            best_idx = best_pos_idx
            best_sign = +1
            best_corr = best_pos_corr
            corr_display = corr_window
    else:
        best_idx = best_pos_idx
        best_sign = +1
        best_corr = best_pos_corr
        corr_display = corr_window

    # Sub-sample parabolic (quadratic) refinement
    c = corr_display
    if 0 < best_idx < len(c) - 1:
        y_m1 = c[best_idx - 1]
        y_0 = c[best_idx]
        y_p1 = c[best_idx + 1]
        denom = 2.0 * (2.0 * y_0 - y_m1 - y_p1)
        if abs(denom) > 1e-12:
            delta = (y_m1 - y_p1) / denom
            best_lag = lags_window[best_idx] + delta / fs
        else:
            best_lag = lags_window[best_idx]
    else:
        best_lag = lags_window[best_idx]

    return best_lag, best_corr, best_sign, lags_window, corr_display


def main():
    # ── Load data ─────────────────────────────────────────────────────
    print("Loading IMU data...")
    df_a6 = load_imu(A6_CSV)
    df_tube = load_imu(TUBE_CSV)

    print(f"  A6  : {len(df_a6):>8,} samples | "
          f"t=[{df_a6['time'].min():.3f}, {df_a6['time'].max():.3f}]")
    print(f"  Tube: {len(df_tube):>8,} samples | "
          f"t=[{df_tube['time'].min():.3f}, {df_tube['time'].max():.3f}]")

    # ── Determine overlapping time window ─────────────────────────────
    t_overlap_start = max(df_a6['time'].min(), df_tube['time'].min())
    t_overlap_end = min(df_a6['time'].max(), df_tube['time'].max())
    overlap_dur = t_overlap_end - t_overlap_start
    print(f"\n  Overlap window: {overlap_dur:.2f} seconds "
          f"[{t_overlap_start:.3f} .. {t_overlap_end:.3f}]")

    if overlap_dur < 10:
        raise RuntimeError("Less than 10 s overlap – cannot synchronize.")

    # ── Resample both onto a common uniform grid ──────────────────────
    t_global_start = min(df_a6['time'].min(), df_tube['time'].min())
    t_global_end = max(df_a6['time'].max(), df_tube['time'].max())

    print(f"\n  Resampling to {RESAMPLE_HZ} Hz uniform grid "
          f"[{t_global_start:.3f} .. {t_global_end:.3f}]...")

    t_uni, a6_gx = resample_uniform(df_a6['time'].values, df_a6['gyro_x'].values,
                                     RESAMPLE_HZ, t_global_start, t_global_end)
    _, a6_gy = resample_uniform(df_a6['time'].values, df_a6['gyro_y'].values,
                                 RESAMPLE_HZ, t_global_start, t_global_end)
    _, a6_gz = resample_uniform(df_a6['time'].values, df_a6['gyro_z'].values,
                                 RESAMPLE_HZ, t_global_start, t_global_end)

    _, tube_gy = resample_uniform(df_tube['time'].values, df_tube['gyro_y'].values,
                                   RESAMPLE_HZ, t_global_start, t_global_end)
    _, tube_gx = resample_uniform(df_tube['time'].values, df_tube['gyro_x'].values,
                                   RESAMPLE_HZ, t_global_start, t_global_end)
    _, tube_gz = resample_uniform(df_tube['time'].values, df_tube['gyro_z'].values,
                                   RESAMPLE_HZ, t_global_start, t_global_end)

    # ── Bandpass filter for correlation ────────────────────────────────
    print(f"\n  Bandpass filtering [{BANDPASS_LOW}–{BANDPASS_HIGH} Hz] for correlation...")
    a6_gx_f = bandpass_filter(a6_gx, RESAMPLE_HZ, BANDPASS_LOW, BANDPASS_HIGH, BANDPASS_ORDER)
    a6_gy_f = bandpass_filter(a6_gy, RESAMPLE_HZ, BANDPASS_LOW, BANDPASS_HIGH, BANDPASS_ORDER)
    a6_gz_f = bandpass_filter(a6_gz, RESAMPLE_HZ, BANDPASS_LOW, BANDPASS_HIGH, BANDPASS_ORDER)
    tube_gx_f = bandpass_filter(tube_gx, RESAMPLE_HZ, BANDPASS_LOW, BANDPASS_HIGH, BANDPASS_ORDER)
    tube_gy_f = bandpass_filter(tube_gy, RESAMPLE_HZ, BANDPASS_LOW, BANDPASS_HIGH, BANDPASS_ORDER)
    tube_gz_f = bandpass_filter(tube_gz, RESAMPLE_HZ, BANDPASS_LOW, BANDPASS_HIGH, BANDPASS_ORDER)

    # ── Gyro magnitude for additional axis-invariant correlation ───────
    a6_mag = np.sqrt(a6_gx_f**2 + a6_gy_f**2 + a6_gz_f**2)
    tube_mag = np.sqrt(tube_gx_f**2 + tube_gy_f**2 + tube_gz_f**2)

    # ── Cross-correlation for each axis pair (auto-detect sign) ───────
    pairs = [
        ("A6_GX vs Tube_GY", a6_gx_f, tube_gy_f),
        ("A6_GY vs Tube_GX", a6_gy_f, tube_gx_f),
        ("A6_GZ vs Tube_GZ", a6_gz_f, tube_gz_f),
        ("Gyro Magnitude",    a6_mag,  tube_mag),
    ]

    print("\n  Cross-correlation results (positive lag = Tube ahead of A6):")
    print("  " + "-" * 74)

    lags_all = []
    corrs_all = []
    signs_all = []
    xcorr_data = []

    for name, sig_a, sig_b in pairs:
        is_mag = ("Magnitude" in name)
        lag, corr_val, best_sign, lags_arr, corr_arr = cross_correlate_find_lag(
            sig_a, sig_b, RESAMPLE_HZ, search_window_sec=120.0,
            try_both_signs=not is_mag
        )
        lags_all.append(lag)
        corrs_all.append(corr_val)
        signs_all.append(best_sign)
        xcorr_data.append((name, lags_arr, corr_arr))
        sign_str = f"(sign={best_sign:+d})" if not is_mag else ""
        print(f"    {name:25s}  lag = {lag:+10.4f} s   corr = {corr_val:.6f}  {sign_str}")

    # ── Consensus lag (corr²-weighted) ─────────────────────────────────
    CORR_THRESHOLD = 0.3
    hq_mask = np.array(corrs_all) >= CORR_THRESHOLD
    hq_lags = np.array(lags_all)[hq_mask]
    hq_corrs = np.array(corrs_all)[hq_mask]

    if len(hq_lags) == 0:
        best_idx = np.argmax(corrs_all)
        consensus_lag = lags_all[best_idx]
        print(f"\n  WARNING: No pair exceeded correlation threshold {CORR_THRESHOLD}.")
        print(f"  Using best pair: lag = {consensus_lag:+.4f} s  "
              f"(corr = {corrs_all[best_idx]:.6f})")
    else:
        weights = hq_corrs**2 / (hq_corrs**2).sum()
        consensus_lag = np.average(hq_lags, weights=weights)
        print(f"\n  High-quality pairs (corr >= {CORR_THRESHOLD}): {hq_mask.sum()} / {len(lags_all)}")
        print(f"  Consensus lag (weighted by corr²): {consensus_lag:+.4f} s  "
              f"({consensus_lag * 1000:+.1f} ms)")
        if len(hq_lags) > 1:
            print(f"  Lag spread (HQ pairs): {(hq_lags.max() - hq_lags.min()) * 1000:.1f} ms")

    # Axis-pair signs from correlation analysis
    sign_gx_tubeGY = signs_all[0]
    sign_gy_tubeGX = signs_all[1]
    sign_gz_tubeGZ = signs_all[2]

    print(f"\n  Detected axis signs:")
    print(f"    A6_GX <-> {sign_gx_tubeGY:+d} * Tube_GY")
    print(f"    A6_GY <-> {sign_gy_tubeGX:+d} * Tube_GX")
    print(f"    A6_GZ <-> {sign_gz_tubeGZ:+d} * Tube_GZ")

    # ── Save time offset CSV for merge_bags.py ───────────────────────
    # merge_bags.py subtracts the offset from Tube timestamps,
    # so offset = -consensus_lag  (consensus_lag is added to Tube here)
    offset_seconds = -consensus_lag
    offset_total_ns = round(offset_seconds * 1e9)
    offset_sec = int(offset_total_ns // 1_000_000_000)
    offset_nsec = int(offset_total_ns % 1_000_000_000)

    offset_csv_path = OUTPUT_DIR / 'time_offset.csv'

    # Determine which bag is lagging
    if offset_seconds > 0:
        lagging_bag = 'Aqua'
        leading_bag = 'Tube'
    elif offset_seconds < 0:
        lagging_bag = 'Tube'
        leading_bag = 'Aqua'
    else:
        lagging_bag = 'neither'
        leading_bag = 'neither'

    relationship = (
        f"Tube clock is {abs(offset_seconds):.6f} s ahead of Aqua"
        if offset_seconds > 0 else
        f"Aqua clock is {abs(offset_seconds):.6f} s ahead of Tube"
        if offset_seconds < 0 else
        "Clocks are already synchronized"
    )

    offset_df = pd.DataFrame([{
        'offset_sec': offset_sec,
        'offset_nsec': offset_nsec,
        'offset_total_sec': offset_seconds,
        'lagging_bag': lagging_bag,
        'leading_bag': leading_bag,
        'relationship': relationship,
        'consensus_lag_sec': consensus_lag,
        'best_correlation': max(corrs_all),
        'num_hq_pairs': int(hq_mask.sum()),
        'description': f'Subtract offset from {leading_bag} timestamps to align with {lagging_bag}',
    }])
    offset_df.to_csv(offset_csv_path, index=False)
    print(f"\n  Time offset for bag merging:")
    print(f"    {relationship}")
    print(f"    lagging bag = {lagging_bag}")
    print(f"    offset_sec  = {offset_sec}")
    print(f"    offset_nsec = {offset_nsec}")
    print(f"    total       = {offset_seconds:+.9f} s")
    print(f"    Saved: {offset_csv_path}")

    # ── Apply lag: shift Tube1 timestamps ─────────────────────────────
    df_tube['time_synced'] = df_tube['time'] + consensus_lag

    # ── Interpolate Tube data onto A6 time grid ───────────────────────
    print("\n  Interpolating Tube1 data onto A6 time grid...")

    t_sync_start = max(df_a6['time'].min(), df_tube['time_synced'].min())
    t_sync_end = min(df_a6['time'].max(), df_tube['time_synced'].max())

    mask_a6 = (df_a6['time'] >= t_sync_start) & (df_a6['time'] <= t_sync_end)
    df_a6_sync = df_a6.loc[mask_a6].copy().reset_index(drop=True)

    tube_cols = ['gyro_x', 'gyro_y', 'gyro_z', 'accel_x', 'accel_y', 'accel_z']
    tube_interps = {}
    for col in tube_cols:
        tube_interps[col] = interpolate.interp1d(
            df_tube['time_synced'].values, df_tube[col].values,
            kind='linear', bounds_error=False, fill_value=np.nan
        )

    sync_data = {
        'time': df_a6_sync['time'].values,
        'time_from_start': df_a6_sync['time'].values - df_a6_sync['time'].values[0],
        'a6_gyro_x': df_a6_sync['gyro_x'].values,
        'a6_gyro_y': df_a6_sync['gyro_y'].values,
        'a6_gyro_z': df_a6_sync['gyro_z'].values,
        'a6_accel_x': df_a6_sync['accel_x'].values,
        'a6_accel_y': df_a6_sync['accel_y'].values,
        'a6_accel_z': df_a6_sync['accel_z'].values,
    }
    for col in tube_cols:
        sync_data[f'tube_{col}'] = tube_interps[col](df_a6_sync['time'].values)

    df_sync = pd.DataFrame(sync_data)
    df_sync.dropna(inplace=True)
    df_sync.reset_index(drop=True, inplace=True)

    print(f"  Synchronized samples: {len(df_sync):,}")
    print(f"  Duration: {df_sync['time_from_start'].max():.2f} s")

    # ── Post-sync correlation quality ─────────────────────────────────
    print("\n  Post-sync Pearson correlation (sign-corrected):")
    axis_pairs_qa = [
        ('a6_gyro_x', 'tube_gyro_y', 'A6_GX vs Tube_GY', sign_gx_tubeGY),
        ('a6_gyro_y', 'tube_gyro_x', 'A6_GY vs Tube_GX', sign_gy_tubeGX),
        ('a6_gyro_z', 'tube_gyro_z', 'A6_GZ vs Tube_GZ', sign_gz_tubeGZ),
    ]
    for a6_col, tube_col, label, s in axis_pairs_qa:
        r = np.corrcoef(df_sync[a6_col].values, s * df_sync[tube_col].values)[0, 1]
        rmse = np.sqrt(np.mean((df_sync[a6_col].values - s * df_sync[tube_col].values) ** 2))
        print(f"    {label:25s}  r = {r:+.4f}   RMSE = {rmse:.4f} rad/s")

    # ── Save synchronized CSV ─────────────────────────────────────────
    csv_out = OUTPUT_DIR / 'synchronized_imu_data.csv'
    df_sync.to_csv(csv_out, index=False)
    print(f"\n  Saved: {csv_out}")

    # ── Plot 1: Cross-correlation peaks ───────────────────────────────
    n_pairs = len(xcorr_data)
    fig_xcorr, axes_xc = plt.subplots(n_pairs, 1, figsize=(14, 3 * n_pairs), sharex=True)
    fig_xcorr.suptitle('Cross-Correlation – Time Lag Detection  (bandpass-filtered)',
                       fontsize=15, fontweight='bold')

    for i, (name, lags_arr, corr_arr) in enumerate(xcorr_data):
        axes_xc[i].plot(lags_arr, corr_arr, linewidth=0.6, color='steelblue')
        axes_xc[i].axvline(lags_all[i], color='red', linestyle='--', linewidth=1.2,
                           label=f'Best lag = {lags_all[i]:+.4f} s  (r={corrs_all[i]:.4f})')
        axes_xc[i].axvline(consensus_lag, color='green', linestyle=':', linewidth=1.2,
                           label=f'Consensus = {consensus_lag:+.4f} s')
        axes_xc[i].set_ylabel('Normalized\nCorrelation', fontsize=10)
        sign_note = f"  [sign={signs_all[i]:+d}]" if i < 3 else ""
        axes_xc[i].set_title(f'{name}{sign_note}', fontsize=11)
        axes_xc[i].legend(fontsize=9)
        axes_xc[i].grid(True, alpha=0.3)

    axes_xc[-1].set_xlabel('Lag (seconds)', fontsize=11)
    plt.tight_layout()
    xcorr_path = OUTPUT_DIR / 'sync_cross_correlation.png'
    fig_xcorr.savefig(xcorr_path, dpi=150, bbox_inches='tight')
    print(f"  Saved: {xcorr_path}")

    # ── Plot 2: Synchronized overlay (sign-corrected) ─────────────────
    t_plot = df_sync['time_from_start'].values

    fig_sync, axes_s = plt.subplots(3, 1, figsize=(16, 11), sharex=True)
    fig_sync.suptitle(
        f'Synchronized Gyroscope Data  (lag applied: {consensus_lag * 1000:+.1f} ms)',
        fontsize=15, fontweight='bold'
    )

    pair_labels = [
        ('a6_gyro_x', 'tube_gyro_y', 'A6 Gyro X', 'Tube Gyro Y', sign_gx_tubeGY),
        ('a6_gyro_y', 'tube_gyro_x', 'A6 Gyro Y', 'Tube Gyro X', sign_gy_tubeGX),
        ('a6_gyro_z', 'tube_gyro_z', 'A6 Gyro Z', 'Tube Gyro Z', sign_gz_tubeGZ),
    ]

    colors_a6 = ['#1f77b4', '#ff7f0e', '#2ca02c']
    colors_tube = ['#d62728', '#9467bd', '#8c564b']

    for i, (a6_col, tube_col, a6_label, tube_label, s) in enumerate(pair_labels):
        sign_prefix = f"{s:+d}×" if s == -1 else ""
        axes_s[i].plot(t_plot, df_sync[a6_col], linewidth=0.7,
                       color=colors_a6[i], alpha=0.85, label=a6_label)
        axes_s[i].plot(t_plot, s * df_sync[tube_col], linewidth=0.7,
                       color=colors_tube[i], alpha=0.85,
                       label=f'{sign_prefix}{tube_label}')
        axes_s[i].set_ylabel('Angular vel.\n(rad/s)', fontsize=10)
        axes_s[i].set_title(f'{a6_label}  vs  {sign_prefix}{tube_label}', fontsize=11)
        axes_s[i].legend(fontsize=9, loc='upper right')
        axes_s[i].grid(True, alpha=0.3)

    axes_s[-1].set_xlabel('Time from start (seconds)', fontsize=11)
    plt.tight_layout()
    sync_path = OUTPUT_DIR / 'sync_gyro_overlay.png'
    fig_sync.savefig(sync_path, dpi=150, bbox_inches='tight')
    print(f"  Saved: {sync_path}")

    # ── Plot 3: Zoomed-in view (first 30 s of overlap) ────────────────
    fig_zoom, axes_z = plt.subplots(3, 1, figsize=(16, 11), sharex=True)
    fig_zoom.suptitle(
        f'Synchronized Gyro – Zoomed (first 30 s)  |  lag = {consensus_lag * 1000:+.1f} ms',
        fontsize=15, fontweight='bold'
    )

    zoom_mask = t_plot <= 30.0

    for i, (a6_col, tube_col, a6_label, tube_label, s) in enumerate(pair_labels):
        sign_prefix = f"{s:+d}×" if s == -1 else ""
        axes_z[i].plot(t_plot[zoom_mask], df_sync[a6_col].values[zoom_mask],
                       linewidth=1.0, color=colors_a6[i], alpha=0.85, label=a6_label)
        axes_z[i].plot(t_plot[zoom_mask], (s * df_sync[tube_col]).values[zoom_mask],
                       linewidth=1.0, color=colors_tube[i], alpha=0.85,
                       label=f'{sign_prefix}{tube_label}')
        axes_z[i].set_ylabel('Angular vel.\n(rad/s)', fontsize=10)
        axes_z[i].set_title(f'{a6_label}  vs  {sign_prefix}{tube_label}', fontsize=11)
        axes_z[i].legend(fontsize=9, loc='upper right')
        axes_z[i].grid(True, alpha=0.3)

    axes_z[-1].set_xlabel('Time from start (seconds)', fontsize=11)
    plt.tight_layout()
    zoom_path = OUTPUT_DIR / 'sync_gyro_zoomed_30s.png'
    fig_zoom.savefig(zoom_path, dpi=150, bbox_inches='tight')
    print(f"  Saved: {zoom_path}")

    print("\n  Done!")


if __name__ == '__main__':
    main()
