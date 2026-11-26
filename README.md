# EE6423 – Lọc Kalman cho tín hiệu mảng cảm biến PIR

Yêu cầu: Python 3 (đã chạy với 3.14), NumPy, Matplotlib. Seed cố định 6423, chạy lại cho cùng kết quả.

```bash
pip install numpy matplotlib
python kalman_pir.py calibrate                       # tham số nhiễu từ đoạn nghỉ
python kalman_pir.py evaluate --out M4/BaoCao/hinh   # Monte Carlo, độ nhạy, innovation, mọi hình của báo cáo (~40 s)
python kalman_pir.py gui tb/cot3                     # giao diện: dữ liệu trước / sau lọc, chọn kênh, chuyển bản ghi
python visualize_pir.py list                         # các kịch bản trong Dataset/
```

`gui` đọc `params.json`, `results.json` trong thư mục `--out` (mặc định `figures/kalman`), nên chạy `evaluate` trước.

| File | Nội dung |
|---|---|
| `kalman_pir.py` | Hiệu chuẩn nhiễu, hai bộ lọc Kalman (KF1, KF2), baseline, Monte Carlo, giao diện |
| `visualize_pir.py` | Đọc và vẽ dữ liệu trong `Dataset/` |
| `M4/BaoCao/` | Báo cáo LaTeX (`latexmk -xelatex main.tex`), hình trong `hinh/` sinh bằng lệnh `evaluate` ở trên |
| `M4/EE6423_M4_Kalman_Slide.pptx` | Slide trình bày phần Kalman |

Hình và số liệu do `evaluate` sinh ra:

| File | Dùng ở báo cáo |
|---|---|
| `params.json` | Bảng 2.1 |
| `results.json` | Bảng 3.1, 4.1, 4.2, 4.3 |
| `acf_idle.png`, `psd_idle.png` | Hình 2.1, 2.2 |
| `mc_example.png` | Hình 4.1 |
| `sensitivity.png`, `innovation_acf.png` | Hình 4.2, 4.3 |
| `real_example.png` | Hình 4.4 |
| `mc_rmse.png` | Slide 7 |
