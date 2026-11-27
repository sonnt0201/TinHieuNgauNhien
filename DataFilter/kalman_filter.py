"""Bộ lọc Kalman (phần của Nguyễn Thái Sơn)."""
from dataclasses import dataclass

import numpy as np

from constants import kMotionFrequencyHz, kMotionPoleRadius, kSamplingRateHz
from i_filter import IFilter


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


class MotionKalmanFilter(IFilter):
    """@brief [DESIGN PATTERN - STRATEGY] Kalman: y là AR(2) quanh 1,5 Hz, nhiễu màu c là AR(1) trong trạng thái.
    - Trạng thái [y_k, y_{k-1}, c_k]; tham số: phương sai nhiễu quá trình q.
    - measurement_scale nhân R để khảo sát độ nhạy.
    """
    key, label = "kalman", "Kalman"

    def __init__(self, noise_parameters: dict, process_variance: float, measurement_scale: float = 1.0):
        omega = 2 * np.pi * kMotionFrequencyHz / kSamplingRateHz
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
