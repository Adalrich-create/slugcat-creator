"""Original campaign illustration and optional imported PNG artwork."""

import base64

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath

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


def paint_art(painter, area, body, eyes, artwork):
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
        painter.setBrush(QColor("#819791"))
        painter.drawEllipse(QPointF(683, 295), 198, 198)
        painter.setBrush(QColor("#263a41"))
        painter.drawEllipse(QRectF(-165, 486, 990, 420))
        painter.drawEllipse(QRectF(613, 443, 935, 430))
        painter.translate(680, 315)
        painter.scale(1.7, 1.7)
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
        painter.setBrush(eyes)
        painter.drawEllipse(-25, -45, 13, 20)
        painter.drawEllipse(12, -45, 13, 20)
    painter.restore()


def render_png(data):
    artwork = read_art(data.get("artwork"))
    canvas = QImage(WIDTH, HEIGHT, QImage.Format.Format_ARGB32)
    canvas.fill(Qt.GlobalColor.transparent)
    with QPainter(canvas) as painter:
        paint_art(painter, QRectF(canvas.rect()), QColor("#" + data["body"].lstrip("#")),
                  QColor("#" + data["eyes"].lstrip("#")), artwork)
    return encode_png(canvas)
