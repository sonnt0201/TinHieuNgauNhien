"""
modules/visualization.py - Module trực quan hóa đồ thị cho Mốc M1 - M4 (Người A)
"""
import numpy as np
import matplotlib.pyplot as plt
import config

def plot_acf_m2(stats, output_path="acf_plot.png"):
    """
    [M2] Vẽ biểu đồ Hàm tự tương quan ACF chuẩn hóa rho_z[l]
    và hiển thị khoảng tin cậy cùng ảnh hưởng của hệ số trí nhớ (kappa) -> N_eff.
    """
    rho_z = stats['rho_z']
    N = stats['N']
    lags = np.arange(len(rho_z))
    
    plt.figure(figsize=(10, 5), dpi=200)
    plt.plot(lags, rho_z, 'b-o', markersize=4, linewidth=1.5, label=r'ACF mẫu $\hat{\rho}_z[l]$')
    plt.axhline(0, color='black', linestyle='--', alpha=0.6)
    
    # Ngưỡng tin cậy 95% lý thuyết cho nhiễu trắng (±1.96 / sqrt(N))
    ci_bound = 1.96 / np.sqrt(N)
    plt.axhline(ci_bound, color='r', linestyle=':', label=r'Ngưỡng tin cậy 95% Nhiễu trắng ($\pm 1.96/\sqrt{N}$)')
    plt.axhline(-ci_bound, color='r', linestyle=':')
    
    plt.title(f"Hàm tự tương quan (ACF) & Hiệu chỉnh $N_{{eff}}$\n"
              f"($\kappa = {stats['kappa']:.2f} \Rightarrow N_{{eff}} = {stats['N_eff']:.1f} / N = {N}$)", 
              fontsize=12, fontweight='bold')
    plt.xlabel("Độ trễ lag $l$ (mẫu)", fontsize=10)
    plt.ylabel(r"Hệ số tương quan $\hat{\rho}_z[l]$", fontsize=10)
    plt.grid(True, linestyle='--', alpha=0.5)
    plt.legend(loc='upper right')
    plt.tight_layout()
    plt.savefig(output_path, bbox_inches='tight')
    plt.close()
    print(f" -> [Vis] Đã xuất đồ thị ACF: {output_path}")


def plot_psd_m2(f_psd, Pxx, fs=config.DEFAULT_FS, output_path="psd_plot.png"):
    """
    [M2] Vẽ biểu đồ Mật độ phổ công suất (Welch PSD) theo thang dB/Hz.
    """
    Pxx_db = 10 * np.log10(Pxx + 1e-12)
    
    plt.figure(figsize=(10, 5), dpi=200)
    plt.plot(f_psd, Pxx_db, 'g-', linewidth=1.5, label='Phổ Welch PSD (Cửa sổ Hann)')
    
    # Đánh dấu đỉnh phổ công suất nhiễu
    max_idx = np.argmax(Pxx_db)
    plt.plot(f_psd[max_idx], Pxx_db[max_idx], 'ro', label=f'Đỉnh phổ tại {f_psd[max_idx]:.2f} Hz')
    
    plt.title("Ước lượng Mật độ phổ công suất (PSD) - Phương pháp Welch", fontsize=12, fontweight='bold')
    plt.xlabel("Tần số (Hz)", fontsize=10)
    plt.ylabel("Mật độ công suất (dB/Hz)", fontsize=10)
    plt.grid(True, linestyle='--', alpha=0.5)
    plt.legend(loc='upper right')
    plt.tight_layout()
    plt.savefig(output_path, bbox_inches='tight')
    plt.close()
    print(f" -> [Vis] Đã xuất đồ thị PSD: {output_path}")


def plot_filter_comparison_m3(z_raw, z_filt, output_path="filter_comparison.png"):
    """
    [M3/M4] Vẽ đồ thị so sánh dạng sóng cảm biến thô trước khi lọc và tín hiệu sau bộ lọc Wiener.
    """
    n = np.arange(len(z_raw))
    
    plt.figure(figsize=(12, 5), dpi=200)
    plt.plot(n, z_raw, color='gray', alpha=0.6, label='Tín hiệu cảm biến thô $z[n]$ (id0)')
    plt.plot(n, z_filt, color='crimson', linewidth=1.8, label='Tín hiệu sau lọc Wiener FIR $\hat{x}[n]$')
    
    plt.title("So sánh Tín hiệu Cảm biến Trước và Sau Bộ lọc Wiener LMMSE", fontsize=12, fontweight='bold')
    plt.xlabel("Chỉ số mẫu $n$", fontsize=10)
    plt.ylabel("Biên độ cảm biến (ADC counts)", fontsize=10)
    plt.grid(True, linestyle='--', alpha=0.5)
    plt.legend(loc='upper right')
    plt.tight_layout()
    plt.savefig(output_path, bbox_inches='tight')
    plt.close()
    print(f" -> [Vis] Đã xuất đồ thị so sánh Lọc: {output_path}")