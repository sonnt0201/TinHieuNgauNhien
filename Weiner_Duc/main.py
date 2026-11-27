"""
main.py - Pipeline thực thi toàn bộ luồng xử lý từ M1 đến M4 cho Người A
"""
import numpy as np
import config
from utils.data_loader import load_sensor_csv, extract_channel_data
from utils.metrics import compute_metrics
from modules.statistics_m2 import estimate_statistics_and_neff
from modules.psd_m2 import compute_sensor_coherence, estimate_welch_psd
from modules.wiener_m3 import design_fir_wiener_filter, apply_wiener_filter, analyze_residual
from modules.evaluation_m4 import run_monte_carlo_simulation
from modules.visualization import (
    plot_acf_m2,
    plot_psd_m2,
    plot_filter_comparison_m3
)

def main():
    print("=" * 65)
    print("  DỰ ÁN XỬ LÝ NGẪU NHIÊN CẢM BIẾN - PIPELINE NGƯỜI A (THỐNG KÊ & PHỔ)")
    print("=" * 65)
    
    # ---------------------------------------------------------
    # BƯỚC 1: MỐC M1 - NẠP DỮ LIỆU & PHÂN TÍCH COHERENCE
    # ---------------------------------------------------------
    print("\n[M1] Đang nạp dữ liệu và kiểm tra cấu trúc...")
    df, fs = load_sensor_csv(config.DATA_PATH)
    coherence_map = compute_sensor_coherence(df, fs)
    print(f" -> Đã tính Coherence cho {len(coherence_map)} cặp cảm biến.")
    
    # ---------------------------------------------------------
    # BƯỚC 2: MỐC M2 - ƯỚC LƯỢNG THỐNG KÊ, N_eff & PSD
    # ---------------------------------------------------------
    print("\n[M2] Ước lượng Thống kê cơ bản & Hiệu chỉnh N_eff (Kênh s1)...")
    s1_idle = extract_channel_data(df, channel='s1', label=config.IDLE_LABEL)
    stats = estimate_statistics_and_neff(s1_idle)
    
    print(f" -> Số mẫu gốc N = {stats['N']}")
    print(f" -> Trung bình mẫu (mu_hat) = {stats['mu_hat']:.2f}")
    print(f" -> Phương sai mẫu (var_hat) = {stats['var_hat']:.2f}")
    print(f" -> Hệ số trí nhớ (kappa) = {stats['kappa']:.2f}")
    print(f" -> Số mẫu hiệu dụng (N_eff) = {stats['N_eff']:.1f}")
    print(f" -> Khoảng tin cậy 95% của trung bình: ({stats['ci_95'][0]:.2f}, {stats['ci_95'][1]:.2f})")
    
    f_psd, Pxx = estimate_welch_psd(s1_idle, fs)
    print(f" -> Ước lượng phổ Welch PSD thành công (Độ phân giải f_delta = {f_psd[1]-f_psd[0]:.2f} Hz).")
    
    # ---------------------------------------------------------
    # BƯỚC 3: MỐC M3 - THIẾT KẾ BỘ LỌC WIENER & PHẦN DƯ
    # ---------------------------------------------------------
    print(f"\n[M3] Thiết kế Bộ lọc Wiener FIR {config.WIENER_TAP_M}-taps...")
    R_z = stats['R_z']
    h_wiener = design_fir_wiener_filter(R_z, M=config.WIENER_TAP_M)
    print(f" -> Hệ số bộ lọc h[0..3] = {h_wiener[:4]}")
    
    s1_filt = apply_wiener_filter(s1_idle, h_wiener)
    r_v = analyze_residual(s1_idle, s1_filt)
    print(f" -> Kiểm tra độ trắng phần dư tại lag 1: rho_v[1] = {r_v[1]:.4f}")
    
    # ---------------------------------------------------------
    # BƯỚC 4: MỐC M4 - ĐÁNH GIÁ CHỈ SỐ & MONTE CARLO
    # ---------------------------------------------------------
    print("\n[M4] Đánh giá hiệu năng bộ lọc và Chạy thử Monte Carlo...")
    rmse, snr = compute_metrics(s1_idle, s1_filt)
    print(f" -> Kết quả trực tiếp trên id0: RMSE = {rmse:.2f} | SNR = {snr:.2f} dB")
    
    mc_res = run_monte_carlo_simulation(x_clean=s1_filt, noise_std=np.sqrt(stats['var_hat']), h_wiener=h_wiener)
    print(f" -> Kết quả Monte Carlo ({config.MONTE_CARLO_TRIALS} lần):")
    print(f"    + RMSE trung bình: {mc_res['rmse_mean']:.2f} ± {mc_res['rmse_std']:.2f}")
    print(f"    + SNR trung bình:  {mc_res['snr_mean']:.2f} dB ± {mc_res['snr_std']:.2f} dB")
    
    print("\n" + "=" * 65)
    print("  HOÀN THÀNH PIPELINE CHO NGƯỜI A!")
    print("=" * 65)

# 2. Chèn các câu lệnh xuất đồ thị vào cuối hàm main():
    print("\n[Vis] Đang xuất các đồ thị phục vụ báo cáo...")
    plot_acf_m2(stats, output_path="acf_plot.png")
    plot_psd_m2(f_psd, Pxx, fs, output_path="psd_plot.png")
    plot_filter_comparison_m3(s1_idle, s1_filt, output_path="filter_comparison.png")

    print("\n==================================================")
    print("  HOÀN THÀNH PIPELINE CHO NGƯỜI A!")
    print("==================================================")

if __name__ == "__main__":
    main()