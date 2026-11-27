"""Hình cho báo cáo và slide."""
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from circuit_model import CircuitModel
from constants import kChannelNames, kColors, kMaxLag, kMethodKeys, kMethodLabels, kSamplingRateHz
from dataset_reader import listRecordings
from filter_factory import createFilter
from monte_carlo_evaluator import TrialSet
from recording_filterer import RecordingFilterer


def applyStyle(pyplot) -> None:
    """@brief Kiểu hình chung: Quicksand, lưới xám nhạt, không khung trên/phải."""
    pyplot.rcParams.update({"font.family": ["Quicksand", "DejaVu Sans"], "font.size": 11,
                            "axes.edgecolor": "#A6A6A6", "axes.grid": True, "grid.color": "#D9D9D9",
                            "axes.spines.top": False, "axes.spines.right": False, "lines.linewidth": 1.75,
                            "figure.dpi": 150, "savefig.bbox": "tight", "legend.frameon": False})


def shadeMotion(axes, time: np.ndarray, labels: list) -> None:
    """@brief Tô cam các khoảng có người trong lưới (nhãn khác id0)."""
    has_person = np.array([label != "id0" for label in labels])
    start = None
    for n in range(len(has_person) + 1):
        if n < len(has_person) and has_person[n] and start is None:
            start = n
        if (n == len(has_person) or not has_person[n]) and start is not None:
            axes.axvspan(time[start], time[n - 1], color="#ED7D31", alpha=0.12, lw=0)
            start = None


def _computeWelchSpectrum(samples: np.ndarray, segment_length: int = 128):
    window = np.hanning(segment_length)
    step = segment_length // 2
    power, count = np.zeros(segment_length // 2 + 1), 0
    for first in range(0, len(samples) - segment_length + 1, step):
        piece = samples[first:first + segment_length] - samples[first:first + segment_length].mean()
        spectrum = np.fft.rfft(piece * window)
        power += np.abs(spectrum) ** 2
        count += 1
    power = power / max(count, 1) / (kSamplingRateHz * (window ** 2).sum())
    power[1:-1] *= 2
    return np.fft.rfftfreq(segment_length, 1 / kSamplingRateHz), power, count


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
        applyStyle(pyplot)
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
        omega = 2 * np.pi * frequencies / kSamplingRateHz
        model = 2 / kSamplingRateHz * (parameters["sig_e2"] / np.abs(1 - parameters["alpha"] * np.exp(-1j * omega)) ** 2
                                       + parameters["sig_v2"])
        figure, axes = self.pyplot_.subplots(figsize=(6.4, 3.4))
        axes.semilogy(frequencies, power, color=kColors["kalman"], label=f"Welch, đoạn nghỉ ({count} đoạn 128 mẫu)")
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
        """@brief RMSE theo q của Kalman và theo hệ số nhân R của Kalman."""
        figure, axes_pair = self.pyplot_.subplots(1, 2, figsize=(9.6, 3.3))
        axes_pair[0].semilogx(summary["grid"]["kalman"], summary["sweep"]["kalman"], marker="o", color=kColors["kalman"])
        axes_pair[0].set_xlabel("q (phương sai nhiễu quá trình của y)")
        axes_pair[0].set_ylabel("RMSE trung bình (LSB)")
        axes_pair[0].set_title("Theo Q (nửa hiệu chuẩn)", fontsize=11)
        axes_pair[1].semilogx(summary["r_grid"], summary["r_sweep"], marker="o", color=kColors["kalman"])
        axes_pair[1].set_xlabel("R / σ̂_v²")
        axes_pair[1].set_title("Kalman theo R (nửa kiểm tra)", fontsize=11)
        self.saveFigure(figure, "sensitivity.png")

    def writeInnovationFigure(self, summary: dict, autocorrelation: np.ndarray) -> None:
        """@brief Tự tương quan của innovation chuẩn hóa (Center) và dải ±1,96/√N."""
        figure, axes = self.pyplot_.subplots(figsize=(6.4, 3.0))
        band = summary["innovation"]["Center"]["band"]
        axes.bar(np.arange(1, 21), autocorrelation[1:], color=kColors["kalman"], width=0.6)
        axes.axhline(band, color=kColors["ma"], ls="--", lw=1)
        axes.axhline(-band, color=kColors["ma"], ls="--", lw=1)
        axes.set_xticks(range(0, 21, 5))
        axes.set_xlabel("lag l")
        axes.set_ylabel("ρ̂ của innovation")
        self.saveFigure(figure, "innovation_acf.png")

    def writeMonteCarloExampleFigure(self, outcome: EvaluationOutcome, filterer: RecordingFilterer) -> None:
        """@brief Một lần thử Monte Carlo của kênh Center: số đo, Wiener, Kalman và y thật."""
        trials, best = outcome.test_trials, filterer.getBestTunings()
        trial_index = int(np.flatnonzero(trials.channel_indices == 4)[3])
        time = np.arange(np.sum(~np.isnan(trials.measurements[trial_index]))) / kSamplingRateHz
        measurement = trials.measurements[trial_index:trial_index + 1]
        parameters = outcome.noise_parameters["Center"]
        figure, axes = self.pyplot_.subplots(figsize=(9.6, 3.3))
        axes.plot(time, measurement[0, :len(time)], color=kColors["raw"], lw=1, label="z[n] − b̂ (số đo)")
        axes.plot(time, createFilter("wiener", parameters, best["wiener"]).filter(measurement)[0, :len(time)],
                  color=kColors["wiener"], lw=1.2, label="Wiener FIR")
        axes.plot(time, createFilter("kalman", parameters, best["kalman"]).filter(measurement)[0, :len(time)],
                  color=kColors["kalman"], label="Kalman")
        axes.plot(time, trials.truths[trial_index, :len(time)], color=kColors["truth"], ls="--",
                  label="y[n] thật (đã chèn)")
        axes.set_xlabel("t (s)")
        axes.set_ylabel("LSB")
        axes.legend(ncol=4, fontsize=9)
        self.saveFigure(figure, "mc_example.png")

    def writeRealRecordingFigure(self, filterer: RecordingFilterer) -> None:
        """@brief Một bản ghi thật (tb/cot3, kênh Center) trước và sau lọc."""
        path = listRecordings("tb/cot3")[0]
        filtered = filterer.filterRecording(path, 4)
        figure, axes = self.pyplot_.subplots(figsize=(9.6, 3.3))
        shadeMotion(axes, filtered.time, filtered.labels)
        axes.plot(filtered.time, filtered.measurements, color=kColors["raw"], lw=1, label="z[n] − b̂ (số đo)")
        axes.plot(filtered.time, filtered.estimates["wiener"], color=kColors["wiener"], lw=1.2, label="Wiener FIR")
        axes.plot(filtered.time, filtered.estimates["kalman"], color=kColors["kalman"], label="Kalman: ŷ[n]")
        axes.set_xlabel("t (s)")
        axes.set_ylabel("LSB")
        axes.set_title(f"tb/cot3, {path.stem}, kênh Center (vùng tô: có người trong lưới)", fontsize=10)
        axes.legend(ncol=3, fontsize=9)
        self.saveFigure(figure, "real_example.png")

    def writeRmseFigure(self, summary: dict) -> None:
        """@brief RMSE trung bình của các phương án, thanh lỗi là khoảng tin cậy 95%."""
        table = summary["table"]
        figure, axes = self.pyplot_.subplots(figsize=(6.4, 3.0))
        axes.bar([kMethodLabels[key] for key in kMethodKeys], [table[key]["rmse_mean"] for key in kMethodKeys],
                 yerr=[table[key]["rmse_ci"] for key in kMethodKeys],
                 color=[kColors[key] for key in kMethodKeys], width=0.55, capsize=4)
        axes.set_ylabel("RMSE (LSB)")
        axes.tick_params(axis="x", labelsize=9)
        self.saveFigure(figure, "mc_rmse.png")

    def saveFigure(self, figure, file_name: str) -> None:
        figure.savefig(self.output_directory_ / file_name)
        self.pyplot_.close(figure)
