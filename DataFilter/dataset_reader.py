"""Đọc bộ dữ liệu PIR trong Dataset/ và trích các đoạn dùng cho hiệu chuẩn, thiết kế và đánh giá."""
import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from constants import kChannelNames, kDatasetDirectory, kIdleBand, kIdleLabel, kMinSegmentSamples, kSamplingRateHz, kSeed


def loadRecording(path: Path):
    """@brief Một bản ghi CSV: (thời gian tính bằng s, mảng ADC (N, 5), danh sách nhãn).
    - Bỏ qua dòng hỏng; nếu dấu thời gian bị làm tròn thì coi như lấy mẫu đều 100 Hz.
    """
    times, values, labels = [], [], []
    with open(path, newline="") as handle:
        for row in csv.reader(handle):
            if len(row) < 7 or not row[0]:
                continue
            times.append(float(row[0]))
            values.append([float(value) for value in row[1:6]])
            labels.append(row[6])
    time = (np.array(times) - times[0]) / 1000.0
    if time[-1] <= 0:
        time = np.arange(len(times)) / kSamplingRateHz
    return time, np.array(values), labels


def listScenarios() -> list[str]:
    """@brief Các thư mục kịch bản có file CSV, dạng 'nhóm/tên', đã sắp xếp."""
    folders = {path.parent for path in kDatasetDirectory.glob("*/*/*.csv")}
    return sorted(folder.relative_to(kDatasetDirectory).as_posix() for folder in folders)


def listRecordings(scenario: str) -> list[Path]:
    """@brief Các file CSV không rỗng của một kịch bản, đã sắp xếp."""
    return [path for path in sorted((kDatasetDirectory / scenario).glob("*.csv")) if path.stat().st_size > 0]


def resolveScenarios(scope: str | None) -> list[str]:
    """@brief Các kịch bản khớp một nhóm ('tb') hoặc một kịch bản ('tb/cot3'); None là tất cả."""
    found = listScenarios()
    if scope is None:
        return found
    scope = scope.strip("/\\").replace("\\", "/")
    picked = [scenario for scenario in found if scenario == scope or scenario.startswith(scope + "/")]
    if not picked:
        raise SystemExit(f"không có kịch bản nào khớp '{scope}'")
    return picked


@dataclass
class IdleSegment:
    """@brief Một đoạn nghỉ của một kênh.
    - Là các mẫu liên tục có nhãn id0, nằm trọn trong dải nghỉ.
    """
    file_name: str
    channel_index: int
    samples: np.ndarray


@dataclass
class MotionSegment:
    """@brief Một đoạn có người của một kênh, đã trừ mức nghỉ của bản ghi."""
    file_name: str
    channel_index: int
    samples: np.ndarray


def _findRuns(is_selected: np.ndarray):
    """Các khoảng [start, stop) liên tục mà is_selected đúng."""
    count, start = len(is_selected), 0
    while start < count:
        if not is_selected[start]:
            start += 1
            continue
        stop = start
        while stop < count and is_selected[stop]:
            stop += 1
        yield start, stop
        start = stop


class DatasetReader:
    """@brief Đọc Dataset/ và trích các đoạn dùng cho hiệu chuẩn, thiết kế và đánh giá.
    - Chỉ đọc, không ghi gì vào Dataset/.
    """

    def readIdleSegments(self) -> list[IdleSegment]:
        """@brief Mọi đoạn nghỉ từ 2 s trở lên, tách theo từng kênh."""
        segments = []
        for scenario in listScenarios():
            for recording_path in listRecordings(scenario):
                _, adc, labels = loadRecording(recording_path)
                is_idle = np.array([label == kIdleLabel for label in labels])
                for start, stop in _findRuns(is_idle):
                    if stop - start < kMinSegmentSamples:
                        continue
                    for channel_index in range(len(kChannelNames)):
                        samples = adc[start:stop, channel_index]
                        if samples.min() >= kIdleBand[0] and samples.max() <= kIdleBand[1]:
                            segments.append(IdleSegment(f"{scenario}/{recording_path.name}",
                                                        channel_index, samples.astype(float)))
        return segments

    def readMotionSegments(self) -> list[MotionSegment]:
        """@brief Mọi đoạn có người từ 2 s trở lên, tách theo kênh, đã trừ mức nghỉ của bản ghi.
        - Chỉ lấy bản ghi có ít nhất 50 mẫu nghỉ để ước lượng mức nghỉ.
        """
        segments = []
        for scenario in listScenarios():
            for recording_path in listRecordings(scenario):
                _, adc, labels = loadRecording(recording_path)
                is_idle = np.array([label == kIdleLabel for label in labels])
                if is_idle.sum() < 50:
                    continue
                baselines = np.median(adc[is_idle], axis=0)
                for start, stop in _findRuns(~is_idle):
                    if stop - start < kMinSegmentSamples:
                        continue
                    for channel_index in range(len(kChannelNames)):
                        samples = adc[start:stop, channel_index] - baselines[channel_index]
                        segments.append(MotionSegment(f"{scenario}/{recording_path.name}",
                                                      channel_index, samples.astype(float)))
        return segments

    def readMotionPeaks(self) -> tuple[list[float], int]:
        """@brief Phân vị 10%, 50%, 90% của đỉnh |z - b^| khi có người, và số cặp file-kênh đã dùng."""
        peaks = []
        for scenario in listScenarios():
            for recording_path in listRecordings(scenario):
                _, adc, labels = loadRecording(recording_path)
                is_idle = np.array([label == kIdleLabel for label in labels])
                if is_idle.sum() >= 50 and (~is_idle).sum() >= 50:
                    peaks.extend(np.abs(adc[~is_idle] - np.median(adc[is_idle], axis=0)).max(axis=0))
        return [float(value) for value in np.percentile(peaks, [10, 50, 90])], len(peaks)


def splitSegments(segments: list[IdleSegment]) -> tuple[list[IdleSegment], list[IdleSegment]]:
    """@brief Chia đôi các đoạn nghỉ: nửa hiệu chuẩn và nửa kiểm tra.
    - Cùng đầu vào cho cùng kết quả (seed cố định).
    """
    order = np.random.default_rng(kSeed).permutation(len(segments))
    half = len(segments) // 2
    return [segments[i] for i in order[:half]], [segments[i] for i in order[half:]]
