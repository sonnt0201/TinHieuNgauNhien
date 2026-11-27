"""
config.py - Cấu hình tham số hệ thống và các ngưỡng tính toán cho Người A
"""
import os

# --- ĐƯỜNG DẪN DỮ LIỆU ---
DATA_PATH = "test1_1.csv"  # Đường dẫn tới file CSV dữ liệu

# --- THÔNG SỐ CẢM BIẾN & TẦN SỐ ---
SENSOR_COLS = ['s1', 's2', 's3', 's4', 's5']  # 5 kênh cảm biến D203S
DEFAULT_FS = 95.24                            # Tần số lấy mẫu mặc định (Hz)
IDLE_LABEL = 'id0'                            # Nhãn trạng thái nghỉ/không có chuyển động

# --- THAM SỐ MỐC M2 (THỐNG KÊ & PHỔ) ---
MAX_LAG_RATIO = 0.25   # Giới hạn lag ACF <= N/4 (chuẩn bài giảng s05)
WELCH_NPERSEG = 256    # Độ dài phân đoạn Welch (Hann window)

# --- THAM SỐ MỐC M3 (BỘ LỌC WIENER) ---
WIENER_TAP_M = 15      # Số bậc (taps) của bộ lọc FIR Wiener / LMMSE
SIGNAL_RATIO_EST = 0.7 # Giả định tỷ lệ năng lượng tín hiệu sạch R_s = 0.7 * R_z

# --- THAM SỐ MỐC M4 (MÔ PHỎNG & ĐÁNH GIÁ) ---
MONTE_CARLO_TRIALS = 100 # Số lần mô phỏng lặp Monte Carlo
RANDOM_SEED = 42         # Cố định seed cho tính tái lập