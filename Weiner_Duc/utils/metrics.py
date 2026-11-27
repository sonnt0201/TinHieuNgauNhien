"""
utils/metrics.py - Mô-đun tính các chỉ số đánh giá RMSE và SNR (M4)
"""
import numpy as np

def compute_rmse(x_true, x_est):
    """Tính Sai số căn quân phương (Root Mean Square Error)."""
    return np.sqrt(np.mean((x_true - x_est) ** 2))

def compute_snr_db(x_true, x_est):
    """Tính Tỷ số tín hiệu trên nhiễu (Signal-to-Noise Ratio) tính bằng dB."""
    p_signal = np.mean(x_true ** 2)
    p_noise = np.mean((x_true - x_est) ** 2)
    if p_noise == 0:
        return np.inf
    return 10.0 * np.log10(p_signal / p_noise)

def compute_metrics(x_true, x_est):
    """Trả về đồng thời cặp chỉ số (RMSE, SNR_dB)."""
    return compute_rmse(x_true, x_est), compute_snr_db(x_true, x_est)