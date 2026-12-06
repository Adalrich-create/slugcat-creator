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
    DEFAULT_DESCRIPTION, DEFAULT_ROOM, VERSION, export_mod,
    migrate_project, new_id, validate_project, write_json,
)
from rain_world import detect_gog, mods_directory
from selection_art import HEIGHT, WIDTH, encode_png, paint_art, read_art
from species import FAMILIES, SLUGCAT_VARIANTS, SPECIES
from starts import read_starts
from wing_skin import install_skin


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
        self.species = "slugcat"
        self.fluffy = False
        self.leaf_wings = False
        self.setMinimumSize(320, 220)

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.fillRect(self.rect(), QColor("#252932"))
            scale = min(self.width() / WIDTH, self.height() / HEIGHT)
            width, height = WIDTH * scale, HEIGHT * scale
            area = QRectF((self.width() - width) / 2, (self.height() - height) / 2,
                          width, height)
            paint_art(painter, area, self.body, self.eyes, self.artwork, self.species,
                      fluffy=self.fluffy, leaf_wings=self.leaf_wings)


class Editor(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"Slugcat Creator {VERSION}")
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
        self.family = QComboBox()
        for key, label in FAMILIES.items():
            self.family.addItem(label, key)
        form.addRow("Класс существа", self.family)
        self.species = QComboBox()
        self.species.setMaxVisibleItems(16)
        form.addRow("Подвид", self.species)
        self.family.currentIndexChanged.connect(self.update_subtypes)
        self.species_note = QLabel()
        self.species_note.setWordWrap(True)
        form.addRow(self.species_note)
        self.species.currentIndexChanged.connect(self.update_species)
        self.color_buttons = []
        for label, attr in [("Цвет тела", "body"), ("Цвет глаз", "eyes")]:
            button = QPushButton("Выбрать цвет")
            button.clicked.connect(lambda checked=False, attr=attr: self.pick(attr))
            form.addRow(label, button)
            self.color_buttons.append(button)
        self.fluffy = QCheckBox()
        self.leaf_wings = QCheckBox()
        for label, checkbox in (("Пушистая шерсть", self.fluffy),
                                ("Крылья-листья", self.leaf_wings)):
            form.addRow(label, checkbox)
            checkbox.toggled.connect(self.update_cosmetics)
        self.form = form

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
        self.room = QComboBox()
        self.room.setEditable(True)
        self.room.setMaxVisibleItems(16)
        self.room.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.region.currentIndexChanged.connect(self.update_rooms)
        self.refresh_starts(DEFAULT_ROOM)
        self.room.lineEdit().editingFinished.connect(
            lambda: self.set_room(self.room.currentText().strip().upper())
        )
        form.addRow("Стартовый регион", self.region)
        form.addRow("Стартовая комната", self.room)
        self.add_button(panel, "Выбрать папку игры для списка комнат", self.choose_game_path)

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
        self.add_button(left, "Установить отдельный скин Wingcat (DMS)", self.install_wings)
        self.update_subtypes()

    def update_subtypes(self):
        family = self.family.currentData()
        self.species.blockSignals(True)
        self.species.clear()
        if family == "slugcat":
            for key, label in SLUGCAT_VARIANTS.items():
                self.species.addItem(label, key)
        else:
            for key, species in SPECIES.items():
                if species.shape == family:
                    suffix = " (The Watcher)" if species.watcher else ""
                    self.species.addItem(species.label + suffix, key)
        self.species.blockSignals(False)
        self.update_species()

    def selected_species(self):
        return "slugcat" if self.family.currentData() == "slugcat" else self.species.currentData()

    def update_species(self):
        self.preview.species = self.selected_species()
        self.preview.update()
        creature = self.preview.species != "slugcat"
        for button in self.color_buttons:
            self.form.setRowVisible(button, not creature)
        self.form.setRowVisible(self.fluffy, not creature)
        self.species_note.setText(
            "Портрет использует палитру вида. Свой PNG заменяет рисунок в меню Story."
        )
        self.species_note.setVisible(creature)
        self.update_cosmetics()

    def update_cosmetics(self):
        self.preview.fluffy = self.selected_species() == "slugcat" and self.fluffy.isChecked()
        self.preview.leaf_wings = self.leaf_wings.isChecked()
        self.preview.update()

    @staticmethod
    def add_button(layout, label, action):
        button = QPushButton(label)
        button.clicked.connect(action)
        layout.addWidget(button)

    def update_rooms(self):
        self.room.clear()
        code = self.region.currentData()
        if code:
            rooms = self.starts[code][1]
            for room in sorted(rooms, key=lambda room: (not rooms[room].shelter, room)):
                self.room.addItem(room)
                start = rooms[room]
                label = "Убежище" if start.shelter else "Обычная комната"
                if start.state != "White":
                    label += f" ({start.state})"
                self.room.setItemData(self.room.count() - 1, label, Qt.ItemDataRole.ToolTipRole)
        self.room.lineEdit().setPlaceholderText("Например, SU_S01")

    def set_room(self, room):
        code = room.split("_", 1)[0].upper()
        self.region.setCurrentIndex(self.region.findData(code if code in self.starts else ""))
        self.room.setEditText(room)

    def refresh_starts(self, room):
        self.starts = read_starts(self.game_path)
        self.region.blockSignals(True)
        self.region.clear()
        for code, (label, _) in sorted(self.starts.items()):
            self.region.addItem(f"{label} ({code})", code)
        self.region.addItem("Свой код комнаты", "")
        self.region.blockSignals(False)
        self.set_room(room)
        self.update_rooms()
        self.room.setEditText(room)

    def choose_game_path(self):
        path = QFileDialog.getExistingDirectory(
            self, "Выбери Rain World или StreamingAssets/mods", str(self.game_path or ""),
        )
        if path:
            self.game_path = Path(path)
            self.refresh_starts(self.room.currentText())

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
            species=self.selected_species(),
            slugcat_variant=self.species.currentData() if self.selected_species() == "slugcat" else "White",
            fluffy=self.selected_species() == "slugcat" and self.fluffy.isChecked(),
            leaf_wings=self.leaf_wings.isChecked(),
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
            self.refresh_starts(self.room.currentText())
            QMessageBox.information(
                self, "Готово", f"{folder}\nВключи SlugBase и персонажа в Remix, перезапусти игру.",
            )
        except (OSError, ValueError, KeyError) as error:
            QMessageBox.warning(self, "Ошибка", str(error))

    def install_wings(self):
        color = QColorDialog.getColor(QColor("#6da647"), self, "Цвет крыльев-листьев")
        if not color.isValid():
            return
        path = QFileDialog.getExistingDirectory(
            self, "Выбери Rain World или StreamingAssets/mods", str(self.game_path or ""),
        )
        if not path:
            return
        try:
            folder = install_skin(mods_directory(path), color.name())
            QMessageBox.information(
                self, "Крылья установлены",
                f"{folder}\nВключи Leaf Wings for Wingcat в Remix. "
                "В Get Fancy выбери Wingcat и назначь Leaf Wings всем трём слоям крыльев.",
            )
        except (OSError, ValueError) as error:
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
            key = data.get("species", "slugcat")

            self.ident = data["id"]
            self.family.setCurrentIndex(self.family.findData(SPECIES[key].shape))
            subtype = data.get("slugcat_variant", "White") if key == "slugcat" else key
            self.species.setCurrentIndex(self.species.findData(subtype))
            self.fluffy.setChecked(data.get("fluffy", False))
            self.leaf_wings.setChecked(data.get("leaf_wings", False))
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
