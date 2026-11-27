"""
modules/evaluation_m4.py - Mốc M4: Mô phỏng Monte Carlo & Phân tích độ nhạy bộ lọc
"""
import numpy as np
import config
from utils.metrics import compute_metrics
from modules.wiener_m3 import apply_wiener_filter

def run_monte_carlo_simulation(x_clean, noise_std, h_wiener, num_trials=config.MONTE_CARLO_TRIALS):
    """
    Chạy thực nghiệm Monte Carlo qua nhiều realization nhiễu ngẫu nhiên
    để đánh giá trung bình và độ phân tán của RMSE & SNR.
    """
    np.random.seed(config.RANDOM_SEED)
    rmse_list, snr_list = [], []
    N = len(x_clean)
    
    for _ in range(num_trials):
        noise = np.random.normal(0, noise_std, size=N)
        z_sim = x_clean + noise
        
        x_est = apply_wiener_filter(z_sim, h_wiener)
        rmse, snr = compute_metrics(x_clean, x_est)
        
        rmse_list.append(rmse)
        snr_list.append(snr)
        
    return {
        'rmse_mean': np.mean(rmse_list),
        'rmse_std': np.std(rmse_list),
        'snr_mean': np.mean(snr_list),
        'snr_std': np.std(snr_list)
    }