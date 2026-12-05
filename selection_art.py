"""Original campaign illustration and optional imported PNG artwork."""

import base64

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF

from species import SPECIES

WIDTH, HEIGHT = 1366, 768


def read_art(encoded):
    if not encoded:
        return QImage()
    image = QImage.fromData(base64.b64decode(encoded, validate=True), "PNG")
    if image.isNull():
        raise ValueError("Не удалось прочитать изображение PNG.")
    return image


def encode_png(image):
    data = QByteArray()
    buffer = QBuffer(data)
    if not buffer.open(QIODevice.OpenModeFlag.WriteOnly) or not image.save(buffer, "PNG"):
        raise ValueError("Не удалось сохранить изображение PNG.")
    buffer.close()
    return bytes(data)


def paint_art(painter, area, body, eyes, artwork, species_key="slugcat", *,
              fluffy=False, leaf_wings=False):
    painter.save()
    painter.translate(area.topLeft())
    painter.scale(area.width() / WIDTH, area.height() / HEIGHT)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    painter.setPen(Qt.PenStyle.NoPen)
    if not artwork.isNull():
        size = artwork.size()
        size.scale(WIDTH, HEIGHT, Qt.AspectRatioMode.KeepAspectRatio)
        target = QRectF((WIDTH - size.width()) / 2, (HEIGHT - size.height()) / 2,
                        size.width(), size.height())
        painter.drawImage(target, artwork)
    else:
        sky = QLinearGradient(0, 0, 0, HEIGHT)
        sky.setColorAt(0, QColor("#172433"))
        sky.setColorAt(1, QColor("#455966"))
        painter.fillRect(QRectF(0, 0, WIDTH, HEIGHT), sky)
        species = SPECIES[species_key]
        painter.setBrush(QColor(species.accent).darker(175) if species.native else QColor("#819791"))
        painter.drawEllipse(QPointF(683, 295), 198, 198)
        painter.setBrush(QColor("#263a41"))
        painter.drawEllipse(QRectF(-165, 486, 990, 420))
        painter.drawEllipse(QRectF(613, 443, 935, 430))
        painter.translate(680, 315)
        painter.scale(1.7, 1.7)
        if leaf_wings:
            for side in (-1, 1):
                painter.save()
                painter.scale(side, 1)
                leaf = QPainterPath(QPointF(15, 20))
                leaf.cubicTo(32, -40, 78, -55, 121, -57)
                leaf.cubicTo(108, -13, 69, 35, 15, 20)
                painter.setBrush(QColor("#6da647"))
                painter.setPen(QPen(QColor("#395c2c"), 2))
                painter.drawPath(leaf)
                painter.setPen(QPen(QColor("#afd17b"), 2))
                painter.drawLine(QPointF(28, 15), QPointF(108, -46))
                painter.restore()
        if species.native:
            paint_creature(painter, species)
            painter.restore()
            return
        painter.setBrush(body)
        tail = QPainterPath()
        tail.moveTo(20, 55)
        tail.cubicTo(80, 90, 110, 75, 130, 30)
        tail.cubicTo(125, 115, 65, 115, 15, 80)
        tail.closeSubpath()
        painter.drawPath(tail)
        for rect in [(-42, -15, 84, 110), (-48, -75, 96, 80), (-42, -105, 25, 55),
                     (17, -105, 25, 55), (-48, 65, 38, 28), (10, 65, 38, 28)]:
            painter.drawEllipse(*rect)
        if fluffy:
            for side in (-1, 1):
                painter.drawPolygon(QPolygonF([QPointF(side * x, y) for x, y in (
                    (36, -52), (61, -33), (49, -30), (64, -16),
                    (49, -14), (57, 0), (31, 6),
                )]))
        painter.setBrush(eyes)
        painter.drawEllipse(-25, -45, 13, 20)
        painter.drawEllipse(12, -45, 13, 20)
    painter.restore()


def paint_creature(painter, species):
    base = QColor(species.body)
    accent = QColor(species.accent)

    def oval(color, x, y, w, h):
        painter.setBrush(color)
        painter.drawEllipse(x, y, w, h)

    def polygon(color, points):
        painter.setBrush(color)
        painter.drawPolygon(QPolygonF([QPointF(x, y) for x, y in points]))

    def limb(color, width, points):
        path = QPainterPath(QPointF(*points[0]))
        for point in points[1:]:
            path.lineTo(QPointF(*point))
        painter.setPen(QPen(color, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                            Qt.PenJoinStyle.RoundJoin))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)
        painter.setPen(Qt.PenStyle.NoPen)

    dark = base.darker(165)
    shape = species.shape
    if shape == "scavenger":
        limb(dark, 13, [(-27, 35), (-51, 74), (-68, 89), (-87, 89)])
        limb(base, 15, [(27, 39), (46, 74), (62, 89), (81, 89)])
        limb(base, 17, [(-26, -16), (-56, 32), (-81, 79), (-96, 83)])
        limb(base, 17, [(26, -16), (57, 34), (82, 77), (98, 79)])
        oval(base, -38, -40, 76, 96)
        polygon(accent, [(-31, -54), (-46, -92), (-26, -83), (-14, -103),
                         (0, -85), (19, -103), (30, -81), (46, -92), (30, -53)])
        oval(dark, -37, -81, 74, 58)
        oval(accent, -25, -64, 18, 19)
        oval(accent, 7, -64, 18, 19)
        return
    if shape in ("lizard", "mouse", "frog"):
        if shape != "frog":
            polygon(base, [(19, 28), (111, 53), (162, 25), (178, 8),
                           (164, 47), (123, 80), (27, 59)])
        for side in (-1, 1):
            limb(dark, 10, [(-43, 42), (-49 - 12 * side, 66), (-67 - 9 * side, 75)])
            limb(base, 12, [(45, 37), (62 + 11 * side, 63), (83 + 9 * side, 77)])
        oval(base, -78, 4, 155, 64 if shape == "lizard" else 71)
        if shape == "mouse":
            oval(accent, -119, -40, 27, 37)
            oval(base, -88, -45, 30, 43)
        if shape == "lizard":
            for x in (-35, -7, 21, 49):
                polygon(accent, [(x - 6, 8), (x + 2, -3), (x + 9, 12)])
        oval(accent, -128, -9, 77, 50)
        oval(dark, -111, 1, 13, 13)
        return
    if shape == "snail":
        oval(base, -91, 29, 172, 43)
        oval(accent, -28, -44, 100, 103)
        oval(base, -7, -23, 58, 64)
        oval(accent, 6, -8, 29, 34)
        for x in (-80, -52):
            limb(base, 8, [(x, 43), (x - 12, 8)])
            oval(accent, x - 17, 1, 11, 12)
        return
    if shape in ("bug", "spider", "centipede", "rot"):
        count = {"bug": 3, "spider": 4, "centipede": 8, "rot": 5}[shape]
        width = 24 if shape == "centipede" else 19
        for i in range(count):
            x = (i - (count - 1) / 2) * width
            lead = (i - (count - 1) / 2) * 13
            limb(dark, 11 if shape == "rot" else 6,
                 [(x, 26), (x + lead, 3), (x + lead * 2, -23)])
            limb(base, 12 if shape == "rot" else 7,
                 [(x, 31), (x + lead, 58), (x + lead * 2, 80)])
            if shape == "centipede":
                oval(base, int(x) - 17, 5, 35, 54)
                oval(accent, int(x) - 10, 10, 22, 33)
        if shape != "centipede":
            oval(base, -62, -3, 124, 66)
            oval(dark, -87, 18, 60, 53)
            for x, y in [(-62, 30), (-44, 36), (-56, 48)]:
                oval(accent, x, y, 11, 11)
            if shape in ("bug", "rot"):
                oval(accent, 2, 6, 46, 39)
        return
    if shape in ("flyer", "fish", "worm"):
        polygon(base, [(14, 14), (122, 34), (161, 3), (151, 44),
                       (177, 64), (126, 57), (12, 56)])
        if shape == "flyer":
            oval(accent, -61, -65, 110, 82)
            oval(accent.darker(125), -8, 9, 112, 70)
        elif shape == "fish":
            polygon(accent, [(-21, 14), (30, -23), (49, 19), (25, 30)])
        else:
            polygon(accent, [(-80, 14), (-148, 22), (-78, 39)])
        oval(base, -97, -1, 152, 64 if shape != "worm" else 42)
        oval(accent, -78, 10, 22, 22)
        oval(dark, -73, 15, 11, 11)


def render_png(data):
    artwork = read_art(data.get("artwork"))
    canvas = QImage(WIDTH, HEIGHT, QImage.Format.Format_ARGB32)
    canvas.fill(Qt.GlobalColor.transparent)
    with QPainter(canvas) as painter:
        paint_art(painter, QRectF(canvas.rect()), QColor("#" + data["body"].lstrip("#")),
                  QColor("#" + data["eyes"].lstrip("#")), artwork,
                  data.get("species", "slugcat"), fluffy=data.get("fluffy", False),
                  leaf_wings=data.get("leaf_wings", False))
    return encode_png(canvas)
