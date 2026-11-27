"""Bộ lọc Wiener FIR nhân quả (phần của Vũ Minh Đức)."""
import numpy as np

from i_filter import IFilter


# Giải Wiener-Hopf bằng ma trận Toeplitz M x M như bản gốc của Đức. Khác bản gốc: R_y lấy từ dữ liệu
# (R_y = R_d - R_{c+v}, tín hiệu và nhiễu không tương quan), không giả định R_s = 0,7 R_z.
def createWienerCoefficients(measurement_autocorrelation, noise_autocorrelation, taps: int) -> np.ndarray:
    """@brief Hệ số h_W[0..M-1] của Wiener FIR nhân quả ước lượng y[n] từ d[n], ..., d[n-M+1].
    @param measurement_autocorrelation R_d[l], l = 0..M-1
    @param noise_autocorrelation R_{c+v}[l], l = 0..M-1
    """
    measurement = np.asarray(measurement_autocorrelation[:taps], dtype=float)
    signal = measurement - np.asarray(noise_autocorrelation[:taps], dtype=float)
    lags = np.abs(np.subtract.outer(np.arange(taps), np.arange(taps)))
    return np.linalg.solve(measurement[lags], signal)            # Toeplitz(R_d) h_W = R_y


class WienerFilter(IFilter):
    """@brief [DESIGN PATTERN - STRATEGY] Wiener FIR nhân quả M hệ số, không trễ.
    - Tự tương quan của số đo và của nhiễu lấy từ tham số hiệu chuẩn của kênh (acf_motion, acf_noise).
    - Tham số: số hệ số M.
    """
    key, label = "wiener", "Wiener FIR"

    def __init__(self, noise_parameters: dict, taps: int):
        self.coefficients_ = createWienerCoefficients(noise_parameters["acf_motion"],
                                                      noise_parameters["acf_noise"], taps)

    def getCoefficients(self) -> np.ndarray:
        return self.coefficients_

    def filter(self, measurements):
        output = np.full_like(measurements, np.nan)
        for row, series in enumerate(measurements):
            valid = ~np.isnan(series)               # NaN chỉ nằm ở cuối chuỗi (phần đệm)
            length = int(valid.sum())
            output[row, :length] = np.convolve(series[:length], self.coefficients_)[:length]
        return output
