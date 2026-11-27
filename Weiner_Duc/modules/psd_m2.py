"""
modules/psd_m2.py - Mốc M1/M2: Phân tích Coherence đa cảm biến & Phổ Welch PSD
"""
import numpy as np
import scipy.signal as signal
import config

def compute_sensor_coherence(df, fs=config.DEFAULT_FS, label=config.IDLE_LABEL):
    """
    M1: Tính Magnitude-Squared Coherence giữa 5 kênh cảm biến ở chế độ nghỉ (id0)
    để xác định tần số nhiễu chung (50Hz / nhiễu nguồn).
    """
    idle_df = df[df['label'] == label]
    sensors = config.SENSOR_COLS
    coherence_results = {}
    
    for i in range(len(sensors)):
        for j in range(i + 1, len(sensors)):
            s_i = idle_df[sensors[i]].values
            s_j = idle_df[sensors[j]].values
            f, Cxy = signal.coherence(s_i, s_j, fs=fs, nperseg=config.WELCH_NPERSEG)
            coherence_results[f"{sensors[i]}-{sensors[j]}"] = (f, Cxy)
            
    return coherence_results

def estimate_welch_psd(z, fs=config.DEFAULT_FS, nperseg=config.WELCH_NPERSEG):
    """
    M2: Ước lượng Mật độ phổ công suất (PSD) bằng phương pháp Welch (cửa sổ Hann).
    """
    z_zero = z - np.mean(z)
    f, Pxx = signal.welch(z_zero, fs=fs, window='hann', nperseg=nperseg, scaling='density')
    return f, Pxx