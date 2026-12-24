"""Paper-and-wood window furniture for the large view: menu, icons, scene and resize edges."""
from functools import lru_cache
from pathlib import Path
import random
import sys

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QPushButton, QSizePolicy, QWidget

ROOT = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[2]))
PAPER_TEXTURE = ROOT / 'assets/textures/paper.png'

# The large layout is used whenever the window has at least this much room.
LARGE_MINIMUM = QSize(480, 600)
LARGE_DEFAULT = QSize(640, 800)

INK, GREEN, CREAM, LINE = '#4b4032', '#4f6b47', '#fffaf0', '#d8cbb6'


def has_batchim(word):
    """Whether the last syllable ends in a consonant, for choosing Korean particles."""
    last = word[-1:] if word else ''
    return '가' <= last <= '힣' and (ord(last) - ord('가')) % 28 != 0


def with_particle(word, after_consonant, after_vowel):
    return word + (after_consonant if has_batchim(word) else after_vowel)


@lru_cache(maxsize=1)
def wood_tile():
    """One seamless-in-x plank texture; the fixed seed keeps every launch identical."""
    width, height = 512, 96
    pixmap = QPixmap(width, height)
    pixmap.fill(QColor('#c99e6c'))
    rng = random.Random(32)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    for _ in range(46):
        y, bend = rng.uniform(0, height), rng.uniform(-5, 5)
        path = QPainterPath(QPointF(0, y))
        path.cubicTo(width * .3, y + bend, width * .7, y - bend, width, y)
        shade = QColor('#8f623b' if rng.random() < .6 else '#e6c294')
        shade.setAlpha(rng.randint(22, 62))
        painter.setPen(QPen(shade, rng.uniform(.6, 2.2)))
        painter.drawPath(path)
    painter.end()
    return pixmap


def paint_wood(painter, rect, radius=0):
    painter.save()
    if radius:
        clip = QPainterPath()
        clip.addRoundedRect(rect, radius, radius)
        painter.setClipPath(clip, Qt.IntersectClip)
    painter.drawTiledPixmap(rect, wood_tile())
    painter.setPen(QPen(QColor(255, 236, 204, 130), 1.5))
    painter.drawLine(rect.topLeft() + QPointF(0, 1), rect.topRight() + QPointF(0, 1))
    painter.restore()


def paint_windowsill(painter, rect, table_top):
    """Sunlit wall, a window and a wooden table behind the growing pot."""
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing)
    clip = QPainterPath()
    clip.addRoundedRect(rect, 14, 14)
    painter.setClipPath(clip)
    wall = QLinearGradient(rect.topLeft(), rect.bottomRight())
    wall.setColorAt(0, QColor('#fbf3e0'))
    wall.setColorAt(1, QColor('#ecdfc4'))
    painter.fillRect(rect, wall)

    room = table_top - rect.top()
    pane = QRectF(rect.left() + 20, rect.top() + room * .1, min(150, rect.width() * .24), room * .68)
    if pane.width() > 70 and pane.height() > 60:
        sky = QLinearGradient(pane.topLeft(), pane.bottomLeft())
        sky.setColorAt(0, QColor('#e6f0e6'))
        sky.setColorAt(1, QColor('#c9dcb4'))
        painter.fillRect(pane, sky)
        painter.save()
        painter.setClipRect(pane, Qt.IntersectClip)
        painter.setPen(Qt.NoPen)
        for x, y, size, color in ((.1, .95, .8, '#a9c48f'), (.65, 1.0, .9, '#b7cf9c'), (.4, .8, .45, '#bdd3a3')):
            painter.setBrush(QColor(color))
            side = pane.width() * size
            painter.drawEllipse(QPointF(pane.left() + pane.width() * x, pane.top() + pane.height() * y), side / 2, side / 2)
        painter.restore()
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(QColor('#b98d5e'), 7, Qt.SolidLine, Qt.SquareCap, Qt.MiterJoin))
        painter.drawRect(pane)
        painter.setPen(QPen(QColor('#b98d5e'), 4))
        painter.drawLine(QPointF(pane.center().x(), pane.top()), QPointF(pane.center().x(), pane.bottom()))
        painter.drawLine(QPointF(pane.left(), pane.center().y()), QPointF(pane.right(), pane.center().y()))
        # A soft patch of light falling from the window toward the pot.
        light = QPainterPath(QPointF(pane.right() + 8, pane.top()))
        light.lineTo(QPointF(rect.left() + rect.width() * .72, table_top))
        light.lineTo(QPointF(rect.left() + rect.width() * .36, table_top))
        light.lineTo(QPointF(pane.right() + 8, pane.bottom()))
        light.closeSubpath()
        painter.fillPath(light, QColor(255, 252, 232, 95))
    paint_wood(painter, QRectF(rect.left(), table_top, rect.width(), rect.bottom() - table_top + 1))
    painter.setClipPath(clip)
    painter.setBrush(Qt.NoBrush)
    painter.setPen(QPen(QColor(LINE), 2))
    painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 13, 13)
    painter.restore()


def _icon_pixmap(name, color, size):
    ratio = 2
    pixmap = QPixmap(size * ratio, size * ratio)
    pixmap.setDevicePixelRatio(ratio)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.scale(size / 24, size / 24)
    ink = QColor(color)
    painter.setPen(QPen(ink, 1.7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    painter.setBrush(Qt.NoBrush)

    def line(*points):
        painter.drawPolyline([QPointF(x, y) for x, y in points])

    if name == 'pot':
        painter.setBrush(ink)
        painter.drawRoundedRect(QRectF(5, 11, 14, 3), 1, 1)
        painter.drawPolygon([QPointF(6.5, 15), QPointF(17.5, 15), QPointF(16, 21), QPointF(8, 21)])
        line((12, 10), (12, 5))
        for left in (True, False):
            leaf = QPainterPath(QPointF(12, 8))
            side = -1 if left else 1
            leaf.quadTo(12 + side * 1, 3, 12 + side * 6, 3)
            leaf.quadTo(12 + side * 6, 8, 12, 8)
            painter.drawPath(leaf)
    elif name == 'garden':
        for x in (4, 9.4, 14.8):
            painter.drawPolygon([QPointF(x, 20), QPointF(x, 7), QPointF(x + 2.2, 4), QPointF(x + 4.4, 7), QPointF(x + 4.4, 20)])
        line((2, 11), (22, 11))
        line((2, 16), (22, 16))
    elif name == 'shop':
        line((5, 11), (5, 20), (19, 20), (19, 11))
        painter.setBrush(ink)
        painter.drawPolygon([QPointF(4.5, 4), QPointF(19.5, 4), QPointF(21.5, 9.5), QPointF(2.5, 9.5)])
        painter.setBrush(Qt.NoBrush)
        painter.drawRect(QRectF(10, 14, 4.5, 6))
    elif name == 'book':
        for side in (-1, 1):
            page = QPainterPath(QPointF(12, 6.5))
            page.quadTo(12 + side * 4, 3.5, 12 + side * 9.5, 5)
            page.lineTo(12 + side * 9.5, 18.5)
            page.quadTo(12 + side * 4, 17, 12, 20)
            painter.drawPath(page)
        line((12, 6.5), (12, 20))
    elif name == 'water':
        painter.setBrush(ink)
        painter.drawRoundedRect(QRectF(7, 10, 10, 10), 2, 2)
        painter.setBrush(Qt.NoBrush)
        line((7, 16), (3, 9), (1.5, 10))
        painter.drawArc(QRectF(12, 7.5, 10, 10), -80 * 16, 190 * 16)
        painter.drawArc(QRectF(8, 6, 8, 8), 0, 180 * 16)
    elif name == 'mist':
        painter.setBrush(ink)
        painter.drawRoundedRect(QRectF(9, 11, 9, 10), 2.5, 2.5)
        painter.drawRect(QRectF(11.5, 7.5, 4, 3))
        painter.drawRoundedRect(QRectF(8, 4, 9, 3), 1, 1)
        for x, y in ((4.5, 3), (3, 5.5), (4.5, 8)):
            painter.drawEllipse(QPointF(x, y), .5, .5)
    elif name == 'fertilizer':
        line((7, 5), (17, 5), (19, 20), (5, 20), (7, 5))
        line((7, 8), (17, 8))
        painter.setBrush(ink)
        leaf = QPainterPath(QPointF(9, 17))
        leaf.quadTo(8.5, 11, 15.5, 11)
        leaf.quadTo(15.5, 17, 9, 17)
        painter.drawPath(leaf)
    elif name == 'expand':
        line((13.5, 5), (19, 5), (19, 10.5))
        line((10.5, 19), (5, 19), (5, 13.5))
        line((19, 5), (13.5, 10.5))
        line((5, 19), (10.5, 13.5))
    elif name == 'shrink':
        line((19, 10.5), (13.5, 10.5), (13.5, 5))
        line((5, 13.5), (10.5, 13.5), (10.5, 19))
        line((13.5, 10.5), (19, 5))
        line((10.5, 13.5), (5, 19))
    painter.end()
    return pixmap


@lru_cache(maxsize=None)
def tool_icon(name, size=24, color=INK, checked=CREAM):
    icon = QIcon()
    icon.addPixmap(_icon_pixmap(name, color, size), QIcon.Normal, QIcon.Off)
    icon.addPixmap(_icon_pixmap(name, checked, size), QIcon.Normal, QIcon.On)
    icon.addPixmap(_icon_pixmap(name, '#b3a892', size), QIcon.Disabled, QIcon.Off)
    return icon


class MenuBar(QWidget):
    """The shared bottom menu: a cream tray resting on a wooden shelf."""
    pageRequested = Signal(int)

    def __init__(self, entries):
        super().__init__()
        self.setFixedHeight(74)
        self.setStyleSheet(f'''
            QPushButton {{background:transparent;border:0;border-radius:10px;color:{INK};
                font-size:14px;font-weight:600;padding:4px 8px;}}
            QPushButton:hover {{background:#efe5d2;}}
            QPushButton:focus {{border:2px solid #7c8968;}}
            QPushButton:checked {{background:{GREEN};color:{CREAM};}}
            QPushButton:checked:focus {{border:2px solid #c9d6b4;}}
        ''')
        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 13, 20, 13)
        layout.setSpacing(6)
        self.group = QButtonGroup(self)
        self.buttons = {}
        for page, label, icon in entries:
            button = QPushButton(' ' + label)
            button.setIcon(tool_icon(icon))
            button.setIconSize(QSize(24, 24))
            button.setCheckable(True)
            button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            button.setAccessibleName(label + ' 화면')
            button.clicked.connect(lambda checked=False, target=page: self.pageRequested.emit(target))
            self.group.addButton(button)
            self.buttons[page] = button
            layout.addWidget(button, 1)

    def select(self, page):
        """Highlight the open page, or nothing while Settings is open."""
        self.group.setExclusive(False)
        for key, button in self.buttons.items():
            button.setChecked(key == page)
        self.group.setExclusive(True)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        paint_wood(painter, QRectF(self.rect()), 12)
        painter.setPen(QPen(QColor(LINE), 1))
        painter.setBrush(QColor(CREAM))
        painter.drawRoundedRect(QRectF(self.rect()).adjusted(12.5, 8.5, -12.5, -8.5), 13, 13)


class CareButton(QPushButton):
    """A normal button in the compact view and an illustrated tool card in the large view."""

    def __init__(self, text, icon, heading):
        super().__init__(text)
        self.icon_name, self.heading = icon, heading
        self.detail = ''
        self.large = False

    def set_large(self, large):
        self.large = large
        self.setFixedHeight(88 if large else 32)
        self.update()

    def set_detail(self, detail):
        if detail != self.detail:
            self.detail = detail
            self.update()

    def paintEvent(self, event):
        if not self.large:
            super().paintEvent(event)
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        active = self.isEnabled()
        hovered = active and self.underMouse()
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        painter.setPen(QPen(QColor('#7c8968' if self.hasFocus() else '#b09a78' if hovered else LINE),
                            2 if self.hasFocus() else 1))
        painter.setBrush(QColor('#f3eddf' if not active else '#efe5d2' if self.isDown() else CREAM))
        painter.drawRoundedRect(rect, 12, 12)
        font = painter.font()
        font.setPixelSize(17)
        font.setBold(True)
        painter.setFont(font)
        width = painter.fontMetrics().horizontalAdvance(self.heading)
        left = (self.width() - width - 34) / 2
        tool_icon(self.icon_name, 26, GREEN).paint(
            painter, round(left), 14, 26, 26, Qt.AlignCenter, QIcon.Normal if active else QIcon.Disabled)
        painter.setPen(QColor(INK if active else '#968b77'))
        painter.drawText(QRectF(left + 34, 12, width + 4, 30), Qt.AlignVCenter, self.heading)
        # The state sits in its own pill so ready tools stand out at a glance.
        pill = QRectF(12, 50, self.width() - 24, 26)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(GREEN if active else '#e6decd'))
        painter.drawRoundedRect(pill, 8, 8)
        font.setPixelSize(12)
        painter.setFont(font)
        painter.setPen(QColor(CREAM if active else '#74695a'))
        text = painter.fontMetrics().elidedText(self.detail or self.text(), Qt.ElideRight, round(pill.width() - 8))
        painter.drawText(pill, Qt.AlignCenter, text)


class ResizeEdge(QWidget):
    """Invisible grip: the frameless window has no system border to drag."""
    THICKNESS = 6

    def __init__(self, window, edges, cursor):
        super().__init__(window)
        self.edges = edges
        self.setCursor(cursor)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setStyleSheet('background:transparent;')

    def place(self, width, height):
        size, corner = self.THICKNESS, self.THICKNESS * 2
        horizontal = self.edges & (Qt.LeftEdge | Qt.RightEdge)
        vertical = self.edges & (Qt.TopEdge | Qt.BottomEdge)
        if horizontal and vertical:
            self.setGeometry(0 if self.edges & Qt.LeftEdge else width - corner,
                             0 if self.edges & Qt.TopEdge else height - corner, corner, corner)
        elif horizontal:
            self.setGeometry(0 if self.edges & Qt.LeftEdge else width - size, corner, size, height - corner * 2)
        else:
            self.setGeometry(corner, 0 if self.edges & Qt.TopEdge else height - size, width - corner * 2, size)

    def paintEvent(self, event):
        pass

    def mousePressEvent(self, event):
        handle = self.window().windowHandle()
        if event.button() == Qt.LeftButton and handle:
            handle.startSystemResize(self.edges)


def resize_edges(window):
    left, right, top, bottom = Qt.LeftEdge, Qt.RightEdge, Qt.TopEdge, Qt.BottomEdge
    return [ResizeEdge(window, edges, cursor) for edges, cursor in (
        (left, Qt.SizeHorCursor), (right, Qt.SizeHorCursor), (top, Qt.SizeVerCursor), (bottom, Qt.SizeVerCursor),
        (left | top, Qt.SizeFDiagCursor), (right | bottom, Qt.SizeFDiagCursor),
        (right | top, Qt.SizeBDiagCursor), (left | bottom, Qt.SizeBDiagCursor),
    )]
