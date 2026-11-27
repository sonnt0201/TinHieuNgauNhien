"""Tạo phương án lọc theo khóa."""
from baseline_filters import MovingAverageFilter, RawFilter
from i_filter import IFilter
from kalman_filter import MotionKalmanFilter
from wiener_filter import WienerFilter


def createFilter(key: str, noise_parameters: dict, tuning, measurement_scale: float = 1.0) -> IFilter:
    """@brief [DESIGN PATTERN - FACTORY METHOD] Tạo phương án lọc theo khóa raw, ma, wiener, kalman.
    - tuning là M (ma, wiener) hoặc q (kalman); raw bỏ qua.
    - measurement_scale chỉ dùng cho kalman.
    """
    if key == "raw":
        return RawFilter()
    if key == "ma":
        return MovingAverageFilter(tuning)
    if key == "wiener":
        return WienerFilter(noise_parameters, tuning)
    return MotionKalmanFilter(noise_parameters, tuning, measurement_scale)
