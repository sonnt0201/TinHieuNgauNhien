"""Lọc một bản ghi thật bằng các phương án đã hiệu chuẩn."""
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from constants import kChannelNames, kIdleLabel
from dataset_reader import loadRecording
from filter_factory import createFilter


@dataclass
class FilteredRecording:
    """@brief Một bản ghi thật của một kênh trước và sau lọc."""
    time: np.ndarray
    adc: np.ndarray                 # cả 5 kênh, trước lọc
    labels: list
    measurements: np.ndarray        # z[n] - b^ của kênh đang xét
    baseline: float                 # b^
    estimates: dict                 # khóa ma, wiener, kalman


class RecordingFilterer:
    """@brief Lọc một bản ghi thật bằng tham số hiệu chuẩn và tham số lọc đã chọn.
    - Mức nghỉ b^ lấy từ đoạn id0 của chính bản ghi (đủ 50 mẫu), nếu không thì từ cả bản ghi.
    """

    def __init__(self, noise_parameters: dict, best_tunings: dict):
        self.noise_parameters_ = noise_parameters
        self.best_tunings_ = best_tunings

    def getBestTunings(self) -> dict:
        return self.best_tunings_

    def filterRecording(self, path: Path, channel_index: int) -> FilteredRecording:
        time, adc, labels = loadRecording(path)
        samples = adc[:, channel_index].astype(float)
        is_idle = np.array([label == kIdleLabel for label in labels])
        baseline = np.median(samples[is_idle]) if is_idle.sum() >= 50 else np.median(samples)
        measurements = (samples - baseline)[None, :]
        parameters = self.noise_parameters_[kChannelNames[channel_index]]
        estimates = {key: createFilter(key, parameters, self.best_tunings_[key]).filter(measurements)[0]
                     for key in ("ma", "wiener", "kalman")}
        return FilteredRecording(time, adc, labels, measurements[0], baseline, estimates)
