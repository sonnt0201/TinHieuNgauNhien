"""Thư mục các module thuật toán cho Người A"""
from .statistics_m2 import estimate_statistics_and_neff
from .psd_m2 import compute_sensor_coherence, estimate_welch_psd
from .wiener_m3 import design_fir_wiener_filter, apply_wiener_filter, analyze_residual
from .evaluation_m4 import run_monte_carlo_simulation

__all__ = [
    'estimate_statistics_and_neff',
    'compute_sensor_coherence',
    'estimate_welch_psd',
    'design_fir_wiener_filter',
    'apply_wiener_filter',
    'analyze_residual',
    'run_monte_carlo_simulation'
    'plot_acf_m2',                   # <-- BỔ SUNG
    'plot_psd_m2',                   # <-- BỔ SUNG
    'plot_filter_comparison_m3'      # <-- BỔ SUNG
]