# EE6423 – Lọc Wiener và Kalman cho tín hiệu mảng cảm biến PIR

| Thư mục / file | Nội dung |
|---|---|
| `DataFilter/` | Project Python: lọc Wiener và Kalman, Monte Carlo, giao diện. Xem `DataFilter/README.md` |
| `visualize_pir.py` | Vẽ dữ liệu thô trong `Dataset/` theo kịch bản |
| `M0/`, `Documents/EE6423_M1_MiniProposal_D203S.pptx` | Mốc M0, M1 |
| `M4/BaoCao/` | Báo cáo cuối kỳ (LaTeX, `latexmk -xelatex main.tex`), hình trong `hinh/` sinh bằng `DataFilter` |
| `M4/EE6423_M4_Slide.pptx` | Slide trình bày |

```bash
pip install numpy matplotlib
python DataFilter/main.py evaluate --out M4/BaoCao/hinh
python DataFilter/main.py gui tb/cot3
```
