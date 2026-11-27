"""Hiệu chuẩn nhiễu từ đoạn nghỉ và ước lượng tự tương quan của đoạn có người."""
from dataclasses import dataclass

import numpy as np

from constants import (kBootstrapRepetitions, kChannelNames, kConfidencePercentiles, kMaxLag,
                       kQuantizationVariance, kSeed, kWienerMaxTaps)
from dataset_reader import IdleSegment, MotionSegment


@dataclass
class _SegmentStatistics:
    level: float                    # mu^
    mains_amplitude: float          # A cos(phi)^
    lag_sums: np.ndarray            # tổng tích trễ, chưa chia N
    sample_count: int


def _computeLagSums(samples: np.ndarray, max_lag: int) -> np.ndarray:
    return np.array([samples[:len(samples) - lag] @ samples[lag:] for lag in range(max_lag + 1)])


def _computeSegmentStatistics(samples: np.ndarray, max_lag: int = kMaxLag) -> _SegmentStatistics:
    index = np.arange(len(samples))
    level = samples.mean()
    centered = samples - level
    mains_amplitude = np.mean(centered * (-1.0) ** index)
    centered = centered - mains_amplitude * (-1.0) ** index
    return _SegmentStatistics(level, mains_amplitude, _computeLagSums(centered, max_lag), len(samples))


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
    - Cho mỗi kênh: tự tương quan của nhiễu đến lag 39, dùng để thiết kế Wiener.
    - Cùng đầu vào cho cùng kết quả (seed cố định).
    """

    def calibrate(self, segments: list[IdleSegment]) -> dict:
        """@return Từ điển tên kênh -> tham số nhiễu; khóa trùng với params.json."""
        random_generator = np.random.default_rng(kSeed)
        parameters = {}
        for channel_index, name in enumerate(kChannelNames):
            channel_segments = [segment for segment in segments if segment.channel_index == channel_index]
            statistics = [_computeSegmentStatistics(segment.samples) for segment in channel_segments]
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
            # tự tương quan dài hơn cho Wiener: cùng cách trừ mu^ và thành phần 50 Hz
            long_lag_sums = sum(_computeSegmentStatistics(segment.samples, kWienerMaxTaps - 1).lag_sums
                                for segment in channel_segments)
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
                rho=[float(value) for value in estimate["R"] / estimate["R"][0]],
                acf_noise=[float(value) for value in long_lag_sums / sample_counts.sum()])
        return parameters


class MotionCalibrator:
    """@brief Ước lượng tự tương quan của số đo khi có người, theo từng kênh, đến lag 39.
    - Dùng để thiết kế Wiener: R_d (số đo) và R_y = R_d - R_{c+v} (tín hiệu).
    """

    def calibrate(self, segments: list[MotionSegment]) -> dict:
        """@return Từ điển tên kênh -> {acf_motion, n_motion_seg, n_motion_samples}."""
        result = {}
        for channel_index, name in enumerate(kChannelNames):
            channel_segments = [segment for segment in segments if segment.channel_index == channel_index]
            lag_sums = sum(_computeLagSums(segment.samples, kWienerMaxTaps - 1) for segment in channel_segments)
            sample_count = sum(len(segment.samples) for segment in channel_segments)
            result[name] = dict(acf_motion=[float(value) for value in lag_sums / sample_count],
                                n_motion_seg=len(channel_segments), n_motion_samples=int(sample_count))
        return result
