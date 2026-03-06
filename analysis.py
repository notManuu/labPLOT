import pandas as pd
import numpy as np
from scipy.signal import savgol_filter, find_peaks
from scipy.fft import fft, fftfreq
from scipy.integrate import cumulative_trapezoid

def get_summary_statistics(df):
    return df.describe()

def apply_savgol_filter(series, window_length=11, polyorder=2):
    if len(series) < window_length:
        return series
    if window_length % 2 == 0:
        window_length += 1
    try:
        smoothed_data = savgol_filter(series.dropna(), window_length, polyorder)
        return pd.Series(index=series.dropna().index, data=smoothed_data)
    except Exception:
        return series

def compute_fft(time_series, amplitude_series):
    try:
        N = len(time_series)
        dt = np.mean(np.diff(time_series))
        yf = fft(amplitude_series.values)
        xf = fftfreq(N, dt)[:N//2]
        magnitude = 2.0/N * np.abs(yf[0:N//2])
        return pd.DataFrame({'Frecuencia (Hz)': xf, 'Magnitud': magnitude})
    except Exception:
        return None

def find_signal_peaks(series, threshold=None):
    try:
        peaks, _ = find_peaks(np.abs(series), height=threshold)
        return peaks
    except Exception:
        return []

def calculate_power(series_v, series_i):
    return series_v * series_i

def calculate_energy(time_series, power_series):
    try:
        energy_array = cumulative_trapezoid(power_series, x=time_series, initial=0)
        energy_series = pd.Series(index=time_series.index, data=energy_array)
        total_energy = energy_array[-1]
        return energy_series, total_energy
    except Exception:
        return None, 0