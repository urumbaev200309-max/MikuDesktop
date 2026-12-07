"""FxButton — порт кнопки из Android v7: градиент, круглый значок, стрелка ›, волна от курсора, блик,
пружинка при нажатии и СВОЯ анимация значка (bounce/spin/shake/pulse/wobble/pop), каскадное появление."""
import math
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF, QVariantAnimation, QEasingCurve, QSize
from PySide6.QtGui import QPainter, QColor, QLinearGradient, QRadialGradient, QPen, QFont, QFontMetrics, QPainterPath
from PySide6.QtWidgets import QAbstractButton, QSizePolicy

FX = ["bounce", "spin", "shake", "pulse", "wobble", "pop"]


def lighten(c: QColor, f): return QColor(int(c.red() + (255 - c.red()) * f), int(c.green() + (255 - c.green()) * f), int(c.blue() + (255 - c.blue()) * f))
def darken(c: QColor, f): return QColor(int(c.red() * (1 - f)), int(c.green() * (1 - f)), int(c.blue() * (1 - f)))


def parse(text: str):
    t = text.strip(); icon, body = "", t
    sp = t.find(" ")
    if sp > 0:
        first = t[:sp]
        if len(first) <= 3 and first.endswith(".") and first[:-1].isdigit(): icon, body = first[:-1], t[sp + 1:].strip()
        elif not any(ch.isalnum() for ch in first): icon, body = first, t[sp + 1:].strip()
    if not icon:
        icon = "🎚" if t.startswith("Режим") else "🔌" if t.startswith("Провайдер") else "🔋" if t.startswith("Энерго") else "✦"
    fx = {"▶": "pop", "⏹": "shake", "🗑": "shake", "✖": "shake", "🎬": "spin", "💃": "spin", "⏱": "spin", "🎭": "spin", "🎤": "pulse", "🎧": "pulse",
          "🩺": "pulse", "🧠": "pulse", "🔔": "wobble", "🔦": "wobble", "📷": "wobble", "💾": "pop", "✅": "pop", "✨": "pop"}.get(icon) or FX[abs(hash(icon)) % len(FX)]
    return icon, body, fx


def _keyframes(t, pts):
    """Линейная интерполяция по ключевым значениям pts равномерно на 0..1."""
    n = len(pts) - 1; x = min(max(t, 0), 1) * n; i = min(int(x), n - 1); f = x - i
    return pts[i] + (pts[i + 1] - pts[i]) * f


class FxButton(QAbstractButton):
    def __init__(self, text, pal, primary=False, compact=False, accent=None, parent=None):
        super().__init__(parent)
        self.pal, self.primary, self.compact, self.accent_override = pal, primary, compact, accent
        self.icon_t, self.label, self.fx = parse(text)
        self._press = 0.0; self._fx = -1.0; self._shine = -1.0; self._rip = -1.0; self._alpha = 1.0; self._rp = QPointF()
        self.setCursor(Qt.CursorShape.PointingHandCursor); self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._ap = self._anim("_press", 1, 0, 90); self._afx = self._anim("_fx", 0, 1, 520, QEasingCurve.Type.Linear, True)
        self._ash = self._anim("_shine", 0, 1, 520, QEasingCurve.Type.Linear, True); self._ar = self._anim("_rip", 0, 1, 480, QEasingCurve.Type.OutCubic, True)
        self._aa = self._anim("_alpha", 0, 1, 340, QEasingCurve.Type.OutCubic)
        self.clicked.connect(self.play)

    def setText(self, text):
        self.icon_t, self.label, self.fx = parse(text); self.updateGeometry(); self.update()

    def _anim(self, attr, a, b, ms, curve=QEasingCurve.Type.OutQuad, reset=False):
        an = QVariantAnimation(self); an.setStartValue(float(a)); an.setEndValue(float(b)); an.setDuration(ms); an.setEasingCurve(curve)
        an.valueChanged.connect(lambda v, attr=attr: (setattr(self, attr, v), self.update()))
        if reset: an.finished.connect(lambda attr=attr: (setattr(self, attr, -1.0), self.update()))
        return an

    def _go(self, an, a, b, ms, curve=None):
        an.stop(); an.setStartValue(float(a)); an.setEndValue(float(b)); an.setDuration(ms)
        if curve is not None: an.setEasingCurve(curve)
        an.start()

    def play(self):
        self._go(self._afx, 0, 1, 520); self._go(self._ash, 0, 1, 520)

    def appear(self, delay_ms):
        self._alpha = 0.0; self.update(); QTimer.singleShot(int(delay_ms), lambda: self._go(self._aa, 0, 1, 340))

    def mousePressEvent(self, e):
        self._rp = e.position(); self._go(self._ar, 0, 1, 480); self._go(self._ap, self._press, 1, 90, QEasingCurve.Type.OutQuad); super().mousePressEvent(e)
    def mouseReleaseEvent(self, e):
        self._go(self._ap, self._press, 0, 280, QEasingCurve.Type.OutBack); super().mouseReleaseEvent(e)

    def sizeHint(self):
        f = QFont(); f.setBold(True); f.setPointSizeF(10 if self.compact else 11)
        bs = 26 if self.compact else 38
        return QSize(int(16 + bs + 12 + QFontMetrics(f).horizontalAdvance(self.label) + (0 if self.compact else 28)), 36 if self.compact else 52)
    def minimumSizeHint(self): return QSize(60, self.sizeHint().height())

    def paintEvent(self, ev):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        pal = self.pal(); acc = QColor(self.accent_override or pal["accent"]); acc2 = QColor(pal["accent2"]); fill = QColor(pal["surface"])
        p.setOpacity(max(0.0, self._alpha)); p.translate(0, (1 - max(0.0, self._alpha)) * 14)
        sc = 1 - 0.05 * self._press; c = self.rect().center(); p.translate(c.x(), c.y()); p.scale(sc, sc); p.translate(-c.x(), -c.y())
        r = QRectF(self.rect()).adjusted(2, 2, -2, -2); rad = 14 if self.compact else 20
        path = QPainterPath(); path.addRoundedRect(r, rad, rad)
        g = QLinearGradient(r.topLeft(), r.bottomRight() if self.primary else r.bottomLeft())
        if self.primary: g.setColorAt(0, acc); g.setColorAt(1, acc2)
        else: g.setColorAt(0, lighten(fill, .14)); g.setColorAt(1, fill)
        p.fillPath(path, g)
        edge = QColor(acc); edge.setAlpha(0xB0); p.setPen(QPen(edge, 1.5)); p.drawPath(path)
        ink = QColor("#001018") if self.primary else QColor("#FFFFFF")
        bs = 26 if self.compact else 38; bx = r.left() + (8 if self.compact else 12); by = r.center().y()
        bc = QPointF(bx + bs / 2, by)
        bg = QLinearGradient(bc.x() - bs / 2, bc.y() - bs / 2, bc.x() + bs / 2, bc.y() + bs / 2)
        bg.setColorAt(0, lighten(acc, .25) if not self.primary else QColor(255, 255, 255, 200)); bg.setColorAt(1, darken(acc, .55) if not self.primary else darken(acc2, .35))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(bg); p.drawEllipse(bc, bs / 2, bs / 2)
        # значок со своей анимацией
        t = self._fx; p.save(); p.translate(bc)
        if t >= 0:
            if self.fx == "bounce": p.translate(0, -abs(math.sin(math.pi * t)) * 10 * (1 - t * .3))
            elif self.fx == "spin": p.rotate(360 * (1 - (1 - t) ** 3))
            elif self.fx == "shake": p.translate(5 * math.sin(t * 6 * math.pi) * (1 - t), 0)
            elif self.fx == "wobble": p.rotate(22 * math.sin(t * 3 * math.pi) * (1 - t))
            elif self.fx == "pulse": k = 1 + .4 * math.sin(math.pi * t); p.scale(k, k)
            elif self.fx == "pop": k = _keyframes(t, [1, .55, 1.3, 1]); p.scale(k, k)
        f = QFont(); f.setPixelSize(int(bs * .5)); p.setFont(f); p.setPen(QColor("#FFFFFF")); p.drawText(QRectF(-bs / 2, -bs / 2, bs, bs), Qt.AlignmentFlag.AlignCenter, self.icon_t)
        p.restore()
        # подпись и стрелка
        lf = QFont(); lf.setBold(True); lf.setPointSizeF(10 if self.compact else 11); p.setFont(lf); p.setPen(ink)
        lx = bx + bs + (6 if self.compact else 12); rw = r.right() - lx - (6 if self.compact else 28)
        txt = QFontMetrics(lf).elidedText(self.label, Qt.TextElideMode.ElideRight, int(rw))
        p.drawText(QRectF(lx, r.top(), rw, r.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, txt)
        if not self.compact:
            af = QFont(); af.setBold(True); af.setPointSize(16); p.setFont(af); p.setPen(ink if self.primary else acc)
            p.drawText(QRectF(r.right() - 26 + 5 * self._press, r.top(), 22, r.height()), Qt.AlignmentFlag.AlignCenter, "›")
        # волна и блик (по форме кнопки)
        p.setClipPath(path)
        if self._rip >= 0:
            mr = math.hypot(r.width(), r.height()); col = QColor(acc if not self.primary else QColor("#FFFFFF")); col.setAlpha(int((1 - self._rip) * 90))
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(col); p.drawEllipse(self._rp, mr * self._rip, mr * self._rip)
        if self._shine >= 0:
            bw = r.width() * .30; x = self._shine * (r.width() + bw * 2) - bw + r.left()
            sg = QLinearGradient(x, 0, x + bw, 0); sg.setColorAt(0, QColor(255, 255, 255, 0)); sg.setColorAt(.5, QColor(255, 255, 255, 85)); sg.setColorAt(1, QColor(255, 255, 255, 0))
            p.setBrush(sg); p.setPen(Qt.PenStyle.NoPen); p.drawRect(QRectF(x, r.top(), bw, r.height()))
