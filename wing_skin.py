"""Original leaf artwork exported as a Dress My Slugcat cosmetic for Wingcat."""

from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen

from exporter import write_file, write_json
from rain_world import mod_manifests
from selection_art import encode_png

DMS_ID = "dressmyslugcat"
WINGCAT_ID = "musicalmiracle.wingcat"
MOD_ID = "sccreator.leaf-wings"
FRAME_SIZE = 80
CELL_SIZE = FRAME_SIZE + 4
LAYERS = ("wingcatbone", "wingcatfeathertop", "wingcatfeatherbottom")
# Poses 1-6 flap, 7 transitions, 8 rests and 9 glides.
POSES = ((37, 25), (40, 45), (37, 55), (41, 2), (41, -18), (38, -26),
         (32, 11), (24, -45), (42, 19))
LAYER_STYLE = ((1.0, 0, 100), (.82, 17, 119), (.87, -19, 76))


def make_atlas(color="#6da647"):
    leaf = QColor(color)
    if not leaf.isValid():
        raise ValueError("Некорректный цвет листьев.")
    atlas = QImage(CELL_SIZE * len(LAYERS), CELL_SIZE * len(POSES),
                   QImage.Format.Format_ARGB32)
    atlas.fill(Qt.GlobalColor.transparent)
    dimensions = {"w": FRAME_SIZE, "h": FRAME_SIZE}
    frames = {}
    with QPainter(atlas) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for row, (length, angle) in enumerate(POSES):
            for column, layer in enumerate(LAYERS):
                x, y = column * CELL_SIZE + 2, row * CELL_SIZE + 2
                frames[f"{layer}{row + 1}.png"] = {
                    "frame": {"x": x, "y": y, **dimensions},
                    "rotated": False, "trimmed": False,
                    "spriteSourceSize": {"x": 0, "y": 0, **dimensions},
                    "sourceSize": dimensions,
                }
                length_scale, angle_offset, brightness = LAYER_STYLE[column]
                painter.save()
                painter.setClipRect(x + 1, y + 1, FRAME_SIZE - 2, FRAME_SIZE - 2)
                painter.translate(x + 40, y + 42)
                painter.rotate(angle + angle_offset)
                paint_leaf(painter, length * length_scale, leaf.lighter(brightness))
                painter.restore()
    return encode_png(atlas), {
        "frames": frames,
        "meta": {"image": "leaf-wings.png", "size": {"w": atlas.width(), "h": atlas.height()},
                 "format": "RGBA8888", "scale": "1"},
    }


def paint_leaf(painter, length, color):
    leaf = QPainterPath(QPointF(0, 0))
    leaf.cubicTo(-length * .25, -11, -length * .73, -12, -length, -1)
    leaf.cubicTo(-length * .75, 12, -length * .24, 9, 0, 0)
    painter.setPen(QPen(color.darker(165), 1.3))
    painter.setBrush(color)
    painter.drawPath(leaf)
    veins = QPainterPath(QPointF(0, 0))
    veins.quadTo(-length * .54, -2.0, -length + 2, -1)
    for position in (.26, .46, .65):
        x = -length * position
        veins.moveTo(x, -1)
        veins.lineTo(x - length * .15, -6.5)
        veins.moveTo(x, -1)
        veins.lineTo(x - length * .12, 5)
    painter.setPen(QPen(color.lighter(155), 1, Qt.PenStyle.SolidLine,
                        Qt.PenCapStyle.RoundCap))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawPath(veins)


def write_skin(folder, color="#6da647"):
    folder = Path(folder)
    png, atlas = make_atlas(color)
    skin = folder / "dressmyslugcat/sccreator-leaf-wings"
    write_file(skin / "leaf-wings.png", png)
    write_json(skin / "leaf-wings.txt", atlas)
    write_json(skin / "metadata.json", {
        "id": MOD_ID, "name": "Leaf Wings", "author": "Slugcat Creator",
    })
    write_json(folder / "modinfo.json", {
        "id": MOD_ID, "name": "Leaf Wings for Wingcat", "version": "0.1.1",
        "authors": "Slugcat Creator",
        "description": "Original animated leaf wings for the Wingcat Rising campaign.",
        "requirements": [DMS_ID, WINGCAT_ID],
        "requirements_names": ["Dress My Slugcat", "Wingcat Rising"],
    })


def install_skin(mods, color="#6da647"):
    mods = Path(mods)
    if not mods.is_dir():
        raise ValueError("Папка mods не найдена.")
    manifests = list(mod_manifests(mods))
    installed = {info.get("id") for _, info in manifests}
    for ident, name in ((DMS_ID, "Dress My Slugcat"), (WINGCAT_ID, "Wingcat Rising")):
        if ident not in installed:
            raise ValueError(f"Установи {name} в эту папку mods.")

    target = mods / MOD_ID
    if target.exists():
        if not any(folder == target and info.get("id") == MOD_ID for folder, info in manifests):
            raise ValueError("Папка уже занята другим модом.")
        write_skin(target, color)
    else:
        with TemporaryDirectory(dir=mods) as staging:
            staged = Path(staging) / MOD_ID
            write_skin(staged, color)
            staged.rename(target)
    return target
