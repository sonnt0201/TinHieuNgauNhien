"""Chạy toàn bộ đánh giá Wiener và Kalman, ghi kết quả và hình."""
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from circuit_model import CircuitModel
from constants import kMeasurementScaleGrid, kMethodLabels, kSearchGrids, kSeed
from dataset_reader import DatasetReader, splitSegments
from figure_writer import EvaluationOutcome, FigureWriter
from monte_carlo_evaluator import MonteCarloEvaluator, PulseGenerator, checkInnovation
from noise_calibrator import MotionCalibrator, NoiseCalibrator
from recording_filterer import RecordingFilterer


def writeJson(path: Path, data: dict) -> None:
    """@brief Ghi JSON UTF-8, thụt lề 1."""
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")


def _printSummary(noise_parameters: dict, summary: dict) -> None:
    print("\nTham số nhiễu (nửa hiệu chuẩn):")
    for name, parameters in noise_parameters.items():
        print(f"  {name:6s} b^={parameters['b']:.1f} alpha^={parameters['alpha']:.3f} {parameters['alpha_ci']} "
              f"sig_e2^={parameters['sig_e2']:.1f} sig_v2^(thô)={parameters['sig_v2_raw']:.2f} "
              f"sig_z={np.sqrt(parameters['sig_z2']):.1f} |Acos|={parameters['a50_abs_median']:.2f}")
    print("\nMonte Carlo (nửa kiểm tra):")
    for key, row in summary["table"].items():
        print(f"  {kMethodLabels[key]:16s} RMSE {row['rmse_mean']:.2f} ± {row['rmse_ci']:.2f} LSB, "
              f"cải thiện {row['gain_db_mean']:.2f} ± {row['gain_db_ci']:.2f} dB, "
              f"tốt hơn thô {100 * row['win_vs_raw']:.0f}%")
    print("\nInnovation Kalman (chuẩn hóa):")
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
        motion_calibrator: MotionCalibrator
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
        motion_parameters = self.dependencies_.motion_calibrator.calibrate(reader.readMotionSegments())
        for name, values in motion_parameters.items():
            noise_parameters[name].update(values)
        writeJson(output_directory / "params.json", noise_parameters)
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

        # 3) độ nhạy với R của Kalman (Q giữ ở giá trị đã chọn)
        r_sweep = evaluator.computeMeasurementScaleSweep(test_trials, best["kalman"])

        # 4) innovation của Kalman trên đoạn nghỉ kiểm tra (không chèn xung)
        innovation, innovation_autocorrelation = checkInnovation(test_segments, noise_parameters, best["kalman"])

        summary = dict(peaks=peaks, n_peaks=peak_count, best=best, sweep=sweep, grid=kSearchGrids, table=table,
                       per_channel=per_channel, r_grid=kMeasurementScaleGrid, r_sweep=r_sweep,
                       innovation=innovation, n_train_trials=int(len(training_trials.measurements)),
                       n_test_trials=int(len(test_trials.measurements)), n_segments=len(segments))
        writeJson(output_directory / "results.json", summary)

        outcome = EvaluationOutcome(noise_parameters, summary, training_segments, test_trials,
                                    innovation_autocorrelation)
        FigureWriter(output_directory, self.dependencies_.circuit_model).writeAll(
            outcome, RecordingFilterer(noise_parameters, best))
        _printSummary(noise_parameters, summary)
        return outcome
