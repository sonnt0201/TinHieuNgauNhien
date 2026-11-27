"""
utils/data_loader.py - Đọc và tiền xử lý dữ liệu từ file CSV
"""
import pandas as pd
import numpy as np
import config

def load_sensor_csv(csv_path=config.DATA_PATH):
    """
    Đọc file CSV 7 cột: [timestamp, s1, s2, s3, s4, s5, label]
    Tự động tính tần số lấy mẫu fs dựa trên vi phân timestamp.
    """
    cols = ['timestamp'] + config.SENSOR_COLS + ['label']
    df = pd.read_csv(csv_path, header=None, names=cols)
    
    # Tính chu kỳ lấy mẫu trung bình dt (ms) -> fs (Hz)
    dt_ms = np.mean(np.diff(df['timestamp'].values))
    fs = 1000.0 / dt_ms if dt_ms > 0 else config.DEFAULT_FS
    
    print(f"[M1 Loader] Nạp thành công '{csv_path}' | Tổng số mẫu N = {len(df)} | fs = {fs:.2f} Hz")
    return df, fs

def extract_channel_data(df, channel='s1', label=config.IDLE_LABEL):
    """Trích xuất mảng dữ liệu 1D của một kênh cảm biến theo nhãn chỉ định."""
    sub_df = df[df['label'] == label]
    if len(sub_df) == 0:
        raise ValueError(f"Không tìm thấy nhãn '{label}' trong file dữ liệu!")
    return sub_df[channel].values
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