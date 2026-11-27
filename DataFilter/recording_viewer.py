"""Cửa sổ xem dữ liệu thật trước và sau lọc."""
import json
from pathlib import Path

from constants import kChannelNames, kColors, kDatasetDirectory
from dataset_reader import listRecordings, resolveScenarios
from figure_writer import applyStyle, shadeMotion
from recording_filterer import RecordingFilterer


class RecordingViewer:
    """@brief Cửa sổ xem từng bản ghi thật trước và sau lọc (Wiener, Kalman).
    - Chọn kênh bằng nút radio, chuyển bản ghi bằng hai nút.
    - Cần params.json và results.json do lệnh evaluate tạo.
    @thread Chỉ dùng trên luồng giao diện của matplotlib.
    """

    def __init__(self, scope: str, output_directory: Path):
        parameters_path = output_directory / "params.json"
        results_path = output_directory / "results.json"
        if not (parameters_path.exists() and results_path.exists()):
            raise SystemExit(f"chưa có {parameters_path}: chạy 'python DataFilter/main.py evaluate' trước")
        import matplotlib.pyplot as pyplot
        applyStyle(pyplot)
        self.pyplot_ = pyplot
        self.filterer_ = RecordingFilterer(json.loads(parameters_path.read_text(encoding="utf-8")),
                                           json.loads(results_path.read_text(encoding="utf-8"))["best"])
        self.files_ = [path for scenario in resolveScenarios(scope) for path in listRecordings(scenario)]
        self.file_index_ = 0
        self.channel_index_ = 4

    def run(self) -> None:
        from matplotlib.widgets import Button, RadioButtons
        self.figure_ = self.pyplot_.figure(figsize=(12, 6.5))
        self.raw_axes_ = self.figure_.add_axes([0.22, 0.56, 0.75, 0.36])
        self.filtered_axes_ = self.figure_.add_axes([0.22, 0.10, 0.75, 0.36], sharex=self.raw_axes_)
        self.channel_selector_ = RadioButtons(self.figure_.add_axes([0.02, 0.50, 0.13, 0.30]), kChannelNames, active=4)
        self.previous_button_ = Button(self.figure_.add_axes([0.02, 0.25, 0.06, 0.06]), "◀ Trước")
        self.next_button_ = Button(self.figure_.add_axes([0.09, 0.25, 0.06, 0.06]), "Sau ▶")
        self.channel_selector_.on_clicked(self.selectChannel)
        self.previous_button_.on_clicked(self.showPreviousRecording)
        self.next_button_.on_clicked(self.showNextRecording)
        self.figure_.text(0.02, 0.92, "Vùng tô cam: có người trong lưới\n(nhãn id ≠ id0)", fontsize=9)
        self.drawRecording()
        self.pyplot_.show()

    def selectChannel(self, channel_name: str) -> None:
        self.channel_index_ = kChannelNames.index(channel_name)
        self.drawRecording()

    def showPreviousRecording(self, _event=None) -> None:
        self.file_index_ = (self.file_index_ - 1) % len(self.files_)
        self.drawRecording()

    def showNextRecording(self, _event=None) -> None:
        self.file_index_ = (self.file_index_ + 1) % len(self.files_)
        self.drawRecording()

    def drawRecording(self) -> None:
        path = self.files_[self.file_index_]
        filtered = self.filterer_.filterRecording(path, self.channel_index_)
        for axes in (self.raw_axes_, self.filtered_axes_):
            axes.clear()
            shadeMotion(axes, filtered.time, filtered.labels)
        self.raw_axes_.plot(filtered.time, filtered.adc[:, self.channel_index_], color=kColors["raw"], lw=1,
                            label="z[n] (trước lọc)")
        self.raw_axes_.axhline(filtered.baseline, color=kColors["truth"], ls="--", lw=1,
                               label=f"b̂ = {filtered.baseline:.0f}")
        self.raw_axes_.set_ylabel("ADC (LSB)")
        self.raw_axes_.legend(loc="upper right", ncol=2, fontsize=9)
        self.raw_axes_.set_title(f"{path.parent.relative_to(kDatasetDirectory).as_posix()}/{path.name}  "
                                 f"({self.file_index_ + 1}/{len(self.files_)}), "
                                 f"kênh {kChannelNames[self.channel_index_]}", fontsize=10)
        self.filtered_axes_.plot(filtered.time, filtered.measurements, color=kColors["raw"], lw=1, label="z[n] − b̂")
        self.filtered_axes_.plot(filtered.time, filtered.estimates["wiener"], color=kColors["wiener"], lw=1.2,
                                 label="Wiener FIR")
        self.filtered_axes_.plot(filtered.time, filtered.estimates["kalman"], color=kColors["kalman"],
                                 label="Kalman: ŷ[n]")
        self.filtered_axes_.set_xlabel("t (s)")
        self.filtered_axes_.set_ylabel("LSB (sau lọc)")
        self.filtered_axes_.legend(loc="upper right", ncol=3, fontsize=9)
        self.figure_.canvas.draw_idle()
