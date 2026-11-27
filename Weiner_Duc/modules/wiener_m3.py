"""
modules/wiener_m3.py - Mốc M3: Thiết kế Bộ lọc Wiener FIR (LMMSE) & Phân tích phần dư
"""
import numpy as np
import scipy.signal as signal
import scipy.linalg as linalg
import config

def design_fir_wiener_filter(R_z, R_s=None, M=config.WIENER_TAP_M):
    """
    Thiết kế bộ lọc Wiener FIR M-taps bằng cách giải phương trình Toeplitz Yule-Walker:
    R_zz * h = r_zs
    """
    if R_s is None:
        R_s = R_z * config.SIGNAL_RATIO_EST
        
    # Tạo ma trận ACF Toeplitz cấp (M x M)
    R_zz_mat = linalg.toeplitz(R_z[:M])
    r_zs = R_s[:M]
    
    # Giải hệ phương trình tìm vector hệ số h
    h_wiener = linalg.solve(R_zz_mat, r_zs)
    return h_wiener

def apply_wiener_filter(z, h):
    """Lọc tín hiệu và căn chỉnh độ trễ pha (Group Delay compensation)."""
    z_filt = signal.lfilter(h, 1.0, z)
    delay = (len(h) - 1) // 2
    return np.roll(z_filt, -delay)

def analyze_residual(z_raw, z_filt, max_lag=50):
    """
    M3: Phân tích tính "trắng" (whiteness) của phần dư v[n] = z_raw[n] - z_filt[n].
    """
    v = z_raw - z_filt
    v_zero = v - np.mean(v)
    N = len(v_zero)
    r_v = np.correlate(v_zero, v_zero, mode='full')[N - 1:N - 1 + max_lag]
    return r_v / r_v[0]