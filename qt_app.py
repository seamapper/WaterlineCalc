"""PyQt desktop UI for the MAC Kongsberg EM waterline worksheet."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QFont
from PyQt6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QPushButton,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QFileDialog,
    QScrollArea,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from waterline.calculator import (
    DRAFT_REF_OPTIONS,
    DRAFT_UNITS,
    LENGTH_UNITS,
    ORIGIN_OPTIONS,
    WaterlineInputs,
    calculate_waterline,
    origin_height_message,
)
from waterline.plot import make_waterline_figure

DATA_FILE = Path(__file__).parent / "data" / "waterline_worksheet.xlsx"
APP_NAME = "MAC KM Waterline Calculator - kjerram@ccom.unh.edu & pjohnson@ccom.unh.edu -"
APP_VERSION = "v2026.01"


def _spin(
    value: float = 0.0,
    *,
    minimum: float = -1e6,
    maximum: float = 1e6,
    decimals: int = 4,
) -> QDoubleSpinBox:
    box = QDoubleSpinBox()
    box.setRange(minimum, maximum)
    box.setDecimals(decimals)
    box.setSingleStep(0.1)
    box.setValue(value)
    box.setKeyboardTracking(False)
    return box


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} {APP_VERSION}")
        self.resize(1100, 720)
        self.latest_result = None

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)

        header = QLabel(
            "Multibeam Advisory Committee — translate draft readings into the "
            "<b>Waterline</b> parameter for Kongsberg SIS "
            "(meters, positive <b>down</b> from the mapping system origin)."
        )
        header.setWordWrap(True)
        header.setTextFormat(Qt.TextFormat.RichText)
        root.addWidget(header)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        root.addWidget(splitter, stretch=1)

        splitter.addWidget(self._build_input_panel())
        splitter.addWidget(self._build_results_panel())
        splitter.setSizes([480, 560])

        self.statusBar().showMessage("Ready")

        self._create_menus()
        self._wire_recalculate()
        self.recalculate()

    def _build_input_panel(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)

        panel = QWidget()
        layout = QVBoxLayout(panel)

        step1 = QGroupBox("Step 1 — Reference frames")
        s1 = QFormLayout(step1)
        self.draft_ref = QComboBox()
        self.draft_ref.addItems(DRAFT_REF_OPTIONS)
        self.draft_ref.setCurrentText("Keel")
        self.mapping_origin = QComboBox()
        self.mapping_origin.addItems(ORIGIN_OPTIONS)
        self.mapping_origin.setCurrentText("Granite Block / Physical Marker")
        s1.addRow("Draft reference", self.draft_ref)
        s1.addRow("Mapping system origin (Z=0)", self.mapping_origin)
        layout.addWidget(step1)

        self.origin_note = QLabel()
        self.origin_note.setWordWrap(True)
        self.origin_note.setStyleSheet(
            "QLabel {"
            "  background-color: #dceefb;"
            "  color: #1a1a1a;"
            "  border: 1px solid #6baed6;"
            "  padding: 10px;"
            "  border-radius: 4px;"
            "}"
        )
        layout.addWidget(self.origin_note)

        step2 = QGroupBox("Step 2 — Mapping system origin offsets")
        s2 = QFormLayout(step2)
        self.origin_height = _spin()
        self.origin_distance = _spin()
        self.origin_units = QComboBox()
        self.origin_units.addItems(LENGTH_UNITS)
        s2.addRow("Height above draft ref.", self.origin_height)
        s2.addRow("Distance from stern", self.origin_distance)
        s2.addRow("Units", self.origin_units)
        layout.addWidget(step2)

        step3 = QGroupBox("Step 3 — Draft readings (normal trim)")
        s3 = QFormLayout(step3)

        bow_box = QGroupBox("Bow draft reading")
        bow_form = QFormLayout(bow_box)
        self.bow_draft = _spin()
        self.bow_distance = _spin()
        self.bow_units = QComboBox()
        self.bow_units.addItems(DRAFT_UNITS)
        self.bow_units.setCurrentText("m")
        bow_form.addRow("Draft reading", self.bow_draft)
        bow_form.addRow("Distance from stern", self.bow_distance)
        bow_form.addRow("Units", self.bow_units)

        stern_box = QGroupBox("Stern draft reading")
        stern_form = QFormLayout(stern_box)
        self.stern_draft = _spin()
        self.stern_distance = _spin()
        self.stern_units = QComboBox()
        self.stern_units.addItems(DRAFT_UNITS)
        self.stern_units.setCurrentText("m")
        stern_form.addRow("Draft reading", self.stern_draft)
        stern_form.addRow("Distance from stern", self.stern_distance)
        stern_form.addRow("Units", self.stern_units)

        s3.addRow(bow_box)
        s3.addRow(stern_box)
        layout.addWidget(step3)

        layout.addStretch()
        scroll.setWidget(panel)
        return scroll

    def _build_results_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)

        step4 = QGroupBox("Step 4 — Waterline for SIS")
        s4 = QVBoxLayout(step4)

        self.waterline_value = QLabel("—")
        font = QFont()
        font.setPointSize(22)
        font.setBold(True)
        self.waterline_value.setFont(font)
        self.waterline_value.setAlignment(Qt.AlignmentFlag.AlignCenter)
        s4.addWidget(self.waterline_value)

        self.result_message = QLabel()
        self.result_message.setWordWrap(True)
        self.result_message.setAlignment(Qt.AlignmentFlag.AlignCenter)
        s4.addWidget(self.result_message)

        self.show_plot_button = QPushButton("Show Draft Profile Plot")
        self.show_plot_button.clicked.connect(self._show_plot_dialog)
        s4.addWidget(self.show_plot_button)

        layout.addWidget(step4)

        self.intermediate_table = QTableWidget(0, 2)
        self.intermediate_table.setHorizontalHeaderLabels(["Quantity", "Value"])
        self.intermediate_table.horizontalHeader().setStretchLastSection(True)
        self.intermediate_table.verticalHeader().setDefaultSectionSize(30)
        self.intermediate_table.setMinimumHeight(80)
        self.intermediate_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(QLabel("Calculated Values"))
        layout.addWidget(self.intermediate_table)

        self.mapping_table = QTableWidget(0, 3)
        self.mapping_table.setHorizontalHeaderLabels(
            ["Point", "X (m, +FWD)", "Z (m, +DOWN)"]
        )
        self.mapping_table.horizontalHeader().setStretchLastSection(True)
        self.mapping_table.setMaximumHeight(140)
        self.mapping_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(QLabel("Mapping frame (+DOWN from origin)"))
        layout.addWidget(self.mapping_table)

        return panel

    def _wire_recalculate(self) -> None:
        widgets = [
            self.draft_ref,
            self.mapping_origin,
            self.origin_units,
            self.bow_units,
            self.stern_units,
            self.origin_height,
            self.origin_distance,
            self.bow_draft,
            self.bow_distance,
            self.stern_draft,
            self.stern_distance,
        ]
        for w in widgets:
            if isinstance(w, QComboBox):
                w.currentTextChanged.connect(self.recalculate)
            else:
                w.valueChanged.connect(self.recalculate)

    def _gather_inputs(self) -> WaterlineInputs:
        return WaterlineInputs(
            draft_ref=self.draft_ref.currentText(),
            mapping_origin=self.mapping_origin.currentText(),
            origin_height=self.origin_height.value(),
            origin_distance_stern=self.origin_distance.value(),
            origin_units=self.origin_units.currentText(),
            bow_draft=self.bow_draft.value(),
            bow_distance_stern=self.bow_distance.value(),
            bow_units=self.bow_units.currentText(),
            stern_draft=self.stern_draft.value(),
            stern_distance_stern=self.stern_distance.value(),
            stern_units=self.stern_units.currentText(),
        )

    def recalculate(self) -> None:
        draft_ref = self.draft_ref.currentText()
        mapping_origin = self.mapping_origin.currentText()
        self.origin_note.setText(origin_height_message(draft_ref, mapping_origin))

        result = calculate_waterline(self._gather_inputs())
        self.latest_result = result

        if result.error:
            self.waterline_value.setText("—")
            self.waterline_value.setStyleSheet("color: #c0392b;")
            self.result_message.setText(result.error)
            self.result_message.setStyleSheet("color: #c0392b;")
            self.statusBar().showMessage(result.error)
        elif result.waterline_sis is not None:
            text = f"{result.waterline_sis:.2f} m"
            self.waterline_value.setText(text)
            self.waterline_value.setStyleSheet("color: #1a5276;")
            self.result_message.setText(
                f"Enter {result.waterline_sis:.2f} m in Kongsberg SIS as the Waterline parameter."
            )
            self.result_message.setStyleSheet("color: #196f3d;")
            self.statusBar().showMessage(
                f"Waterline for SIS: {result.waterline_sis:.2f} m"
            )

        rows = [
            ("Mapping origin X (m, +FWD from stern)", result.origin_x_m),
            ("Mapping origin Z (m, +UP from draft ref)", result.origin_z_m),
            ("Bow X (m)", result.bow_x_m),
            ("Bow Z (m, +UP from draft ref)", result.bow_z_m),
            ("Stern X (m)", result.stern_x_m),
            ("Stern Z (m, +UP from draft ref)", result.stern_z_m),
        ]
        if result.estimated_draft_at_origin is not None:
            rows.append(("Estimated draft at origin (m)", result.estimated_draft_at_origin))
        self._fill_table(self.intermediate_table, [(a, f"{b:.4f}") for a, b in rows])

        if result.waterline_sis is not None:
            mapping_rows = [
                ("Bow", result.bow_x_from_origin, result.bow_z_down_from_origin),
                ("Stern", result.stern_x_from_origin, result.stern_z_down_from_origin),
                ("Waterline (SIS)", result.estimated_draft_x_m, result.waterline_sis),
            ]
            self._fill_table(
                self.mapping_table,
                [
                    (name, f"{x:.4f}", f"{z:.4f}")
                    for name, x, z in mapping_rows
                ],
            )
        else:
            self.mapping_table.setRowCount(0)

        self.show_plot_button.setEnabled(
            result.error is None and result.waterline_sis is not None
        )

    def _fill_table(
        self, table: QTableWidget, rows: list[tuple[str, ...]]
    ) -> None:
        table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                table.setItem(r, c, QTableWidgetItem(value))

    def _show_plot_dialog(self) -> None:
        if self.latest_result is None:
            return
        fig = make_waterline_figure(self.latest_result, figsize=(8.5, 4.8))
        if fig is None:
            QMessageBox.information(
                self,
                "Draft Profile Plot",
                "Enter valid bow and stern readings to display the plot.",
            )
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Draft Profile Plot")
        dialog.resize(900, 560)
        dialog_layout = QVBoxLayout(dialog)
        canvas = FigureCanvas(fig)
        dialog_layout.addWidget(canvas)
        dialog.exec()

    def _create_menus(self) -> None:
        export_menu = self.menuBar().addMenu("&Export")
        export_settings = QAction("&Export Settings...", self)
        export_settings.triggered.connect(self._export_settings)
        export_menu.addAction(export_settings)

        import_menu = self.menuBar().addMenu("&Import")
        import_settings = QAction("&Import Settings...", self)
        import_settings.triggered.connect(self._import_settings)
        import_menu.addAction(import_settings)

        help_menu = self.menuBar().addMenu("&Help")
        about = QAction("&About", self)
        about.triggered.connect(self._show_about)
        help_menu.addAction(about)

    def _current_settings(self) -> dict[str, str | float]:
        return {
            "draft_ref": self.draft_ref.currentText(),
            "mapping_origin": self.mapping_origin.currentText(),
            "origin_height": self.origin_height.value(),
            "origin_distance_stern": self.origin_distance.value(),
            "origin_units": self.origin_units.currentText(),
            "bow_draft": self.bow_draft.value(),
            "bow_distance_stern": self.bow_distance.value(),
            "bow_units": self.bow_units.currentText(),
            "stern_draft": self.stern_draft.value(),
            "stern_distance_stern": self.stern_distance.value(),
            "stern_units": self.stern_units.currentText(),
        }

    def _apply_settings(self, settings: dict[str, str | float]) -> None:
        controls = [
            self.draft_ref,
            self.mapping_origin,
            self.origin_units,
            self.bow_units,
            self.stern_units,
            self.origin_height,
            self.origin_distance,
            self.bow_draft,
            self.bow_distance,
            self.stern_draft,
            self.stern_distance,
        ]
        for control in controls:
            control.blockSignals(True)
        try:
            if "draft_ref" in settings:
                self.draft_ref.setCurrentText(str(settings["draft_ref"]))
            if "mapping_origin" in settings:
                self.mapping_origin.setCurrentText(str(settings["mapping_origin"]))
            if "origin_height" in settings:
                self.origin_height.setValue(float(settings["origin_height"]))
            if "origin_distance_stern" in settings:
                self.origin_distance.setValue(float(settings["origin_distance_stern"]))
            if "origin_units" in settings:
                self.origin_units.setCurrentText(str(settings["origin_units"]))
            if "bow_draft" in settings:
                self.bow_draft.setValue(float(settings["bow_draft"]))
            if "bow_distance_stern" in settings:
                self.bow_distance.setValue(float(settings["bow_distance_stern"]))
            if "bow_units" in settings:
                self.bow_units.setCurrentText(str(settings["bow_units"]))
            if "stern_draft" in settings:
                self.stern_draft.setValue(float(settings["stern_draft"]))
            if "stern_distance_stern" in settings:
                self.stern_distance.setValue(float(settings["stern_distance_stern"]))
            if "stern_units" in settings:
                self.stern_units.setCurrentText(str(settings["stern_units"]))
        finally:
            for control in controls:
                control.blockSignals(False)

        self.recalculate()

    def _export_settings(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export calculation settings",
            "waterline_settings.json",
            "JSON files (*.json);;All files (*)",
        )
        if not path:
            return
        try:
            json_path = Path(path)
            if json_path.suffix.lower() != ".json":
                json_path = json_path.with_suffix(".json")

            settings = self._current_settings()
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(settings, f, indent=2)

            txt_path = json_path.with_name(f"{json_path.stem}_waterline.txt")
            result = self.latest_result
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write("MAC Kongsberg Waterline Calculator\n")
                f.write("=================================\n\n")
                f.write("Inputs\n")
                f.write("------\n")
                for key, value in settings.items():
                    f.write(f"{key}: {value}\n")
                f.write("\nResults\n")
                f.write("-------\n")
                if result is None:
                    f.write("No calculated result available.\n")
                elif result.error:
                    f.write(f"Error: {result.error}\n")
                else:
                    f.write(
                        f"Waterline for SIS (m, +DOWN): {result.waterline_sis:.4f}\n"
                    )
                    f.write(
                        "Estimated draft at origin (m): "
                        f"{result.estimated_draft_at_origin:.4f}\n"
                    )
                    f.write(f"Origin X (m): {result.origin_x_m:.4f}\n")
                    f.write(f"Origin Z (m): {result.origin_z_m:.4f}\n")

            png_path = json_path.with_suffix(".png")
            fig = (
                make_waterline_figure(self.latest_result, figsize=(8.5, 4.8))
                if self.latest_result is not None
                else None
            )
            if fig is not None:
                fig.savefig(png_path, dpi=150)

            self.statusBar().showMessage(
                f"Exported: {json_path.name}, {txt_path.name}"
                + (f", {png_path.name}" if fig is not None else ""),
                6000,
            )
        except OSError as err:
            QMessageBox.critical(
                self,
                "Export failed",
                f"Could not export settings.\n\n{err}",
            )

    def _import_settings(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Import calculation settings",
            "",
            "JSON files (*.json);;All files (*)",
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if not isinstance(loaded, dict):
                raise ValueError("JSON root must be an object with settings fields.")
            self._apply_settings(loaded)
            self.statusBar().showMessage(f"Imported settings from {path}", 5000)
        except (OSError, json.JSONDecodeError, ValueError, TypeError) as err:
            QMessageBox.critical(
                self,
                "Import failed",
                f"Could not import settings.\n\n{err}",
            )

    def _show_about(self) -> None:
        QMessageBox.about(
            self,
            f"{APP_NAME} {APP_VERSION}",
            f"<p><b>{APP_NAME} {APP_VERSION}</b></p>"
            "<p>MAC waterline worksheet for Kongsberg EM multibeam systems.</p>"
            "<p>Waterline is in meters, positive <b>down</b> from the mapping "
            "system origin.</p>"
            "<p>Feedback: mac-help@unols.org</p>",
        )


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(f"{APP_NAME} {APP_VERSION}")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
