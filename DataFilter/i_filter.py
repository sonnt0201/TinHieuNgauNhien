"""Giao diện chung của các phương án lọc."""
from abc import ABC, abstractmethod

import numpy as np


class IFilter(ABC):
    """@brief [DESIGN PATTERN - STRATEGY] Một phương án ước lượng y[n] từ số đo đã trừ mức nghỉ.
    - Nhận mảng (chuỗi, mẫu) của một kênh, trả về mảng cùng hình dạng; NaN đánh dấu hết dữ liệu.
    - key và label định danh phương án trong kết quả và hình.
    """
    key: str
    label: str

    @abstractmethod
    def filter(self, measurements: np.ndarray) -> np.ndarray:
        """@brief Ước lượng y[n]."""
