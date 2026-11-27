"""Đánh giá Monte Carlo trên dữ liệu bán thực và kiểm tra innovation."""
from dataclasses import dataclass

import numpy as np

from circuit_model import CircuitModel
from constants import (kChannelNames, kInnovationMaxLag, kMeasurementScaleGrid, kMethodKeys,
                       kPulseCyclesRange, kPulseFrequencyRangeHz, kSamplingRateHz, kSearchGrids, kSkipSamples)
from dataset_reader import IdleSegment
from filter_factory import createFilter
from kalman_filter import MotionKalmanFilter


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
            duration = int(round(generator.uniform(*kPulseCyclesRange) / frequency * kSamplingRateHz))
            if duration <= length - kSkipSamples - 20:
                break
        else:
            frequency, duration = 3.0, length - kSkipSamples - 20
        start = int(generator.integers(kSkipSamples, length - duration - 10))
        time = np.arange(duration) / kSamplingRateHz
        input_signal = np.zeros(length)
        input_signal[start:start + duration] = np.hanning(duration) * np.sin(2 * np.pi * frequency * time)
        output_signal = self.circuit_model_.filterSignal(input_signal)
        peak = np.exp(generator.uniform(*np.log(self.peak_range_)))
        return output_signal / np.abs(output_signal).max() * peak, frequency


@dataclass
class TrialSet:
    """@brief Các lần thử Monte Carlo: số đo đã trừ mức nghỉ, y thật, kênh, tần số xung."""
    measurements: np.ndarray
    truths: np.ndarray
    channel_indices: np.ndarray
    frequencies: np.ndarray


def computeRmse(estimates: np.ndarray, truths: np.ndarray) -> np.ndarray:
    """@brief RMSE của từng lần thử, bỏ 0,3 s đầu."""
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
        """@brief Chạy một phương án trên mọi lần thử, mỗi kênh dùng tham số của kênh đó."""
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
            sweep[key] = [float(np.mean(computeRmse(
                self.runMethod(key, trials.measurements, trials.channel_indices, tuning), trials.truths)))
                for tuning in grid]
            best[key] = grid[int(np.argmin(sweep[key]))]
        return sweep, best

    def computeRmseTable(self, trials: TrialSet, best: dict) -> tuple[dict, dict]:
        """@return (bảng RMSE, cải thiện, tỉ lệ thắng số đo thô; RMSE trung bình theo kênh)."""
        rmse_by_method = {}
        for key in kMethodKeys:
            estimates = self.runMethod(key, trials.measurements, trials.channel_indices, best.get(key))
            rmse_by_method[key] = computeRmse(estimates, trials.truths)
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
        """@brief RMSE trung bình của Kalman khi nhân R với từng hệ số trong lưới độ nhạy."""
        return [float(np.mean(computeRmse(
            self.runMethod("kalman", trials.measurements, trials.channel_indices, process_variance, scale),
            trials.truths))) for scale in kMeasurementScaleGrid]


def checkInnovation(segments: list[IdleSegment], noise_parameters: dict, process_variance: float) -> tuple[dict, np.ndarray]:
    """@brief Innovation chuẩn hóa của Kalman trên đoạn nghỉ (không chèn xung).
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
