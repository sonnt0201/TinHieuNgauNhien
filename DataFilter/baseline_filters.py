"""Hai phương án cơ sở: số đo thô và trung bình trượt."""
import numpy as np

from i_filter import IFilter


class RawFilter(IFilter):
    """@brief [DESIGN PATTERN - STRATEGY] Baseline: số đo thô, chỉ trừ mức nghỉ."""
    key, label = "raw", "Số đo thô"

    def filter(self, measurements):
        return measurements


class MovingAverageFilter(IFilter):
    """@brief [DESIGN PATTERN - STRATEGY] Baseline: trung bình trượt nhân quả M mẫu."""
    key, label = "ma", "Trung bình trượt"

    def __init__(self, window_samples: int):
        self.window_samples_ = window_samples

    def filter(self, measurements):
        output = np.full_like(measurements, np.nan)
        cumulative = np.nancumsum(np.nan_to_num(measurements), axis=1)
        for n in range(measurements.shape[1]):
            first = max(0, n - self.window_samples_ + 1)
            output[:, n] = (cumulative[:, n] - (cumulative[:, first - 1] if first else 0)) / (n - first + 1)
        output[np.isnan(measurements)] = np.nan
        return output
