"""Lọc Kalman cho tín hiệu PIR (EE6423, phần Kalman). Ký hiệu theo project brief.

Mô hình số đo của một kênh:  z[n] = y[n] + b + c[n] + v[n]
    y[n] = (h*x)[n]  thành phần chuyển động ở đầu ra mạch (đại lượng cần ước lượng ở đây)
    b                mức nghỉ, c[n] = alpha*c[n-1] + e[n] nhiễu màu, v[n] nhiễu trắng
    (thành phần 50 Hz được ước lượng ở bước hiệu chuẩn; nó nhỏ nên không đưa vào mô hình lọc)

    python kalman_pir.py calibrate            # tham số nhiễu từ đoạn nghỉ -> <out>/params.json
    python kalman_pir.py evaluate             # Monte Carlo, độ nhạy, innovation, hình báo cáo
    python kalman_pir.py gui [scope]          # cửa sổ xem dữ liệu trước / sau lọc
    thêm --out DIR để đổi thư mục kết quả (mặc định figures/kalman)
"""
import argparse
import json
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from visualize_pir import CHANNELS, FS, IDLE_BAND, ROOT, load, recordings, resolve, scenarios

kSeed = 6423                                  # seed cố định cho mọi phần ngẫu nhiên
kMinIdleSamples = 200                         # đoạn nghỉ tối thiểu 2 s
kMaxLag = 25                                  # lag tối đa khi ước lượng R_z[l] (<= N/4 với N >= 100)
kSkipSamples = 30                             # bỏ 0,3 s đầu khi tính RMSE (bộ lọc chưa ổn định)
kQuantizationVariance = 1 / 12                # phương sai lượng tử hóa ADC, sàn cho sigma_v^2
kCircuitSections = [("hp", 0.072), ("lp", 15.9), ("hp", 1.06), ("lp", 31.2)]   # 4 đoạn bậc một của mạch
kNominalGain = -748                           # độ lợi chuẩn (tầng 2 đảo dấu)
kMotionFrequencyHz = 1.5                      # cực của mô hình AR(2) cho chuyển động (KF2)
kMotionPoleRadius = 0.97
kBootstrapRepetitions = 500
kConfidencePercentiles = [2.5, 97.5]
kInnovationMaxLag = 20
kPulseFrequencyRangeHz = (0.5, 3.0)
kPulseCyclesRange = (1.0, 2.0)
kChannelNames = [channel[0] for channel in CHANNELS]
kColors = {"raw": "#A6A6A6", "ma": "#595959", "kf1": "#ED7D31", "kf2": "#C00000", "truth": "#031739"}
kMethodKeys = ["raw", "ma", "kf1", "kf2"]
kSearchGrids = {"ma": [1, 2, 3, 5, 8, 12, 20],
                "kf1": list(np.logspace(0, 5, 11)),
                "kf2": list(np.logspace(-1, 4, 11))}
kMeasurementScaleGrid = [0.1, 0.3, 1, 3, 10, 30, 100]


# ================================================================ dữ liệu
@dataclass
class IdleSegment:
    """@brief Một đoạn nghỉ của một kênh.
    - Là các mẫu liên tục có nhãn id0, nằm trọn trong dải nghỉ.
    """
    file_name: str
    channel_index: int
    samples: np.ndarray


class DatasetReader:
    """@brief Đọc Dataset/ và trích các đoạn dùng cho hiệu chuẩn và đánh giá.
    - Chỉ đọc, không ghi gì vào Dataset/.
    """

    def readIdleSegments(self) -> list[IdleSegment]:
        """@brief Mọi đoạn nghỉ từ 2 s trở lên, tách theo từng kênh."""
        segments = []
        for scenario in scenarios():
            for recording_path in recordings(scenario):
                _, adc, labels = load(recording_path)
                is_idle = np.array([label == "id0" for label in labels])
                count, start = len(labels), 0
                while start < count:
                    if not is_idle[start]:
                        start += 1
                        continue
                    stop = start
                    while stop < count and is_idle[stop]:
                        stop += 1
                    if stop - start >= kMinIdleSamples:
                        for channel_index in range(len(kChannelNames)):
                            samples = adc[start:stop, channel_index]
                            if samples.min() >= IDLE_BAND[0] and samples.max() <= IDLE_BAND[1]:
                                segments.append(IdleSegment(f"{scenario}/{recording_path.name}",
                                                            channel_index, samples.astype(float)))
                    start = stop
        return segments

    def readMotionPeaks(self) -> tuple[list[float], int]:
        """@brief Phân vị 10%, 50%, 90% của đỉnh |z - b^| khi có người, và số cặp file-kênh đã dùng."""
        peaks = []
        for scenario in scenarios():
            for recording_path in recordings(scenario):
                _, adc, labels = load(recording_path)
                is_idle = np.array([label == "id0" for label in labels])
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


# ================================================================ hiệu chuẩn (Tầng D)
@dataclass
class _SegmentStatistics:
    level: float                    # mu^
    mains_amplitude: float          # A cos(phi)^
    lag_sums: np.ndarray            # tổng tích trễ, chưa chia N
    sample_count: int


def _computeSegmentStatistics(samples: np.ndarray) -> _SegmentStatistics:
    index = np.arange(len(samples))
    level = samples.mean()
    centered = samples - level
    mains_amplitude = np.mean(centered * (-1.0) ** index)
    centered = centered - mains_amplitude * (-1.0) ** index
    lag_sums = np.array([centered[:len(centered) - lag] @ centered[lag:] for lag in range(kMaxLag + 1)])
    return _SegmentStatistics(level, mains_amplitude, lag_sums, len(samples))


def _computeNoiseParameters(lag_sums: np.ndarray, sample_count: int) -> dict:
    autocorrelation = lag_sums / sample_count        # R^_z[l], chia N (gộp các đoạn)
    alpha = autocorrelation[2] / autocorrelation[1]  # c[n] có nhớ, v[n] chỉ góp vào R[0]
    sig_c2 = autocorrelation[1] / alpha
    return dict(R=autocorrelation, alpha=alpha, sig_c2=sig_c2, sig_e2=sig_c2 * (1 - alpha ** 2),
                sig_v2=max(autocorrelation[0] - sig_c2, kQuantizationVariance),
                sig_v2_raw=autocorrelation[0] - sig_c2, sig_z2=autocorrelation[0])


class NoiseCalibrator:
    """@brief Ước lượng tham số nhiễu của từng kênh từ các đoạn nghỉ.
    - Cho mỗi kênh: mức nghỉ, alpha, sigma_e^2, sigma_v^2, kèm khoảng tin cậy 95% bootstrap.
    - Cùng đầu vào cho cùng kết quả (seed cố định).
    """

    def calibrate(self, segments: list[IdleSegment]) -> dict:
        """@return Từ điển tên kênh -> tham số nhiễu; khóa trùng với params.json."""
        random_generator = np.random.default_rng(kSeed)
        parameters = {}
        for channel_index, name in enumerate(kChannelNames):
            statistics = [_computeSegmentStatistics(segment.samples)
                          for segment in segments if segment.channel_index == channel_index]
            levels = np.array([item.level for item in statistics])
            mains_amplitudes = np.array([item.mains_amplitude for item in statistics])
            lag_sums = np.array([item.lag_sums for item in statistics])
            sample_counts = np.array([item.sample_count for item in statistics])
            estimate = _computeNoiseParameters(lag_sums.sum(0), sample_counts.sum())
            bootstrap = []
            for _ in range(kBootstrapRepetitions):
                picked = random_generator.integers(0, len(statistics), len(statistics))
                resampled = _computeNoiseParameters(lag_sums[picked].sum(0), sample_counts[picked].sum())
                bootstrap.append([resampled["alpha"], resampled["sig_e2"],
                                  resampled["sig_v2_raw"], resampled["sig_z2"]])
            lower, upper = np.percentile(bootstrap, kConfidencePercentiles, axis=0)
            parameters[name] = dict(
                n_seg=len(statistics), n_samples=int(sample_counts.sum()),
                b=float(np.median(levels)), b_spread=float(np.std(levels)),
                a50_abs_median=float(np.median(np.abs(mains_amplitudes))),
                alpha=float(estimate["alpha"]), alpha_ci=[float(lower[0]), float(upper[0])],
                sig_e2=float(estimate["sig_e2"]), sig_e2_ci=[float(lower[1]), float(upper[1])],
                sig_v2=float(estimate["sig_v2"]), sig_v2_raw=float(estimate["sig_v2_raw"]),
                sig_v2_raw_ci=[float(lower[2]), float(upper[2])],
                sig_c2=float(estimate["sig_c2"]), sig_z2=float(estimate["sig_z2"]),
                sig_z2_ci=[float(lower[3]), float(upper[3])],
                kappa=float((1 + estimate["alpha"]) / (1 - estimate["alpha"])),
                rho=[float(value) for value in estimate["R"] / estimate["R"][0]])
        return parameters


# ================================================================ mạch và tín hiệu giả lập
class CircuitModel:
    """@brief Mô hình mạch khuếch đại - lọc hai tầng (hệ LTI, bốn đoạn bậc một).
    - Dùng để biến xung ngõ vào x[n] thành y[n] = (h*x)[n].
    """

    def __init__(self, sections=kCircuitSections, gain=kNominalGain):
        self.sections_ = sections
        self.gain_ = gain

    def filterSignal(self, signal: np.ndarray) -> np.ndarray:
        """@brief y = (h*x), x có dạng (..., N), lấy mẫu tại FS."""
        output = np.array(signal, dtype=float)
        bilinear_constant = 2 * FS                        # biến đổi song tuyến
        for kind, cutoff_hz in self.sections_:
            angular_cutoff = 2 * np.pi * cutoff_hz
            denominator_coefficient = (angular_cutoff - bilinear_constant) / (bilinear_constant + angular_cutoff)
            numerator_0, numerator_1 = ((bilinear_constant, -bilinear_constant) if kind == "hp"
                                        else (angular_cutoff, angular_cutoff))
            numerator_0 = numerator_0 / (bilinear_constant + angular_cutoff)
            numerator_1 = numerator_1 / (bilinear_constant + angular_cutoff)
            filtered = np.zeros_like(output)
            previous_input = np.zeros(output.shape[:-1])
            previous_output = np.zeros(output.shape[:-1])
            for n in range(output.shape[-1]):
                filtered[..., n] = (numerator_0 * output[..., n] + numerator_1 * previous_input
                                    - denominator_coefficient * previous_output)
                previous_input, previous_output = output[..., n], filtered[..., n]
            output = filtered
        return self.gain_ * output

    def computeMagnitudeResponse(self, frequencies_hz: np.ndarray) -> np.ndarray:
        """@brief |H(f)| chuẩn hóa theo độ lợi, dạng liên tục, dùng để vẽ."""
        response = np.ones_like(frequencies_hz, dtype=complex)
        for kind, cutoff_hz in self.sections_:
            s = 1j * frequencies_hz / cutoff_hz
            response *= s / (1 + s) if kind == "hp" else 1 / (1 + s)
        return np.abs(response)


class PulseGenerator:
    """@brief Tạo xung chuyển động giả lập ở đầu ra mạch.
    - Mỗi lần gọi trả về một xung và tần số của nó.
    - Dùng chung một bộ sinh ngẫu nhiên với nơi gọi.
    """

    def __init__(self, random_generator, peak_range: tuple[float, float], circuit_model: CircuitModel):
        self.random_generator_ = random_generator
        self.peak_range_ = peak_range
        self.circuit_model_ = circuit_model

    def createPulse(self, length: int) -> tuple[np.ndarray, float]:
        """@brief Xung sin có cửa sổ Hann ở ngõ vào, qua mạch, đỉnh phân bố đều theo log trong dải."""
        generator = self.random_generator_
        for _ in range(100):
            frequency = generator.uniform(*kPulseFrequencyRangeHz)
            duration = int(round(generator.uniform(*kPulseCyclesRange) / frequency * FS))
            if duration <= length - kSkipSamples - 20:
                break
        else:
            frequency, duration = 3.0, length - kSkipSamples - 20
        start = int(generator.integers(kSkipSamples, length - duration - 10))
        time = np.arange(duration) / FS
        input_signal = np.zeros(length)
        input_signal[start:start + duration] = np.hanning(duration) * np.sin(2 * np.pi * frequency * time)
        output_signal = self.circuit_model_.filterSignal(input_signal)
        peak = np.exp(generator.uniform(*np.log(self.peak_range_)))
        return output_signal / np.abs(output_signal).max() * peak, frequency


# ================================================================ các phương án lọc
@dataclass
class KalmanResult:
    """@brief Kết quả một lần chạy Kalman trên nhiều chuỗi."""
    states: np.ndarray                  # (chuỗi, mẫu, trạng thái)
    innovations: np.ndarray             # (chuỗi, mẫu)
    innovation_variances: np.ndarray    # (mẫu,)


class KalmanFilter:
    """@brief Bộ lọc Kalman tuyến tính với F, H, Q, R không đổi.
    - Lọc nhiều chuỗi cùng lúc; NaN đánh dấu hết dữ liệu của chuỗi.
    """

    def __init__(self, transition, observation, process_covariance, measurement_variance, initial_covariance):
        self.transition_ = transition
        self.observation_ = observation
        self.process_covariance_ = process_covariance
        self.measurement_variance_ = measurement_variance
        self.initial_covariance_ = initial_covariance

    def run(self, measurements: np.ndarray) -> KalmanResult:
        """@param measurements Mảng (chuỗi, mẫu)."""
        F, H = self.transition_, self.observation_
        Q, R = self.process_covariance_, self.measurement_variance_
        series_count, sample_count = measurements.shape
        state_size = F.shape[0]
        states = np.zeros((series_count, sample_count, state_size))
        innovations = np.full((series_count, sample_count), np.nan)
        innovation_variances = np.zeros(sample_count)
        x = np.zeros((series_count, state_size))
        P = self.initial_covariance_.copy()
        # P_k và K_k không phụ thuộc số đo nên tính một lần cho mọi chuỗi
        for k in range(sample_count):
            if k:
                x = x @ F.T                                   # dự đoán
                P = F @ P @ F.T + Q
            innovation_variances[k] = H @ P @ H + R           # phương sai của innovation
            K = P @ H / innovation_variances[k]               # hệ số Kalman
            innovation = measurements[:, k] - x @ H
            has_data = ~np.isnan(innovation)
            x[has_data] = x[has_data] + np.outer(innovation[has_data], K)     # cập nhật
            P = P - np.outer(K, H @ P)
            states[:, k] = x
            innovations[:, k] = innovation
        return KalmanResult(states, innovations, innovation_variances)


class IFilter(ABC):
    """@brief [DESIGN PATTERN - STRATEGY] Một phương án ước lượng y[n] từ số đo đã trừ mức nghỉ.
    - Nhận mảng (chuỗi, mẫu) của một kênh, trả về mảng cùng hình dạng.
    - key và label định danh phương án trong kết quả và hình.
    """
    key: str
    label: str

    @abstractmethod
    def filter(self, measurements: np.ndarray) -> np.ndarray:
        """@brief Ước lượng y[n]."""


class RawFilter(IFilter):
    """@brief [DESIGN PATTERN - STRATEGY] Baseline: số đo thô, chỉ trừ mức nghỉ."""
    key, label = "raw", "Số đo thô"

    def filter(self, measurements):
        return measurements


class MovingAverageFilter(IFilter):
    """@brief [DESIGN PATTERN - STRATEGY] Baseline: trung bình trượt nhân quả."""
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


class RandomWalkKalmanFilter(IFilter):
    """@brief [DESIGN PATTERN - STRATEGY] KF1: y là bước ngẫu nhiên, toàn bộ nhiễu gộp thành nhiễu trắng.
    - Tham số: phương sai nhiễu quá trình q.
    """
    key, label = "kf1", "KF1"

    def __init__(self, noise_parameters: dict, process_variance: float):
        self.kalman_filter_ = KalmanFilter(np.eye(1), np.ones(1), np.array([[process_variance]]),
                                           noise_parameters["sig_z2"], np.array([[noise_parameters["sig_z2"]]]))

    def filter(self, measurements):
        return self.kalman_filter_.run(measurements).states[..., 0]


class MotionKalmanFilter(IFilter):
    """@brief [DESIGN PATTERN - STRATEGY] KF2: y là AR(2) quanh 1,5 Hz, nhiễu màu c là AR(1) trong trạng thái.
    - Trạng thái [y_k, y_{k-1}, c_k]; tham số: phương sai nhiễu quá trình q.
    - measurement_scale nhân R để khảo sát độ nhạy.
    """
    key, label = "kf2", "KF2"

    def __init__(self, noise_parameters: dict, process_variance: float, measurement_scale: float = 1.0):
        omega = 2 * np.pi * kMotionFrequencyHz / FS
        transition = np.array([[2 * kMotionPoleRadius * np.cos(omega), -kMotionPoleRadius ** 2, 0.0],
                               [1.0, 0.0, 0.0],
                               [0.0, 0.0, noise_parameters["alpha"]]])
        observation = np.array([1.0, 0.0, 1.0])
        process_covariance = np.diag([process_variance, 0.0, noise_parameters["sig_e2"]])
        initial_covariance = np.diag([noise_parameters["sig_z2"], noise_parameters["sig_z2"],
                                      noise_parameters["sig_c2"]])
        self.kalman_filter_ = KalmanFilter(transition, observation, process_covariance,
                                           noise_parameters["sig_v2"] * measurement_scale, initial_covariance)

    def filter(self, measurements):
        return self.filterWithInnovation(measurements)[0]

    def filterWithInnovation(self, measurements) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """@return (ước lượng y, innovation, phương sai innovation)."""
        result = self.kalman_filter_.run(measurements)
        return result.states[..., 0], result.innovations, result.innovation_variances


def createFilter(key: str, noise_parameters: dict, tuning, measurement_scale: float = 1.0) -> IFilter:
    """@brief [DESIGN PATTERN - FACTORY METHOD] Tạo phương án lọc theo khóa raw, ma, kf1, kf2.
    - tuning là M (ma) hoặc q (kf1, kf2); raw bỏ qua.
    """
    if key == "raw":
        return RawFilter()
    if key == "ma":
        return MovingAverageFilter(tuning)
    if key == "kf1":
        return RandomWalkKalmanFilter(noise_parameters, tuning)
    return MotionKalmanFilter(noise_parameters, tuning, measurement_scale)


# ================================================================ đánh giá Monte Carlo
@dataclass
class TrialSet:
    """@brief Các lần thử Monte Carlo: số đo đã trừ mức nghỉ, y thật, kênh, tần số xung."""
    measurements: np.ndarray
    truths: np.ndarray
    channel_indices: np.ndarray
    frequencies: np.ndarray


def _computeRmse(estimates: np.ndarray, truths: np.ndarray) -> np.ndarray:
    error = (estimates - truths)[:, kSkipSamples:]
    return np.sqrt(np.nanmean(error ** 2, axis=1))


class MonteCarloEvaluator:
    """@brief Tạo các lần thử bán thực và chấm các phương án lọc bằng RMSE.
    - Mỗi lần thử: chèn một xung đã biết vào đoạn nghỉ thật.
    """

    def __init__(self, noise_parameters: dict, pulse_generator: PulseGenerator):
        self.noise_parameters_ = noise_parameters
        self.pulse_generator_ = pulse_generator

    def createTrials(self, segments: list[IdleSegment], repetitions: int) -> TrialSet:
        """@brief Mỗi đoạn nghỉ tạo repetitions lần thử; mức nghỉ b^ là trung vị của bản ghi."""
        max_length = max(len(segment.samples) for segment in segments)
        measurements, truths, channel_indices, frequencies = [], [], [], []
        for segment in segments:
            for _ in range(repetitions):
                pulse, frequency = self.pulse_generator_.createPulse(len(segment.samples))
                with_pulse = segment.samples + pulse
                measured = np.full(max_length, np.nan)
                truth = np.full(max_length, np.nan)
                measured[:len(segment.samples)] = with_pulse - np.median(with_pulse)
                truth[:len(segment.samples)] = pulse
                measurements.append(measured), truths.append(truth)
                channel_indices.append(segment.channel_index), frequencies.append(frequency)
        return TrialSet(np.array(measurements), np.array(truths), np.array(channel_indices), np.array(frequencies))

    def runMethod(self, key: str, measurements: np.ndarray, channel_indices: np.ndarray, tuning,
                  measurement_scale: float = 1.0) -> np.ndarray:
        """@brief Chạy một phương án trên mọi lần thử, mỗi kênh dùng tham số nhiễu của kênh đó."""
        output = np.full_like(measurements, np.nan)
        for channel_index, name in enumerate(kChannelNames):
            selected = channel_indices == channel_index
            if not selected.any():
                continue
            method = createFilter(key, self.noise_parameters_[name], tuning, measurement_scale)
            output[selected] = method.filter(measurements[selected])
        output[np.isnan(measurements)] = np.nan
        return output

    def selectTunings(self, trials: TrialSet) -> tuple[dict, dict]:
        """@return (RMSE trung bình theo lưới, tham số có RMSE nhỏ nhất) cho từng phương án có tham số."""
        sweep, best = {}, {}
        for key, grid in kSearchGrids.items():
            sweep[key] = [float(np.mean(_computeRmse(
                self.runMethod(key, trials.measurements, trials.channel_indices, tuning), trials.truths)))
                for tuning in grid]
            best[key] = grid[int(np.argmin(sweep[key]))]
        return sweep, best

    def computeRmseTable(self, trials: TrialSet, best: dict) -> tuple[dict, dict]:
        """@return (bảng RMSE, cải thiện, tỉ lệ thắng số đo thô; RMSE trung bình theo kênh)."""
        rmse_by_method = {}
        for key in kMethodKeys:
            estimates = self.runMethod(key, trials.measurements, trials.channel_indices, best.get(key))
            rmse_by_method[key] = _computeRmse(estimates, trials.truths)
        reference = rmse_by_method["raw"]
        table = {}
        for key, rmse in rmse_by_method.items():
            gain = 20 * np.log10(reference / rmse)
            table[key] = dict(rmse_mean=float(rmse.mean()), rmse_ci=float(1.96 * rmse.std() / np.sqrt(len(rmse))),
                              gain_db_mean=float(gain.mean()), gain_db_ci=float(1.96 * gain.std() / np.sqrt(len(rmse))),
                              win_vs_raw=float(np.mean(rmse < reference)))
        per_channel = {key: {name: float(rmse_by_method[key][trials.channel_indices == index].mean())
                             for index, name in enumerate(kChannelNames)} for key in rmse_by_method}
        return table, per_channel

    def computeMeasurementScaleSweep(self, trials: TrialSet, process_variance: float) -> list[float]:
        """@brief RMSE trung bình của KF2 khi nhân R với từng hệ số trong lưới độ nhạy."""
        return [float(np.mean(_computeRmse(
            self.runMethod("kf2", trials.measurements, trials.channel_indices, process_variance, scale),
            trials.truths))) for scale in kMeasurementScaleGrid]


def checkInnovation(segments: list[IdleSegment], noise_parameters: dict, process_variance: float) -> tuple[dict, np.ndarray]:
    """@brief Innovation chuẩn hóa của KF2 trên đoạn nghỉ (không chèn xung).
    @return (trung bình, phương sai, rho[1], dải tin cậy theo kênh; tự tương quan của kênh Center)
    """
    summary, center_autocorrelation = {}, None
    for channel_index, name in enumerate(kChannelNames):
        samples_list = [segment.samples for segment in segments if segment.channel_index == channel_index]
        max_length = max(len(samples) for samples in samples_list)
        measurements = np.full((len(samples_list), max_length), np.nan)
        for row, samples in enumerate(samples_list):
            measurements[row, :len(samples)] = samples - np.median(samples)
        _, innovations, variances = MotionKalmanFilter(noise_parameters[name], process_variance).filterWithInnovation(measurements)
        normalized = (innovations / np.sqrt(variances))[:, kSkipSamples:]
        lag_sums = np.zeros(kInnovationMaxLag + 1)
        count = 0
        for row in normalized:
            row = row[~np.isnan(row)]
            row = row - row.mean()
            lag_sums += [row[:len(row) - lag] @ row[lag:] for lag in range(kInnovationMaxLag + 1)]
            count += len(row)
        autocorrelation = lag_sums / lag_sums[0]
        summary[name] = dict(mean=float(np.nanmean(normalized)), var=float(np.nanvar(normalized)),
                             rho1=float(autocorrelation[1]), band=float(1.96 / np.sqrt(count)), n=int(count))
        if name == "Center":
            center_autocorrelation = autocorrelation
    return summary, center_autocorrelation


# ================================================================ lọc một bản ghi thật
@dataclass
class FilteredRecording:
    """@brief Một bản ghi thật của một kênh trước và sau lọc."""
    time: np.ndarray
    adc: np.ndarray                 # cả 5 kênh, trước lọc
    labels: list
    measurements: np.ndarray        # z[n] - b^ của kênh đang xét
    baseline: float                 # b^
    estimates: dict                 # khóa ma, kf1, kf2


class RecordingFilterer:
    """@brief Lọc một bản ghi thật bằng tham số nhiễu và tham số lọc đã chọn.
    - Mức nghỉ b^ lấy từ đoạn id0 của chính bản ghi (đủ 50 mẫu), nếu không thì từ cả bản ghi.
    """

    def __init__(self, noise_parameters: dict, best_tunings: dict):
        self.noise_parameters_ = noise_parameters
        self.best_tunings_ = best_tunings

    def filterRecording(self, path: Path, channel_index: int) -> FilteredRecording:
        time, adc, labels = load(path)
        samples = adc[:, channel_index].astype(float)
        is_idle = np.array([label == "id0" for label in labels])
        baseline = np.median(samples[is_idle]) if is_idle.sum() >= 50 else np.median(samples)
        measurements = (samples - baseline)[None, :]
        parameters = self.noise_parameters_[kChannelNames[channel_index]]
        estimates = {key: createFilter(key, parameters, self.best_tunings_[key]).filter(measurements)[0]
                     for key in ("ma", "kf1", "kf2")}
        return FilteredRecording(time, adc, labels, measurements[0], baseline, estimates)


# ================================================================ hình
def _applyStyle(pyplot) -> None:
    pyplot.rcParams.update({"font.family": ["Quicksand", "DejaVu Sans"], "font.size": 11,
                            "axes.edgecolor": "#A6A6A6", "axes.grid": True, "grid.color": "#D9D9D9",
                            "axes.spines.top": False, "axes.spines.right": False, "lines.linewidth": 1.75,
                            "figure.dpi": 150, "savefig.bbox": "tight", "legend.frameon": False})


def _computeWelchSpectrum(samples: np.ndarray, segment_length: int = 128):
    window = np.hanning(segment_length)
    step = segment_length // 2
    power, count = np.zeros(segment_length // 2 + 1), 0
    for first in range(0, len(samples) - segment_length + 1, step):
        piece = samples[first:first + segment_length] - samples[first:first + segment_length].mean()
        spectrum = np.fft.rfft(piece * window)
        power += np.abs(spectrum) ** 2
        count += 1
    power = power / max(count, 1) / (FS * (window ** 2).sum())
    power[1:-1] *= 2
    return np.fft.rfftfreq(segment_length, 1 / FS), power, count


def _shadeMotion(axes, time: np.ndarray, labels: list) -> None:
    has_person = np.array([label != "id0" for label in labels])
    start = None
    for n in range(len(has_person) + 1):
        if n < len(has_person) and has_person[n] and start is None:
            start = n
        if (n == len(has_person) or not has_person[n]) and start is not None:
            axes.axvspan(time[start], time[n - 1], color="#ED7D31", alpha=0.12, lw=0)
            start = None


@dataclass
class EvaluationOutcome:
    """@brief Mọi thứ do một lần đánh giá tạo ra, đủ để vẽ hình và in tóm tắt."""
    noise_parameters: dict
    summary: dict                           # nội dung results.json
    training_segments: list
    test_trials: TrialSet
    innovation_autocorrelation: np.ndarray  # kênh Center


class FigureWriter:
    """@brief Ghi các hình của báo cáo vào một thư mục.
    - Dùng backend không màn hình (Agg).
    """

    def __init__(self, output_directory: Path, circuit_model: CircuitModel):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as pyplot
        _applyStyle(pyplot)
        self.pyplot_ = pyplot
        self.output_directory_ = output_directory
        self.circuit_model_ = circuit_model

    def writeAll(self, outcome: EvaluationOutcome, filterer: RecordingFilterer) -> None:
        self.writeAutocorrelationFigure(outcome.noise_parameters)
        self.writePowerSpectrumFigure(outcome.noise_parameters, outcome.training_segments)
        self.writeSensitivityFigure(outcome.summary)
        self.writeInnovationFigure(outcome.summary, outcome.innovation_autocorrelation)
        self.writeMonteCarloExampleFigure(outcome, filterer)
        self.writeRealRecordingFigure(filterer)
        self.writeRmseFigure(outcome.summary)

    def writeAutocorrelationFigure(self, noise_parameters: dict) -> None:
        """@brief ACF của đoạn nghỉ, 5 kênh, cùng mô hình AR(1) đã khớp của kênh Center."""
        lags = np.arange(kMaxLag + 1)
        figure, axes = self.pyplot_.subplots(figsize=(6.4, 3.4))
        for name in kChannelNames:
            axes.plot(lags, noise_parameters[name]["rho"], marker="o", ms=3, label=name)
        alpha = noise_parameters["Center"]["alpha"]
        sig_c2, sig_z2 = noise_parameters["Center"]["sig_c2"], noise_parameters["Center"]["sig_z2"]
        model = np.r_[1.0, sig_c2 / sig_z2 * alpha ** lags[1:]]
        axes.plot(lags, model, "k--", lw=1.2, label="AR(1) khớp, kênh Center")
        axes.set_xlabel("lag l (mẫu, 10 ms)")
        axes.set_ylabel("ρ̂_z[l]")
        axes.legend(ncol=2, fontsize=9)
        self.saveFigure(figure, "acf_idle.png")

    def writePowerSpectrumFigure(self, noise_parameters: dict, training_segments: list) -> None:
        """@brief PSD Welch của đoạn nghỉ kênh Center, so với mô hình AR(1) + trắng và dạng |H|^2 của mạch."""
        power_sum, frequencies, count = 0, None, 0
        for segment in training_segments:
            if segment.channel_index != 4:
                continue
            frequencies, power, segment_count = _computeWelchSpectrum(segment.samples)
            power_sum = power_sum + power * segment_count
            count += segment_count
        power = power_sum / count
        parameters = noise_parameters["Center"]
        omega = 2 * np.pi * frequencies / FS
        model = 2 / FS * (parameters["sig_e2"] / np.abs(1 - parameters["alpha"] * np.exp(-1j * omega)) ** 2
                          + parameters["sig_v2"])
        figure, axes = self.pyplot_.subplots(figsize=(6.4, 3.4))
        axes.semilogy(frequencies, power, color=kColors["kf2"], label=f"Welch, đoạn nghỉ ({count} đoạn 128 mẫu)")
        axes.semilogy(frequencies, model, "k--", lw=1.2, label="AR(1) + trắng (tham số ước lượng)")
        gain = self.circuit_model_.computeMagnitudeResponse(frequencies) ** 2
        in_band = (frequencies > 2) & (frequencies < 8)
        axes.semilogy(frequencies, gain * power[in_band].mean() / gain[in_band].mean(), color=kColors["ma"], lw=1,
                      label="|H|² của mạch (dịch theo mức)")
        axes.set_xlabel("f (Hz)")
        axes.set_ylabel("PSD (LSB²/Hz)")
        axes.set_xlim(0, 50)
        axes.legend(fontsize=9)
        self.saveFigure(figure, "psd_idle.png")

    def writeSensitivityFigure(self, summary: dict) -> None:
        """@brief RMSE theo q của KF1, KF2 và theo hệ số nhân R của KF2."""
        figure, axes_pair = self.pyplot_.subplots(1, 2, figsize=(9.6, 3.3))
        for key, label in [("kf1", "KF1"), ("kf2", "KF2")]:
            axes_pair[0].semilogx(summary["grid"][key], summary["sweep"][key], marker="o",
                                  color=kColors[key], label=label)
        axes_pair[0].set_xlabel("q (phương sai nhiễu quá trình của y)")
        axes_pair[0].set_ylabel("RMSE trung bình (LSB)")
        axes_pair[0].set_title("Theo Q (nửa hiệu chuẩn)", fontsize=11)
        axes_pair[0].legend()
        axes_pair[1].semilogx(summary["r_grid"], summary["r_sweep"], marker="o", color=kColors["kf2"])
        axes_pair[1].set_xlabel("R / σ̂_v²")
        axes_pair[1].set_title("KF2 theo R (nửa kiểm tra)", fontsize=11)
        self.saveFigure(figure, "sensitivity.png")

    def writeInnovationFigure(self, summary: dict, autocorrelation: np.ndarray) -> None:
        """@brief Tự tương quan của innovation chuẩn hóa (Center) và dải ±1,96/√N."""
        figure, axes = self.pyplot_.subplots(figsize=(6.4, 3.0))
        band = summary["innovation"]["Center"]["band"]
        axes.bar(np.arange(1, 21), autocorrelation[1:], color=kColors["kf2"], width=0.6)
        axes.axhline(band, color=kColors["ma"], ls="--", lw=1)
        axes.axhline(-band, color=kColors["ma"], ls="--", lw=1)
        axes.set_xticks(range(0, 21, 5))
        axes.set_xlabel("lag l")
        axes.set_ylabel("ρ̂ của innovation")
        self.saveFigure(figure, "innovation_acf.png")

    def writeMonteCarloExampleFigure(self, outcome: EvaluationOutcome, filterer: RecordingFilterer) -> None:
        """@brief Một lần thử Monte Carlo của kênh Center: số đo, trung bình trượt, KF2 và y thật."""
        trials, best = outcome.test_trials, filterer.best_tunings_
        trial_index = int(np.flatnonzero(trials.channel_indices == 4)[3])
        time = np.arange(np.sum(~np.isnan(trials.measurements[trial_index]))) / FS
        measurement = trials.measurements[trial_index:trial_index + 1]
        parameters = outcome.noise_parameters["Center"]
        figure, axes = self.pyplot_.subplots(figsize=(9.6, 3.3))
        axes.plot(time, measurement[0, :len(time)], color=kColors["raw"], lw=1, label="z[n] − b̂ (số đo)")
        axes.plot(time, createFilter("ma", parameters, best["ma"]).filter(measurement)[0, :len(time)],
                  color=kColors["ma"], lw=1.2, label="Trung bình trượt")
        axes.plot(time, createFilter("kf2", parameters, best["kf2"]).filter(measurement)[0, :len(time)],
                  color=kColors["kf2"], label="KF2")
        axes.plot(time, trials.truths[trial_index, :len(time)], color=kColors["truth"], ls="--",
                  label="y[n] thật (đã chèn)")
        axes.set_xlabel("t (s)")
        axes.set_ylabel("LSB")
        axes.legend(ncol=4, fontsize=9)
        self.saveFigure(figure, "mc_example.png")

    def writeRealRecordingFigure(self, filterer: RecordingFilterer) -> None:
        """@brief Một bản ghi thật (tb/cot3, kênh Center) trước và sau lọc."""
        path = recordings("tb/cot3")[0]
        filtered = filterer.filterRecording(path, 4)
        figure, axes = self.pyplot_.subplots(figsize=(9.6, 3.3))
        _shadeMotion(axes, filtered.time, filtered.labels)
        axes.plot(filtered.time, filtered.measurements, color=kColors["raw"], lw=1, label="z[n] − b̂ (số đo)")
        axes.plot(filtered.time, filtered.estimates["kf1"], color=kColors["kf1"], lw=1.2, label="KF1")
        axes.plot(filtered.time, filtered.estimates["kf2"], color=kColors["kf2"], label="KF2: ŷ[n]")
        axes.set_xlabel("t (s)")
        axes.set_ylabel("LSB")
        axes.set_title(f"tb/cot3, {path.stem}, kênh Center (vùng tô: có người trong lưới)", fontsize=10)
        axes.legend(ncol=3, fontsize=9)
        self.saveFigure(figure, "real_example.png")

    def writeRmseFigure(self, summary: dict) -> None:
        """@brief RMSE trung bình của bốn phương án, thanh lỗi là khoảng tin cậy 95%."""
        table = summary["table"]
        figure, axes = self.pyplot_.subplots(figsize=(6.4, 3.0))
        labels = ["Số đo thô", "Trung bình trượt", "KF1", "KF2"]
        axes.bar(labels, [table[key]["rmse_mean"] for key in kMethodKeys],
                 yerr=[table[key]["rmse_ci"] for key in kMethodKeys],
                 color=[kColors[key] for key in kMethodKeys], width=0.55, capsize=4)
        axes.set_ylabel("RMSE (LSB)")
        self.saveFigure(figure, "mc_rmse.png")

    def saveFigure(self, figure, file_name: str) -> None:
        figure.savefig(self.output_directory_ / file_name)
        self.pyplot_.close(figure)


# ================================================================ pipeline đánh giá
def _writeJson(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")


def _printSummary(noise_parameters: dict, summary: dict) -> None:
    print("\nTham số nhiễu (nửa hiệu chuẩn):")
    for name, parameters in noise_parameters.items():
        print(f"  {name:6s} b^={parameters['b']:.1f} alpha^={parameters['alpha']:.3f} {parameters['alpha_ci']} "
              f"sig_e2^={parameters['sig_e2']:.1f} sig_v2^(thô)={parameters['sig_v2_raw']:.2f} "
              f"sig_z={np.sqrt(parameters['sig_z2']):.1f} |Acos|={parameters['a50_abs_median']:.2f}")
    print("\nMonte Carlo (nửa kiểm tra):")
    for key, row in summary["table"].items():
        print(f"  {key:4s} RMSE {row['rmse_mean']:.2f} ± {row['rmse_ci']:.2f} LSB, "
              f"cải thiện {row['gain_db_mean']:.2f} ± {row['gain_db_ci']:.2f} dB, "
              f"tốt hơn thô {100 * row['win_vs_raw']:.0f}%")
    print("\nInnovation KF2 (chuẩn hóa):")
    for name, row in summary["innovation"].items():
        print(f"  {name:6s} TB {row['mean']:.3f} PS {row['var']:.2f} rho1 {row['rho1']:.3f} (dải ±{row['band']:.3f})")


class EvaluationPipeline:
    """@brief Chạy toàn bộ đánh giá: hiệu chuẩn, chọn tham số, Monte Carlo, độ nhạy, innovation, hình.
    - Ghi params.json, results.json và các hình vào thư mục kết quả.
    - Cùng dữ liệu cho cùng kết quả (seed cố định).
    """

    @dataclass
    class Dependencies:
        dataset_reader: DatasetReader
        noise_calibrator: NoiseCalibrator
        circuit_model: CircuitModel

    def __init__(self, dependencies: "EvaluationPipeline.Dependencies"):
        self.dependencies_ = dependencies

    def run(self, output_directory: Path) -> EvaluationOutcome:
        reader = self.dependencies_.dataset_reader
        output_directory.mkdir(parents=True, exist_ok=True)
        random_generator = np.random.default_rng(kSeed)
        segments = reader.readIdleSegments()
        training_segments, test_segments = splitSegments(segments)
        noise_parameters = self.dependencies_.noise_calibrator.calibrate(training_segments)
        _writeJson(output_directory / "params.json", noise_parameters)
        print(f"đoạn nghỉ: {len(segments)} (hiệu chuẩn {len(training_segments)}, kiểm tra {len(test_segments)})")

        peaks, peak_count = reader.readMotionPeaks()
        print(f"đỉnh khi có người: P10 {peaks[0]:.0f}, trung vị {peaks[1]:.0f}, P90 {peaks[2]:.0f} LSB "
              f"({peak_count} kênh-file)")
        evaluator = MonteCarloEvaluator(noise_parameters,
                                        PulseGenerator(random_generator, (peaks[0], peaks[2]),
                                                       self.dependencies_.circuit_model))

        # 1) chọn tham số trên nửa hiệu chuẩn
        training_trials = evaluator.createTrials(training_segments, 2)
        sweep, best = evaluator.selectTunings(training_trials)
        print("tham số chọn:", best)

        # 2) Monte Carlo trên nửa kiểm tra
        test_trials = evaluator.createTrials(test_segments, 5)
        table, per_channel = evaluator.computeRmseTable(test_trials, best)

        # 3) độ nhạy với R của KF2 (Q giữ ở giá trị đã chọn)
        r_sweep = evaluator.computeMeasurementScaleSweep(test_trials, best["kf2"])

        # 4) innovation của KF2 trên đoạn nghỉ kiểm tra (không chèn xung)
        innovation, innovation_autocorrelation = checkInnovation(test_segments, noise_parameters, best["kf2"])

        summary = dict(peaks=peaks, n_peaks=peak_count, best=best, sweep=sweep, grid=kSearchGrids, table=table,
                       per_channel=per_channel, r_grid=kMeasurementScaleGrid, r_sweep=r_sweep,
                       innovation=innovation, n_train_trials=int(len(training_trials.measurements)),
                       n_test_trials=int(len(test_trials.measurements)), n_segments=len(segments))
        _writeJson(output_directory / "results.json", summary)

        outcome = EvaluationOutcome(noise_parameters, summary, training_segments, test_trials,
                                    innovation_autocorrelation)
        FigureWriter(output_directory, self.dependencies_.circuit_model).writeAll(
            outcome, RecordingFilterer(noise_parameters, best))
        _printSummary(noise_parameters, summary)
        return outcome


# ================================================================ giao diện
class RecordingViewer:
    """@brief Cửa sổ xem từng bản ghi thật trước và sau lọc.
    - Chọn kênh bằng nút radio, chuyển bản ghi bằng hai nút.
    - Cần params.json và results.json do EvaluationPipeline tạo.
    @thread Chỉ dùng trên luồng giao diện của matplotlib.
    """

    def __init__(self, scope: str, output_directory: Path):
        parameters_path = output_directory / "params.json"
        results_path = output_directory / "results.json"
        if not (parameters_path.exists() and results_path.exists()):
            raise SystemExit(f"chưa có {parameters_path}: chạy 'python kalman_pir.py evaluate' trước")
        import matplotlib.pyplot as pyplot
        _applyStyle(pyplot)
        self.pyplot_ = pyplot
        self.filterer_ = RecordingFilterer(json.loads(parameters_path.read_text(encoding="utf-8")),
                                           json.loads(results_path.read_text(encoding="utf-8"))["best"])
        self.files_ = [path for scenario in resolve(scope) for path in recordings(scenario)]
        self.file_index_ = 0
        self.channel_index_ = 4

    def run(self) -> None:
        from matplotlib.widgets import Button, RadioButtons
        self.figure_ = self.pyplot_.figure(figsize=(12, 6.5))
        self.raw_axes_ = self.figure_.add_axes([0.22, 0.56, 0.75, 0.36])
        self.filtered_axes_ = self.figure_.add_axes([0.22, 0.10, 0.75, 0.36], sharex=self.raw_axes_)
        self.channel_selector_ = RadioButtons(self.figure_.add_axes([0.02, 0.50, 0.13, 0.30]), kChannelNames, active=4)
        self.previous_button_ = Button(self.figure_.add_axes([0.02, 0.25, 0.06, 0.06]), "◀ Trước")
        self.next_button_ = Button(self.figure_.add_axes([0.09, 0.25, 0.06, 0.06]), "Sau ▶")
        self.channel_selector_.on_clicked(self.selectChannel)
        self.previous_button_.on_clicked(self.showPreviousRecording)
        self.next_button_.on_clicked(self.showNextRecording)
        self.figure_.text(0.02, 0.92, "Vùng tô cam: có người trong lưới\n(nhãn id ≠ id0)", fontsize=9)
        self.drawRecording()
        self.pyplot_.show()

    def selectChannel(self, channel_name: str) -> None:
        self.channel_index_ = kChannelNames.index(channel_name)
        self.drawRecording()

    def showPreviousRecording(self, _event=None) -> None:
        self.file_index_ = (self.file_index_ - 1) % len(self.files_)
        self.drawRecording()

    def showNextRecording(self, _event=None) -> None:
        self.file_index_ = (self.file_index_ + 1) % len(self.files_)
        self.drawRecording()

    def drawRecording(self) -> None:
        path = self.files_[self.file_index_]
        filtered = self.filterer_.filterRecording(path, self.channel_index_)
        for axes in (self.raw_axes_, self.filtered_axes_):
            axes.clear()
            _shadeMotion(axes, filtered.time, filtered.labels)
        self.raw_axes_.plot(filtered.time, filtered.adc[:, self.channel_index_], color=kColors["raw"], lw=1,
                            label="z[n] (trước lọc)")
        self.raw_axes_.axhline(filtered.baseline, color=kColors["truth"], ls="--", lw=1,
                               label=f"b̂ = {filtered.baseline:.0f}")
        self.raw_axes_.set_ylabel("ADC (LSB)")
        self.raw_axes_.legend(loc="upper right", ncol=2, fontsize=9)
        self.raw_axes_.set_title(f"{path.parent.relative_to(ROOT / 'Dataset').as_posix()}/{path.name}  "
                                 f"({self.file_index_ + 1}/{len(self.files_)}), "
                                 f"kênh {kChannelNames[self.channel_index_]}", fontsize=10)
        self.filtered_axes_.plot(filtered.time, filtered.measurements, color=kColors["raw"], lw=1, label="z[n] − b̂")
        self.filtered_axes_.plot(filtered.time, filtered.estimates["ma"], color=kColors["ma"], lw=1,
                                 label="Trung bình trượt")
        self.filtered_axes_.plot(filtered.time, filtered.estimates["kf2"], color=kColors["kf2"],
                                 label="Kalman (KF2): ŷ[n]")
        self.filtered_axes_.set_xlabel("t (s)")
        self.filtered_axes_.set_ylabel("LSB (sau lọc)")
        self.filtered_axes_.legend(loc="upper right", ncol=3, fontsize=9)
        self.figure_.canvas.draw_idle()


# ================================================================ dòng lệnh
def parseArguments(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("cmd", choices=["calibrate", "evaluate", "gui"])
    parser.add_argument("scope", nargs="?", default="tb/cot3", help="nhóm hoặc kịch bản cho gui")
    parser.add_argument("--out", type=Path, default=ROOT / "figures" / "kalman")
    return parser.parse_args(argv)


def runCalibrateCommand(output_directory: Path) -> None:
    output_directory.mkdir(parents=True, exist_ok=True)
    training_segments = splitSegments(DatasetReader().readIdleSegments())[0]
    noise_parameters = NoiseCalibrator().calibrate(training_segments)
    _writeJson(output_directory / "params.json", noise_parameters)
    for name, parameters in noise_parameters.items():
        print(name, {key: parameters[key] for key in ("b", "alpha", "sig_e2", "sig_v2_raw", "a50_abs_median")})


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    arguments = parseArguments()
    if arguments.cmd == "calibrate":
        runCalibrateCommand(arguments.out)
    elif arguments.cmd == "evaluate":
        EvaluationPipeline(EvaluationPipeline.Dependencies(
            DatasetReader(), NoiseCalibrator(), CircuitModel())).run(arguments.out)
    else:
        RecordingViewer(arguments.scope, arguments.out).run()


if __name__ == "__main__":
    main()
