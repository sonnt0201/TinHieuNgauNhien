"""Hằng số dùng chung của project DataFilter (lọc Wiener và Kalman cho tín hiệu PIR)."""
from pathlib import Path

import numpy as np

kProjectRoot = Path(__file__).resolve().parent.parent      # thư mục repo, chứa Dataset/
kDatasetDirectory = kProjectRoot / "Dataset"
kDefaultOutputDirectory = kProjectRoot / "figures" / "datafilter"

kSamplingRateHz = 100                         # ADC đọc mỗi 10 ms
kIdleBand = (1300, 1600)                      # dải coi là không có chuyển động
kIdleLabel = "id0"
kChannelNames = ["Left", "Right", "Bottom", "Top", "Center"]   # thứ tự cột 2-6 của CSV

kSeed = 6423                                  # seed cố định cho mọi phần ngẫu nhiên
kMinSegmentSamples = 200                      # đoạn tối thiểu 2 s
kMaxLag = 25                                  # lag tối đa khi ước lượng R_z[l] cho AR(1) (<= N/4)
kSkipSamples = 30                             # bỏ 0,3 s đầu khi tính RMSE (bộ lọc chưa ổn định)
kQuantizationVariance = 1 / 12                # phương sai lượng tử hóa ADC, sàn cho sigma_v^2
kCircuitSections = [("hp", 0.072), ("lp", 15.9), ("hp", 1.06), ("lp", 31.2)]   # 4 đoạn bậc một của mạch
kNominalGain = -748                           # độ lợi chuẩn (tầng 2 đảo dấu)
kMotionFrequencyHz = 1.5                      # cực của mô hình AR(2) cho chuyển động (Kalman)
kMotionPoleRadius = 0.97
kBootstrapRepetitions = 500
kConfidencePercentiles = [2.5, 97.5]
kInnovationMaxLag = 20
kPulseFrequencyRangeHz = (0.5, 3.0)
kPulseCyclesRange = (1.0, 2.0)
kWienerMaxTaps = 40                           # số hệ số lớn nhất của Wiener FIR (lag <= 39 <= N/4)

kColors = {"raw": "#A6A6A6", "ma": "#595959", "wiener": "#FFC000", "kalman": "#C00000",
           "truth": "#031739"}
kMethodKeys = ["raw", "ma", "wiener", "kalman"]
kMethodLabels = {"raw": "Số đo thô", "ma": "Trung bình trượt", "wiener": "Wiener FIR", "kalman": "Kalman"}
kSearchGrids = {"ma": [1, 2, 3, 5, 8, 12, 20],
                "wiener": [1, 5, 10, 15, 20, 30, 40],
                "kalman": list(np.logspace(-1, 4, 11))}
kMeasurementScaleGrid = [0.1, 0.3, 1, 3, 10, 30, 100]
