from __future__ import annotations
from typing import Tuple
import sys

from PySide6.QtCore import QObject, Signal, Slot, QCoreApplication, Qt, QSettings, QSignalBlocker
from PySide6.QtWidgets import QApplication, QMainWindow, QWidget, QGridLayout, QLabel, QLineEdit, QSpinBox, QSlider, QSizePolicy
from PySide6.QtGui import QIntValidator


# ===== МОДЕЛЬ =====
class Model(QObject):
    changed = Signal(int, int, int)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)

        self._MIN = 0
        self._MAX = 100

        self._a = 25
        self._b = 50
        self._c = 75

        self._settings = QSettings()
        self._load()

        self.changed.emit(self._a, self._b, self._c)

    def bounds(self) -> Tuple[int, int]:
        return self._MIN, self._MAX

    def state(self) -> Tuple[int, int, int]:
        return self._a, self._b, self._c

    @Slot(int)
    def set_a(self, value: int) -> None:
        v = self._clamp(value)
        a, b, c = self._a, self._b, self._c
        if v == a:
            return
        a = v
        if b < a:
            b = a
        if c < a:
            c = a
        self._apply(a, b, c)

    @Slot(int)
    def set_b(self, value: int) -> None:
        v = self._clamp(value)
        a, b, c = self._a, self._b, self._c
        if v < a:
            v = a
        elif v > c:
            v = c
        if v == b:
            return
        b = v
        self._apply(a, b, c)

    @Slot(int)
    def set_c(self, value: int) -> None:
        v = self._clamp(value)
        a, b, c = self._a, self._b, self._c
        if v == c:
            return
        c = v
        if b > c:
            b = c
        if a > c:
            a = c
        self._apply(a, b, c)

    def _clamp(self, v: int) -> int:
        return max(self._MIN, min(self._MAX, int(v)))

    def _apply(self, a: int, b: int, c: int) -> None:
        if (a, b, c) == (self._a, self._b, self._c):
            return
        self._a, self._b, self._c = a, b, c
        self._save()
        self.changed.emit(a, b, c)

    def _load(self) -> None:
        a = self._settings.value("model/a", self._a, type=int)
        b = self._settings.value("model/b", self._b, type=int)
        c = self._settings.value("model/c", self._c, type=int)

        a = self._clamp(a)
        b = self._clamp(b)
        c = self._clamp(c)

        if a > b:
            a = b
        if c < b:
            c = b

        self._a, self._b, self._c = a, b, c

    def _save(self) -> None:
        self._settings.setValue("model/a", self._a)
        self._settings.setValue("model/b", self._b)
        self._settings.setValue("model/c", self._c)
        self._settings.sync()




class View(QMainWindow):
    def __init__(self, model: Model):
        super().__init__()

        self.model = model
        self.setWindowTitle("ЛР 3.2")

        self.update_count = 0
        self._updating_ui = False

        central = QWidget(self)
        grid = QGridLayout(central)
        self.setCentralWidget(central)

        mn, mx = self.model.bounds()


        def mk_row(caption: str):
            lbl = QLabel(caption)

            edit = QLineEdit()


            spin = QSpinBox()
            spin.setRange(mn, mx)
            spin.setKeyboardTracking(False)

            slider = QSlider(Qt.Horizontal)
            slider.setRange(mn, mx)
            slider.setTracking(True)

            spin.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            edit.setMaximumWidth(100)
            return lbl, edit, spin, slider

        self.lblA, self.edA, self.sbA, self.slA = mk_row("A")
        self.lblB, self.edB, self.sbB, self.slB = mk_row("B")
        self.lblC, self.edC, self.sbC, self.slC = mk_row("C")

        grid.addWidget(QLabel("Переменная"), 0, 0)
        grid.addWidget(QLabel("TextBox"),   0, 1)
        grid.addWidget(QLabel("Numeric"),   0, 2)
        grid.addWidget(QLabel("TrackBar"),  0, 3)

        for i, widgets in enumerate([
            (self.lblA, self.edA, self.sbA, self.slA),
            (self.lblB, self.edB, self.sbB, self.slB),
            (self.lblC, self.edC, self.sbC, self.slC),
        ], start=1):
            for j, w in enumerate(widgets):
                grid.addWidget(w, i, j)

        self.info = QLabel("Обновлений вида: 0")
        grid.addWidget(self.info, 4, 0, 1, 4)

        self._wire_user_actions()
        self.model.changed.connect(self._on_model_changed)

        a, b, c = self.model.state()
        self._on_model_changed(a, b, c)

    def _wire_user_actions(self) -> None:
        self.edA.returnPressed.connect(lambda: self._apply_line_edit_any(self.edA, self.model.set_a))
        self.edA.editingFinished.connect(lambda: self._apply_line_edit_any(self.edA, self.model.set_a))

        self.edB.returnPressed.connect(lambda: self._apply_line_edit_any(self.edB, self.model.set_b))
        self.edB.editingFinished.connect(lambda: self._apply_line_edit_any(self.edB, self.model.set_b))

        self.edC.returnPressed.connect(lambda: self._apply_line_edit_any(self.edC, self.model.set_c))
        self.edC.editingFinished.connect(lambda: self._apply_line_edit_any(self.edC, self.model.set_c))

        self.sbA.valueChanged.connect(lambda v: self._on_spin_changed(self.model.set_a, v))
        self.sbB.valueChanged.connect(lambda v: self._on_spin_changed(self.model.set_b, v))
        self.sbC.valueChanged.connect(lambda v: self._on_spin_changed(self.model.set_c, v))


        self.slA.valueChanged.connect(lambda v: self._on_slider_changed(self.model.set_a, v))
        self.slB.valueChanged.connect(lambda v: self._on_slider_changed(self.model.set_b, v))
        self.slC.valueChanged.connect(lambda v: self._on_slider_changed(self.model.set_c, v))

    def _apply_line_edit_any(self, edit: QLineEdit, setter) -> None:
        text = edit.text().strip()
        if text == "":
            self._refresh_from_model()
            return
        try:
            val = int(text)
        except ValueError:
            self._refresh_from_model()
            return
        setter(val)
        self._refresh_from_model()

    def _on_spin_changed(self, setter, v: int) -> None:
        if self._updating_ui:
            return
        setter(v)
        self._refresh_from_model()

    def _on_slider_changed(self, setter, v: int) -> None:
        if self._updating_ui:
            return
        setter(v)
        self._refresh_from_model()

    @Slot(int, int, int)
    def _on_model_changed(self, a: int, b: int, c: int) -> None:
        if self._updating_ui:
            return
        self._updating_ui = True
        try:
            for edit, spin, slider, v in [
                (self.edA, self.sbA, self.slA, a),
                (self.edB, self.sbB, self.slB, b),
                (self.edC, self.sbC, self.slC, c),
            ]:
                with QSignalBlocker(edit), QSignalBlocker(spin), QSignalBlocker(slider):
                    edit.setText(str(v))
                    spin.setValue(v)
                    slider.setValue(v)
            self.update_count += 1
            self.info.setText(f"Обновлений вида: {self.update_count}")
        finally:
            self._updating_ui = False


    def _refresh_from_model(self) -> None:
        a, b, c = self.model.state()
        if self._updating_ui:
            return
        self._updating_ui = True
        try:
            for edit, spin, slider, v in [
                (self.edA, self.sbA, self.slA, a),
                (self.edB, self.sbB, self.slB, b),
                (self.edC, self.sbC, self.slC, c),
            ]:
                with QSignalBlocker(edit), QSignalBlocker(spin), QSignalBlocker(slider):
                    edit.setText(str(v))
                    spin.setValue(v)
                    slider.setValue(v)
        finally:
            self._updating_ui = False



def main() -> int:
    QCoreApplication.setOrganizationName("Lab3_2")
    QCoreApplication.setOrganizationDomain("example.local")
    QCoreApplication.setApplicationName("MVC")
    app = QApplication(sys.argv)
    model = Model()
    win = View(model)
    win.resize(700, 200)
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
