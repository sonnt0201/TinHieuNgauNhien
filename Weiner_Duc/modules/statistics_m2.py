"""
modules/statistics_m2.py - Mốc M2: Ước lượng Thống kê cơ bản, ACF chia N & Hiệu chỉnh N_eff
"""
import numpy as np
import config

def estimate_statistics_and_neff(z, max_lag_ratio=config.MAX_LAG_RATIO):
    """
    Thực hiện ước lượng thống kê mẫu và điều chỉnh số mẫu hiệu dụng N_eff (Theo s05):
    1. Trung bình mẫu mu_hat & Phương sai mẫu var_hat.
    2. Hàm tự tương quan ACF R_z[l] chia cho N (giúp ma trận Toeplitz luôn xác định dương).
    3. Hệ số trí nhớ kappa & Số mẫu hiệu dụng N_eff = N / kappa.
    4. Hiệu chỉnh khoảng tin cậy 95% cho trung bình.
    """
    N = len(z)
    mu_hat = np.mean(z)
    z_zero = z - mu_hat
    var_hat = np.mean(z_zero ** 2)
    
    # 1. Tính ACF chia N cho độ trễ l <= N/4
    max_lag = int(N * max_lag_ratio)
    R_z = np.zeros(max_lag + 1)
    for l in range(max_lag + 1):
        R_z[l] = (1.0 / N) * np.sum(z_zero[:N - l] * z_zero[l:])
        
    rho_z = R_z / R_z[0]  # ACF chuẩn hóa
    
    # 2. Tính hệ số trí nhớ kappa (tổng ACF đến điểm cắt 0 đầu tiên)
    zero_crossings = np.where(rho_z < 0)[0]
    cutoff = zero_crossings[0] if len(zero_crossings) > 0 else len(rho_z) // 2
    kappa = max(1.0, 1.0 + 2.0 * np.sum(rho_z[1:cutoff]))
    
    # 3. Tính số mẫu hiệu dụng N_eff và khoảng tin cậy
    N_eff = N / kappa
    var_mu_corrected = var_hat / N_eff
    ci_95 = 1.96 * np.sqrt(var_mu_corrected)
    
    return {
        'N': N,
        'mu_hat': mu_hat,
        'var_hat': var_hat,
        'R_z': R_z,
        'rho_z': rho_z,
        'kappa': kappa,
        'N_eff': N_eff,
        'var_mu_corrected': var_mu_corrected,
        'ci_95': (mu_hat - ci_95, mu_hat + ci_95)
    }