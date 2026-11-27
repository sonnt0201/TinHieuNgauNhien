"""Mô hình mạch khuếch đại - lọc hai tầng của nút cảm biến PIR."""
import numpy as np

from constants import kCircuitSections, kNominalGain, kSamplingRateHz


class CircuitModel:
    """@brief Mô hình mạch khuếch đại - lọc hai tầng (hệ LTI, bốn đoạn bậc một).
    - Dùng để biến xung ngõ vào x[n] thành y[n] = (h*x)[n].
    """

    def __init__(self, sections=kCircuitSections, gain=kNominalGain):
        self.sections_ = sections
        self.gain_ = gain

    def filterSignal(self, signal: np.ndarray) -> np.ndarray:
        """@brief y = (h*x), x có dạng (..., N), lấy mẫu ở 100 Hz."""
        output = np.array(signal, dtype=float)
        bilinear_constant = 2 * kSamplingRateHz           # biến đổi song tuyến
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
