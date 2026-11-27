"""DataFilter: lọc Wiener và Kalman cho tín hiệu mảng cảm biến PIR (EE6423).

Mô hình số đo của một kênh:  z[n] = y[n] + b + c[n] + v[n]
    y[n] = (h*x)[n]  thành phần chuyển động ở đầu ra mạch (đại lượng cần ước lượng)
    b                mức nghỉ, c[n] = alpha*c[n-1] + e[n] nhiễu màu, v[n] nhiễu trắng
    (thành phần 50 Hz được ước lượng ở bước hiệu chuẩn; nó nhỏ nên không đưa vào mô hình lọc)

    python DataFilter/main.py calibrate        # tham số nhiễu từ đoạn nghỉ -> <out>/params.json
    python DataFilter/main.py evaluate         # Wiener + Kalman: Monte Carlo, độ nhạy, innovation, hình
    python DataFilter/main.py gui [scope]      # cửa sổ xem dữ liệu trước / sau lọc
    thêm --out DIR để đổi thư mục kết quả (mặc định figures/datafilter)
"""
import argparse
import sys
from pathlib import Path

from circuit_model import CircuitModel
from constants import kDefaultOutputDirectory
from dataset_reader import DatasetReader, splitSegments
from evaluation_pipeline import EvaluationPipeline, writeJson
from noise_calibrator import MotionCalibrator, NoiseCalibrator
from recording_viewer import RecordingViewer


def parseArguments(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("cmd", choices=["calibrate", "evaluate", "gui"])
    parser.add_argument("scope", nargs="?", default="tb/cot3", help="nhóm hoặc kịch bản cho gui")
    parser.add_argument("--out", type=Path, default=kDefaultOutputDirectory)
    return parser.parse_args(argv)


def runCalibrateCommand(output_directory: Path) -> None:
    output_directory.mkdir(parents=True, exist_ok=True)
    reader = DatasetReader()
    noise_parameters = NoiseCalibrator().calibrate(splitSegments(reader.readIdleSegments())[0])
    for name, values in MotionCalibrator().calibrate(reader.readMotionSegments()).items():
        noise_parameters[name].update(values)
    writeJson(output_directory / "params.json", noise_parameters)
    for name, parameters in noise_parameters.items():
        print(name, {key: parameters[key] for key in ("b", "alpha", "sig_e2", "sig_v2_raw", "a50_abs_median")})


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    arguments = parseArguments()
    if arguments.cmd == "calibrate":
        runCalibrateCommand(arguments.out)
    elif arguments.cmd == "evaluate":
        EvaluationPipeline(EvaluationPipeline.Dependencies(
            DatasetReader(), NoiseCalibrator(), MotionCalibrator(), CircuitModel())).run(arguments.out)
    else:
        RecordingViewer(arguments.scope, arguments.out).run()


if __name__ == "__main__":
    main()
