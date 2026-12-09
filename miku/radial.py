"""Круговое меню: 8 секторов, иконки нарисованы кодом, у каждой своя анимация при наведении."""
import math, time
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QPainterPath, QRadialGradient, QLinearGradient, QGuiApplication
from PySide6.QtWidgets import QWidget, QLineEdit

SIZE = 460
R_IN, R_OUT, GAP = 84.0, 196.0, 3.0


def _mix(a: QColor, b: QColor, t):
    return QColor(int(a.red() + (b.red() - a.red()) * t), int(a.green() + (b.green() - a.green()) * t), int(a.blue() + (b.blue() - a.blue()) * t))


def _light(c: QColor, f): return _mix(c, QColor("#FFFFFF"), f)


# ---------- иконки: рисуются в начале координат, размер ~ 36px; t — время, h — наведение 0..1 ----------
def ic_run(p, t, h, col, col2):
    p.translate(h * (math.sin(t * 7) * .5 + .5) * 7, 0)
    path = QPainterPath(); path.moveTo(-10, -13); path.lineTo(-10, 13); path.lineTo(15, 0); path.closeSubpath()
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(col); p.drawPath(path)
    if h > .05:
        c = QColor(col2); c.setAlphaF(min(1, h) * .8); p.setPen(QPen(c, 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for k, y in enumerate((-8, 0, 8)): off = (t * 30 + k * 6) % 12; p.drawLine(QPointF(-17 - off, y), QPointF(-23 - off, y))


def ic_eye(p, t, h, col, col2):
    blink = 1 - .88 * (max(0, math.sin(t * 2.4)) ** 40) * (1 if h > .05 else 0)
    p.save(); p.scale(1, blink)
    path = QPainterPath(); path.moveTo(-17, 0); path.quadTo(0, -17, 17, 0); path.quadTo(0, 17, -17, 0)
    p.setPen(QPen(col, 2.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawPath(path)
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(col2); p.drawEllipse(QPointF(math.cos(t * 2.2) * 5 * h, math.sin(t * 2.2) * 2.5 * h), 5.5, 5.5)
    p.restore()


def ic_dance(p, t, h, col, col2):
    p.rotate(math.sin(t * 6) * 13 * h)
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(col); p.save(); p.translate(-5, 10); p.rotate(-20); p.drawEllipse(QPointF(0, 0), 7, 5); p.restore()
    p.setPen(QPen(col, 2.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)); p.drawLine(QPointF(1, 8), QPointF(1, -15))
    fl = QPainterPath(); fl.moveTo(1, -15); fl.cubicTo(8, -13, 12, -9, 10, -3); p.setBrush(Qt.BrushStyle.NoBrush); p.drawPath(fl)
    if h > .05:
        for k in range(3):
            ph = (t * .9 + k / 3) % 1; c = QColor(col2); c.setAlphaF((1 - ph) * min(1, h))
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(c); p.drawEllipse(QPointF(-14 + k * 13, -4 - ph * 22), 2.6, 2.6)


def _star(r1, r2, n=4):
    path = QPainterPath()
    for i in range(n * 2):
        a = math.pi * i / n - math.pi / 2; r = r1 if i % 2 == 0 else r2
        (path.moveTo if i == 0 else path.lineTo)(math.cos(a) * r, math.sin(a) * r)
    path.closeSubpath(); return path


def ic_sparkle(p, t, h, col, col2):
    p.save(); p.rotate(t * 80 * h); p.setPen(Qt.PenStyle.NoPen); p.setBrush(col); p.drawPath(_star(16, 4.5)); p.restore()
    for k, (x, y) in enumerate(((-14, -12), (14, 11), (13, -14))):
        s = .35 + .65 * abs(math.sin(t * 5 * (h + .15) + k * 2)); p.save(); p.translate(x, y); p.scale(s, s); p.setBrush(col2); p.drawPath(_star(6, 2)); p.restore()


def ic_heart(p, t, h, col, col2):
    k = 1 + .2 * h * abs(math.sin(t * 6.5)); p.scale(k, k)
    path = QPainterPath(); path.moveTo(0, 12); path.cubicTo(-20, -2, -11, -17, 0, -7); path.cubicTo(11, -17, 20, -2, 0, 12)
    p.setPen(QPen(col, 2.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)); p.setBrush(_mix(col2, col, .2) if h > .05 else Qt.BrushStyle.NoBrush); p.drawPath(path)


def ic_moon(p, t, h, col, col2):
    p.translate(0, math.sin(t * 3) * 2.2 * h)
    a = QPainterPath(); a.addEllipse(QPointF(-2, 0), 13, 13); b = QPainterPath(); b.addEllipse(QPointF(4, -4), 11, 11)
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(col); p.drawPath(a.subtracted(b))
    if h > .05:
        f = QFont(); f.setBold(True)
        for k in range(2):
            ph = (t * .6 + k * .5) % 1; c = QColor(col2); c.setAlphaF(math.sin(ph * math.pi) * min(1, h)); f.setPixelSize(8 + k * 4); p.setFont(f); p.setPen(c)
            p.drawText(QPointF(8 + k * 5, 2 - ph * 24), "z")


def ic_gear(p, t, h, col, col2):
    p.rotate(t * 75 * h); p.setPen(Qt.PenStyle.NoPen); p.setBrush(col)
    for i in range(8): p.save(); p.rotate(i * 45); p.drawRoundedRect(QRectF(-3.2, -16, 6.4, 8), 1.5, 1.5); p.restore()
    p.drawEllipse(QPointF(0, 0), 11.5, 11.5); p.setBrush(col2 if h > .05 else QColor(0, 0, 0, 150)); p.drawEllipse(QPointF(0, 0), 4.6, 4.6)


def ic_stop(p, t, h, col, col2):
    p.translate(math.sin(t * 32) * 1.6 * h, 0)
    if h > .05:
        ph = (t * 1.3) % 1; c = QColor(col2); c.setAlphaF((1 - ph) * min(1, h) * .8); p.setPen(QPen(c, 2.4)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawEllipse(QPointF(0, 0), 13 + ph * 10, 13 + ph * 10)
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(col); p.drawRoundedRect(QRectF(-11, -11, 22, 22), 5, 5)


class RadialMenu(QWidget):
    def __init__(self, app):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.app = app; self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground); self.setMouseTracking(True); self.setFixedSize(SIZE, SIZE)
        self.input = QLineEdit(self); self.input.setPlaceholderText("Команда…"); self.input.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.input.setGeometry(SIZE // 2 - 64, SIZE // 2 + 14, 128, 30); self.input.returnPressed.connect(self.run)
        self.items = [("Выполнить", ic_run, self.run), ("Что на экране?", ic_eye, lambda: self.go("Опиши, что сейчас на экране, и чем можешь помочь.")),
                      ("Танец", ic_dance, lambda: (app.mascot.fun("dance", 6000), app.say("Танцуем! ♪", brief=True))), ("Анимации", ic_sparkle, app.demo),
                      ("Погладить", ic_heart, app.pet), ("Спать", ic_moon, app.sleep), ("Настройки", ic_gear, app.open_settings), ("Стоп", ic_stop, app.stop)]
        self.hov = [0.0] * 8; self.app_t = [0.0] * 8; self.sel = -1; self.press = -1; self.t = 0.0; self.open_t = 0.0; self.last = time.monotonic()
        self.timer = QTimer(self); self.timer.timeout.connect(self.tick)

    # --- геометрия ---
    def hit(self, pos):
        dx, dy = pos.x() - SIZE / 2, pos.y() - SIZE / 2; r = math.hypot(dx, dy)
        if r < R_IN - 4 or r > R_OUT + 14: return -1
        return int(((math.degrees(math.atan2(dx, -dy)) + 22.5) % 360) // 45)

    def refresh(self):
        pal = self.app.pack.palette()
        self.input.setStyleSheet(f"background:{pal['surface']};color:{pal['text']};border:2px solid {pal['accent']};border-radius:14px;padding:2px 8px;font-size:12px;")

    def open_near(self):
        self.refresh(); m = self.app.mascot; sc = QGuiApplication.primaryScreen().availableGeometry()
        c = m.geometry().center(); x = max(sc.left(), min(c.x() - SIZE // 2, sc.right() - SIZE)); y = max(sc.top(), min(c.y() - SIZE // 2, sc.bottom() - SIZE))
        self.move(x, y); self.open_t = 0.0; self.hov = [0.0] * 8; self.sel = -1; self.last = time.monotonic(); self.show(); self.raise_(); self.activateWindow(); self.input.setFocus(); self.timer.start(16)

    def hideEvent(self, e): self.timer.stop(); super().hideEvent(e)

    def tick(self):
        now = time.monotonic(); dt = min(now - self.last, .05); self.last = now; self.t += dt; self.open_t = min(1.0, self.open_t + dt * 2.6)
        for i in range(8):
            self.hov[i] += ((1.0 if i == self.sel else 0.0) - self.hov[i]) * min(1, dt * 14)
        self.update()

    # --- действия ---
    def run(self):
        t = self.input.text().strip()
        if t: self.input.clear(); self.go(t)
        else: self.input.setFocus(); self.input.setPlaceholderText("Сначала напиши команду")
    def go(self, goal): self.hide(); self.app.run_goal(goal)

    def mouseMoveEvent(self, e): self.sel = self.hit(e.position())
    def leaveEvent(self, e): self.sel = -1
    def mousePressEvent(self, e):
        i = self.hit(e.position())
        if i < 0 and math.hypot(e.position().x() - SIZE / 2, e.position().y() - SIZE / 2) > R_OUT: self.hide(); return
        self.press = i
    def mouseReleaseEvent(self, e):
        i = self.hit(e.position()); p, self.press = self.press, -1
        if i >= 0 and i == p:
            fn = self.items[i][2]
            if fn == self.run: fn()
            else: self.hide(); fn()

    # --- отрисовка ---
    def paintEvent(self, ev):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); pal = self.app.pack.palette()
        acc, acc2, bg, sur = QColor(pal["accent"]), QColor(pal["accent2"]), QColor(pal["bg"]), QColor(pal["surface"])
        o = self.open_t; ease = 1 + 2.2 * (o - 1) ** 3 + 1.2 * (o - 1) ** 2   # easeOutBack
        c = QPointF(SIZE / 2, SIZE / 2); p.translate(c); p.scale(max(.01, .55 + .45 * ease), max(.01, .55 + .45 * ease)); p.setOpacity(min(1, o * 1.6))
        span = 45 - GAP
        for i, (label, icon, _) in enumerate(self.items):
            h = self.hov[i]; a = min(1, max(0, (o - i * .05) / .5)); pr = 1 if self.press == i else 0
            ro = R_OUT + 12 * h - 4 * pr; ri = R_IN - 3 * h
            outer = QRectF(-ro, -ro, ro * 2, ro * 2); inner = QRectF(-ri, -ri, ri * 2, ri * 2); st = 90 - i * 45 - span / 2
            path = QPainterPath(); path.arcMoveTo(outer, st); path.arcTo(outer, st, span); path.arcTo(inner, st + span, -span); path.closeSubpath()
            base = QColor("#FF5470") if label == "Стоп" else _mix(acc, acc2, i / 7)
            if h > .02:
                gl = QColor(base); gl.setAlphaF(.28 * h); p.setPen(Qt.PenStyle.NoPen); p.setBrush(gl); p.save(); p.scale(1 + .06 * h, 1 + .06 * h); p.drawPath(path); p.restore()
            g = QRadialGradient(QPointF(0, 0), ro); g.setColorAt(ri / ro, _mix(sur, base, .25 + .55 * h)); g.setColorAt(1, _mix(bg, base, .12 + .6 * h))
            p.setBrush(g); e = QColor(base); e.setAlphaF(.55 + .45 * h); p.setPen(QPen(e, 2)); p.drawPath(path)
            ang = math.radians(i * 45); rm = (ri + ro) / 2; ix, iy = math.sin(ang) * rm, -math.cos(ang) * rm
            p.save(); p.translate(ix, iy); k = (1 + .28 * h) * (.5 + .5 * a) * (.9 if pr else 1); p.scale(k, k)
            icon(p, self.t, h, _light(base, .55) if h > .05 else _light(base, .35), _light(acc2 if label != "Стоп" else QColor("#FFB3C0"), .25)); p.restore()
        # центр
        hg = QRadialGradient(QPointF(0, -10), R_IN); hg.setColorAt(0, _mix(sur, acc, .2)); hg.setColorAt(1, bg)
        p.setBrush(hg); p.setPen(QPen(acc, 2.5)); p.drawEllipse(QPointF(0, 0), R_IN - 10, R_IN - 10)
        nf = QFont(); nf.setBold(True); nf.setPixelSize(15); p.setFont(nf); p.setPen(acc)
        p.drawText(QRectF(-70, -50, 140, 22), Qt.AlignmentFlag.AlignCenter, self.app.pack.title)
        lf = QFont(); lf.setPixelSize(12); p.setFont(lf); p.setPen(QColor(pal["dim"]))
        p.drawText(QRectF(-70, -26, 140, 36), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.items[self.sel][0] if self.sel >= 0 else "Выбери действие")
