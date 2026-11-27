# DataFilter – lọc Wiener và Kalman cho tín hiệu mảng cảm biến PIR

Yêu cầu: Python 3 (đã chạy với 3.14), NumPy, Matplotlib. Seed cố định 6423, chạy lại cho cùng kết quả.
Dữ liệu đọc từ `Dataset/` ở thư mục gốc của repo.

```bash
pip install numpy matplotlib
python DataFilter/main.py calibrate                       # tham số nhiễu và tự tương quan
python DataFilter/main.py evaluate --out M4/BaoCao/hinh   # toàn bộ số liệu và hình của báo cáo (~50 s)
python DataFilter/main.py gui tb/cot3                     # giao diện: trước / sau lọc, chọn kênh, chuyển bản ghi
```

`gui` đọc `params.json`, `results.json` trong thư mục `--out` (mặc định `figures/datafilter`), nên chạy `evaluate` trước.

| File | Nội dung |
|---|---|
| `main.py` | Hàm main chung: `calibrate`, `evaluate`, `gui` |
| `wiener_filter.py` | Bộ lọc Wiener FIR (Vũ Minh Đức) |
| `kalman_filter.py` | Bộ lọc Kalman (Nguyễn Thái Sơn) |
| `baseline_filters.py`, `i_filter.py`, `filter_factory.py` | Hai baseline, giao diện chung `IFilter`, hàm tạo phương án |
| `dataset_reader.py` | Đọc CSV, tách đoạn nghỉ và đoạn có người |
| `noise_calibrator.py` | Tham số nhiễu (alpha, sigma_e^2, sigma_v^2), tự tương quan cho Wiener |
| `circuit_model.py` | Mô hình mạch, dùng để tạo xung chuyển động giả lập |
| `monte_carlo_evaluator.py` | Monte Carlo bán thực, độ nhạy, kiểm tra innovation |
| `evaluation_pipeline.py`, `figure_writer.py` | Chạy đánh giá, ghi `params.json`, `results.json` và hình |
| `recording_filterer.py`, `recording_viewer.py` | Lọc một bản ghi thật, giao diện xem |
| `constants.py` | Hằng số chung |

Hình và số liệu do `evaluate` sinh ra (đánh số theo báo cáo `M4/BaoCao/main.pdf`):

| File | Dùng ở |
|---|---|
| `params.json` | Bảng 2.1 |
| `results.json` | Bảng 3.1, 4.1, 4.2, 4.3 |
| `acf_idle.png`, `psd_idle.png` | Hình 2.1, 2.2 |
| `mc_example.png` | Hình 4.1 |
| `sensitivity.png`, `innovation_acf.png` | Hình 4.2, 4.3 |
| `real_example.png` | Hình 4.4 |
| `mc_rmse.png` | Slide 7 |
