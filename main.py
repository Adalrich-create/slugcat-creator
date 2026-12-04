import base64
import json

from pathlib import Path
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage, QImageReader, QPainter
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QColorDialog, QComboBox, QFileDialog, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPlainTextEdit, QPushButton,
    QSlider, QSpinBox, QVBoxLayout, QWidget,
)

from exporter import (
    DEFAULT_DESCRIPTION, DEFAULT_ROOM, export_mod, migrate_project, new_id,
    validate_project, write_json,
)
from rain_world import detect_gog, mods_directory
from selection_art import HEIGHT, WIDTH, encode_png, paint_art, read_art


STARTS = {
    "SU": ("Окраины", ["SU_S01"]),
    "SI": ("Небесные острова", ["SI_S04"]),
    "LF": ("Фермерские угодья", ["LF_H01"]),
}
STAT_LABELS = {
    "speed": "Бег", "climb": "Лазание", "throw": "Уровень броска",
    "mass": "Масса", "stealth": "Скрытность при ползании", "breath": "Запас воздуха",
}


class Preview(QWidget):
    def __init__(self):
        super().__init__()
        self.body = QColor("#b79be8")
        self.eyes = QColor("#222233")
        self.artwork = QImage()
        self.setMinimumSize(320, 220)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.fillRect(self.rect(), QColor("#252932"))
            scale = min(self.width() / WIDTH, self.height() / HEIGHT)
            width, height = WIDTH * scale, HEIGHT * scale
            area = QRectF((self.width() - width) / 2, (self.height() - height) / 2,
                          width, height)
            paint_art(painter, area, self.body, self.eyes, self.artwork)


class Editor(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Slugcat Creator 0.3")
        self.preview = Preview()
        self.ident = new_id()
        self.artwork = ""
        self.game_path = detect_gog()
        root = QHBoxLayout(self)
        left = QVBoxLayout()
        root.addLayout(left, 1)
        left.addWidget(self.preview, 1)
        self.add_button(left, "Выбрать PNG для меню Story", self.choose_art)
        self.add_button(left, "Вернуть рисунок по цветам", self.clear_art)

        panel = QVBoxLayout()
        root.addLayout(panel, 1)
        form = QFormLayout()
        panel.addLayout(form)

        self.name = QLineEdit("Mooncat")
        self.description = QPlainTextEdit(DEFAULT_DESCRIPTION)
        self.description.setMaximumHeight(75)
        form.addRow("Название кампании", self.name)
        form.addRow("Описание кампании", self.description)
        for label, attr in [("Цвет тела", "body"), ("Цвет глаз", "eyes")]:
            button = QPushButton("Выбрать цвет")
            button.clicked.connect(lambda checked=False, attr=attr: self.pick(attr))
            form.addRow(label, button)

        self.stats = {}
        for key, label in STAT_LABELS.items():
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(*((0, 2) if key == "throw" else (1, 20)))
            slider.setValue(1 if key == "throw" else 10)
            value = QLabel()
            value.setMinimumWidth(32)
            display = str if key == "throw" else lambda n: f"{n / 10:.1f}×"
            slider.valueChanged.connect(lambda n, value=value, show=display: value.setText(show(n)))
            value.setText(display(slider.value()))
            row = QHBoxLayout()
            row.addWidget(slider, 1)
            row.addWidget(value)
            self.stats[key] = slider
            form.addRow(label, row)

        self.food = QSpinBox()
        self.capacity = QSpinBox()
        for widget, initial in ((self.food, 4), (self.capacity, 7)):
            widget.setRange(1, 20)
            widget.setValue(initial)
        form.addRow("Еда для сна", self.food)
        form.addRow("Запас еды", self.capacity)
        self.diet = QComboBox()
        for label, key in [("Всеядный", "omnivore"), ("Растительноядный", "herbivore"),
                           ("Хищник", "carnivore")]:
            self.diet.addItem(label, key)
        form.addRow("Питание", self.diet)

        self.region = QComboBox()
        for code, (label, _) in STARTS.items():
            self.region.addItem(f"{label} ({code})", code)
        self.region.addItem("Свой код комнаты", "")
        self.room = QComboBox()
        self.room.setEditable(True)
        self.room.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.region.currentIndexChanged.connect(self.update_rooms)
        self.update_rooms()
        self.room.lineEdit().editingFinished.connect(
            lambda: self.set_room(self.room.currentText().strip().upper())
        )
        form.addRow("Стартовый регион", self.region)
        form.addRow("Убежище", self.room)

        self.back = QCheckBox()
        self.glow = QCheckBox()
        form.addRow("Копьё на спине", self.back)
        form.addRow("Свечение", self.glow)
        self.add_button(panel, "Сохранить", self.save)
        self.add_button(panel, "Открыть", self.load)
        self.add_button(panel, "Новый персонаж", self.new_character)
        self.add_button(panel, "Установить или обновить в Rain World", self.install)
        status = "Rain World GOG найден. " if self.game_path else ""
        panel.addWidget(QLabel(status + "Требуется SlugBase 2."))

    @staticmethod
    def add_button(layout, label, action):
        button = QPushButton(label)
        button.clicked.connect(action)
        layout.addWidget(button)

    def update_rooms(self):
        self.room.clear()
        code = self.region.currentData()
        if code:
            self.room.addItems(STARTS[code][1])
        self.room.lineEdit().setPlaceholderText("Например, SU_S01")

    def set_room(self, room):
        code = room.split("_", 1)[0].upper()
        self.region.setCurrentIndex(self.region.findData(code if code in STARTS else ""))
        self.room.setEditText(room)

    def pick(self, attr):
        color = QColorDialog.getColor(getattr(self.preview, attr), self)
        if color.isValid():
            setattr(self.preview, attr, color)
            self.preview.update()

    def choose_art(self):
        path, _ = QFileDialog.getOpenFileName(self, "Выбери изображение", "", "PNG (*.png)")
        if not path:
            return
        try:
            reader = QImageReader(path, b"png")
            size = reader.size()
            if size.width() > WIDTH or size.height() > HEIGHT:
                size.scale(WIDTH, HEIGHT, Qt.AspectRatioMode.KeepAspectRatio)
                reader.setScaledSize(size)
            image = reader.read()
            if image.isNull():
                raise ValueError(reader.errorString())
            self.artwork = base64.b64encode(encode_png(image)).decode("ascii")
            self.preview.artwork = image
            self.preview.update()
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Ошибка", str(error))

    def clear_art(self):
        self.artwork = ""
        self.preview.artwork = QImage()
        self.preview.update()

    def new_character(self):
        self.ident = new_id()
        self.name.setText("New Slugcat")

    def data(self):
        return dict(
            version=2, id=self.ident, name=self.name.text(),
            description=self.description.toPlainText(), artwork=self.artwork,
            body=self.preview.body.name(), eyes=self.preview.eyes.name(),
            stats={key: slider.value() for key, slider in self.stats.items()},
            food=self.food.value(), capacity=self.capacity.value(),
            diet=self.diet.currentData(), room=self.room.currentText(),
            back_spear=self.back.isChecked(), glow=self.glow.isChecked(),
        )

    def install(self):
        path = QFileDialog.getExistingDirectory(
            self, "Выбери Rain World или StreamingAssets/mods", str(self.game_path or ""),
        )
        if not path:
            return
        try:
            folder = export_mod(mods_directory(path), self.data())
            self.game_path = Path(path)
            QMessageBox.information(
                self, "Готово", f"{folder}\nВключи SlugBase и персонажа в Remix, перезапусти игру.",
            )
        except (OSError, ValueError, KeyError) as error:
            QMessageBox.warning(self, "Ошибка", str(error))

    def save(self):
        data = self.data()
        try:
            validate_project(data)
            path, _ = QFileDialog.getSaveFileName(self, "Сохранить", "", "Slugcat (*.json)")
            if path:
                write_json(Path(path), data)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "Ошибка", str(error))

    def load(self):
        path, _ = QFileDialog.getOpenFileName(self, "Открыть", "", "Slugcat (*.json)")
        if not path:
            return
        try:
            raw = json.loads(Path(path).read_text(encoding="utf-8-sig"))
            if not isinstance(raw, dict):
                raise ValueError("Некорректный файл проекта.")
            data = migrate_project(raw)
            data["id"] = data.get("id") or new_id()
            room = validate_project(data)
            artwork = read_art(data.get("artwork"))

            self.ident = data["id"]
            self.set_room(room)
            self.back.setChecked(bool(data.get("back_spear")))
            self.glow.setChecked(bool(data.get("glow")))
            self.name.setText(data["name"])
            self.description.setPlainText(data.get("description", DEFAULT_DESCRIPTION))
            self.artwork = data.get("artwork") or ""
            self.preview.artwork = artwork
            for attr in ("body", "eyes"):
                setattr(self.preview, attr, QColor("#" + data[attr].lstrip("#")))
            for key, slider in self.stats.items():
                slider.setValue(data["stats"][key])
            self.food.setValue(data["food"])
            self.capacity.setValue(data["capacity"])
            self.diet.setCurrentIndex(self.diet.findData(data["diet"]))
            self.preview.update()
        except (OSError, ValueError, KeyError, TypeError) as error:
            QMessageBox.warning(self, "Ошибка", str(error))


if __name__ == "__main__":
    app = QApplication([])
    editor = Editor()
    editor.resize(960, 620)
    editor.show()
    app.exec()
