"""Окна: маскот, облачко, панель, настройки, трей."""
import json, os, random, sys, threading, time
from PySide6.QtCore import Qt, QTimer, QPointF, QRectF, QObject, Signal, QPoint
from PySide6.QtGui import QPainter, QColor, QLinearGradient, QPen, QIcon, QGuiApplication, QCursor
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QPushButton, QLineEdit, QGridLayout, QVBoxLayout, QHBoxLayout, QDialog,
                               QTabWidget, QFormLayout, QComboBox, QCheckBox, QSpinBox, QPlainTextEdit, QFileDialog, QMessageBox,
                               QInputDialog, QSystemTrayIcon, QMenu)
from . import core
from .core import Config, PROVIDERS, provider, DEFAULT_PERSONALITY
from .pack import Pack, Animator, EMOTION_ANIM, BUILTIN
from .agent import Runner
from .fx import FxButton
from .radial import RadialMenu

# ---------------- реплики ----------------
def _l(x): return x.split("|")
LINES = {
    "greet_morning": _l("Доброе утро! Я {n} — сегодня всё получится!|Утро! Кофе налит, я готова помогать.|О, ты проснулся! Чем займёмся?|Доброе утро! Я уже на рабочем столе."),
    "greet_day": _l("Привет! Я {n}. Чем помочь?|Я тут! Что делаем?|Здравствуй! Дай задачку — я с радостью.|Привет-привет! Нужна помощь с компьютером?"),
    "greet_evening": _l("Добрый вечер! Как прошёл день?|Вечер! Давай закончим дела и отдохнём.|Привет! Я никуда не уходила.|Добрый вечер! Чем помочь напоследок?"),
    "greet_night": _l("Ого, уже ночь… Я буду тихо.|Не спишь? Я тоже. Чем помочь?|Ночная смена! Только не засиживайся.|Тсс… ночной режим. Что нужно?"),
    "wake": _l("Ммм… проснулась! Что нового?|Ой, я вздремнула. Я слушаю!|*зевок* Я тут!|Доброе… что я пропустила?"),
    "pet": _l("Хихи, приятно!|Ой, щекотно!|Ты такой добрый! ❤|Мурр… то есть, спасибо!|Ещё-ещё!"),
    "mini_on": _l("Стала маленькой!|Мини-режим: я компактная.|Теперь я совсем кроха!"),
    "mini_off": _l("Снова нормального размера!|Вот я и выросла!|Опа, снова большая!"),
    "chatter": _l("Напоминаю: можно просто попросить меня «открой браузер».|Не забывай делать перерывы для глаз!|Двойной клик по мне — мини-режим.|Правый клик по мне — меню.|Можешь загрузить свою модель персонажа в настройках!|Мне нравится, когда ты вежливый ❤|Попей водички!|Сделать скриншот и объяснить, что на экране? Только скажи.|Я могу сама нажимать кнопки — только попроси."),
    "chatter_night": _l("Уже поздно… Может, спать?|Глубокая ночь. Береги глаза!|Я посторожу компьютер, а ты отдохни.|Сохранил работу? Вдруг пора на боковую."),
    "stopped": _l("Остановлено!|Всё, стою.|Поняла, отменяю.|Хорошо, прекращаю."),
    "cancel": _l("Хорошо, отменяю!|Ладно, не буду.|Как скажешь, пропускаю."),
    "steps_limit": _l("Я сделала много шагов и всё ещё не уверена. Уточни задачу?|Слишком долго возюкаюсь — остановлюсь, чтобы не зациклиться.|Лимит шагов. Давай разберём задачу по частям."),
    "err_net": _l("Нет интернета! Проверь подключение.|Сеть пропала… я без неё как без рук.|Не могу достучаться до нейросети."),
    "err_key": _l("Ключ не подошёл. Проверь его в настройках.|Провайдер отверг ключ (401/403). Он точно верный?|Похоже, проблема с API-ключом."),
    "err_model": _l("Не нашла такую модель или адрес. Проверь настройки!|404: модель или URL не существуют. Загрузи список моделей в настройках.|Тут что-то с названием модели."),
    "err_busy": _l("Серверы перегружены. Попробуем через пару секунд?|Слишком много желающих (429/503). Повтори чуть позже!|Нейросеть занята, подожди немного."),
    "err_generic": _l("Ой-ой, что-то пошло не так…|Не получилось. Повтори, пожалуйста?|Сбой. Попробуем ещё раз?"),
    "failsafe": _l("Ты увёл мышь в угол — это аварийная остановка. Всё прекращаю!|Мышь в углу экрана — стоп-кран сработал."),
    "model_loaded": _l("Ура, новый облик! Я {n}!|Вау, как я теперь выгляжу! Меня зовут {n}.|Примерила наряд — {n} на связи!"),
    "model_reset": _l("Я снова стандартная Мику!|Вернула старый облик."),
    "saved": _l("Сохранила настройки!|Готово, всё записала.|Настройки применены!"),
    "key_missing": _l("Сначала впиши API-ключ в настройках — без него я немая.|Мне нужен ключ нейросети! Правый клик → Настройки.|Открой настройки и добавь API-ключ."),
    "think": _l("Думаю…|Смотрю на экран…|Секундочку…|Разбираюсь…"),
}


class GuiCall(QObject):
    """Позволяет фоновому потоку выполнить функцию в потоке GUI и дождаться результата."""
    sig = Signal(object)
    def __init__(self):
        super().__init__(); self.sig.connect(self._run)
    def _run(self, job):
        try: job["res"] = job["fn"]()
        except Exception as e: job["err"] = e
        job["ev"].set()
    def call(self, fn, timeout=120):
        if threading.current_thread() is threading.main_thread(): return fn()
        job = {"fn": fn, "ev": threading.Event()}; self.sig.emit(job); job["ev"].wait(timeout)
        return job.get("res")


def qss(p):
    return f"""
QWidget {{ color:{p['text']}; font-size:13px; }}
QDialog, QTabWidget::pane {{ background:{p['bg']}; }}
QLabel {{ background:transparent; }}
QLineEdit, QPlainTextEdit, QComboBox, QSpinBox {{ background:{p['surface']}; border:2px solid {p['surface2']}; border-radius:10px; padding:6px 8px; selection-background-color:{p['accent']}; selection-color:#001; }}
QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus {{ border:2px solid {p['accent']}; }}
QComboBox QAbstractItemView {{ background:{p['surface']}; selection-background-color:{p['accent']}; selection-color:#001; border:1px solid {p['accent']}; }}
QPushButton {{ background:{p['surface']}; border:2px solid {p['surface2']}; border-radius:12px; padding:8px 12px; }}
QPushButton:hover {{ border:2px solid {p['accent']}; background:{p['surface2']}; }}
QPushButton:pressed {{ background:{p['accent']}; color:#001; padding-top:10px; }}
QPushButton[primary="true"] {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {p['accent']},stop:1 {p['accent2']}); color:#001; border:none; font-weight:bold; }}
QPushButton[primary="true"]:hover {{ background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {p['accent2']},stop:1 {p['accent']}); }}
QPushButton[danger="true"]:hover {{ border:2px solid #ff5470; }}
QCheckBox::indicator {{ width:18px; height:18px; border-radius:6px; border:2px solid {p['surface2']}; background:{p['surface']}; }}
QCheckBox::indicator:checked {{ background:{p['accent']}; border:2px solid {p['accent']}; }}
QTabBar::tab {{ background:{p['surface']}; padding:8px 14px; border-top-left-radius:10px; border-top-right-radius:10px; margin-right:3px; }}
QTabBar::tab:selected {{ background:{p['accent']}; color:#001; font-weight:bold; }}
"""


class Card(QWidget):
    """Окно со скруглённой градиентной подложкой и неоновой рамкой."""
    def __init__(self, app, radius=22):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.app, self.radius = app, radius
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pal = self.app.pack.palette(); r = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        g = QLinearGradient(r.topLeft(), r.bottomRight()); g.setColorAt(0, QColor(pal["bg"])); g.setColorAt(1, QColor(pal["surface"]))
        c = QColor(pal["bg"]); c.setAlpha(240)
        p.setBrush(g); pen = QPen(QColor(pal["accent"]), 2.5); p.setPen(pen); p.drawRoundedRect(r, self.radius, self.radius)


class Bubble(Card):
    def __init__(self, app):
        super().__init__(app, 18)
        self.tag = QLabel(); self.lab = QLabel(); self.lab.setWordWrap(True); self.lab.setMaximumWidth(320); self.lab.setMinimumWidth(160)
        lay = QVBoxLayout(self); lay.setContentsMargins(16, 10, 16, 12); lay.setSpacing(4); lay.addWidget(self.tag); lay.addWidget(self.lab)
        self.t = QTimer(self); self.t.timeout.connect(self._type); self.hide_t = QTimer(self); self.hide_t.setSingleShot(True); self.hide_t.timeout.connect(self.dismiss)
        self.full = ""; self.i = 0; self.sticky = False
    def show_text(self, text, sticky=False):
        pal = self.app.pack.palette()
        self.tag.setText(self.app.pack.title.upper()); self.tag.setStyleSheet(f"color:{pal['accent']};font-weight:bold;font-size:11px;letter-spacing:2px;")
        self.lab.setStyleSheet(f"color:{pal['text']};font-size:14px;")
        self.hide_t.stop(); self.full, self.i, self.sticky = text, 0, sticky
        self.lab.setText(""); self.show(); self.app.mascot.talking = True
        self.t.start(max(8, int(self.app.cfg["type_ms"])))
    def _type(self):
        self.i += 1; self.lab.setText(self.full[:self.i]); self.adjustSize(); self.place()
        if self.i >= len(self.full):
            self.t.stop(); self.app.mascot.talking = False
            if not self.sticky: self.hide_t.start(3000 + len(self.full) * 45)
    def place(self):
        m = self.app.mascot; sc = QGuiApplication.primaryScreen().availableGeometry()
        x = m.x() + m.width() // 2 - self.width() // 2; y = m.y() - self.height() + 10
        if y < sc.top() + 4: y = m.y() + m.height() - 10
        self.move(max(sc.left() + 4, min(x, sc.right() - self.width() - 4)), max(sc.top() + 4, y))
    def dismiss(self):
        self.t.stop(); self.hide_t.stop(); self.hide(); self.app.mascot.talking = False
    def mousePressEvent(self, e): self.dismiss()


class Mascot(QWidget):
    def __init__(self, app):
        fl = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if app.cfg["always_on_top"]: fl |= Qt.WindowType.WindowStaysOnTopHint
        super().__init__(None, fl); self.app = app; self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.anim = Animator(app.pack); self.facing = 1; self.mini = False
        self.walking = False; self.walk_until = 0; self.thinking = False; self.talking = False; self.dragging = False
        self.sleeping = False; self.fun_id = None; self.fun_until = 0; self.next_beh = time.monotonic() + 4; self.next_blink = time.monotonic() + 2.5
        self.last_act = time.monotonic(); self.last = time.monotonic(); self.fx = 0.0; self._press = None; self._moved = False; self._click_t = None
        self.resize_for()
        sc = QGuiApplication.primaryScreen().availableGeometry()
        pos = app.cfg["pos"]
        self.move(*(pos if pos else (sc.right() - 260, sc.bottom() - self.height() + 6))); self.fx = float(self.x())
        self.timer = QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(33)

    def resize_for(self): self.setFixedSize(*( (100, 100) if self.mini else (170, 170) ))

    def fun(self, id, ms=2600):
        if self.app.pack.anim(id).loop: self.fun_id, self.fun_until = id, time.monotonic() + ms / 1000
        else: self.anim.react(id)

    def poke(self):
        self.last_act = time.monotonic()
        if self.sleeping:
            self.sleeping = False; self.anim.play("idle", True); self.anim.react("yawn", lambda: self.anim.react("wave")); self.app.say(self.app.line("wake"), brief=True)

    def base(self, now):
        if self.dragging and self._moved: return "held"
        if self.sleeping: return "sleep"
        if self.fun_id and now < self.fun_until: return self.fun_id
        if self.thinking: return "think"
        if self.talking: return "talk"
        if self.walking: return "walk"
        return "idle"

    def tick(self):
        now = time.monotonic(); dt = min(now - self.last, .1); self.last = now
        calm = not (self.thinking or self.dragging or self.sleeping or self.app.panel.isVisible())
        if not self.thinking and not self.dragging and not self.sleeping and now - self.last_act > 90 and not self.app.panel.isVisible():
            self.sleeping = True; self.walking = False
        if calm and not self.talking and not (self.fun_id and now < self.fun_until):
            self.fun_id = None
            if self.walking and now >= self.walk_until: self.walking = False; self.next_beh = now + 2.5 + random.random() * 3.5
            elif not self.walking and now >= self.next_beh and not self.anim.reacting:
                r = random.random(); self.next_beh = now + 3 + random.random() * 5
                if r < .38 and self.app.cfg["walk"]:
                    self.walking = True; self.walk_until = now + 3 + random.random() * 5; self.fx = float(self.x()); self.facing = random.choice((1, -1))
                else:
                    opts = ["look", "wave", "yawn", "hop", "wink", "shy", "nod", "stretch" if "stretch" in BUILTIN else "bounce", "spin", "sparkle"]
                    self.fun(random.choice(opts), 3000)
            if now >= self.next_blink:
                self.next_blink = now + 2.2 + random.random() * 3
                if self.base(now) == "idle" and not self.anim.reacting: self.anim.react("blink")
        if self.walking and not self.dragging:
            sc = QGuiApplication.primaryScreen().availableGeometry()
            self.fx += self.facing * 60 * dt
            mx = sc.right() - self.width()
            if self.fx > mx: self.fx = mx; self.facing = -1
            elif self.fx < sc.left(): self.fx = sc.left(); self.facing = 1
            self.move(int(self.fx), self.y())
            if self.app.bubble.isVisible(): self.app.bubble.place()
        self.anim.extra_rot *= .85
        self.anim.play(self.base(now)); self.anim.minstep = dt
        self.anim.step(dt)
        if self.sleeping: self.timer.setInterval(100)
        elif self.timer.interval() != 33: self.timer.setInterval(33)
        self.update()

    def paintEvent(self, e):
        p = QPainter(self); pm = self.app.pack.pixmap(self.anim.frame); tf = self.anim.tf
        box = self.width() * .86; sc = min(box / pm.width(), box / pm.height()); pw, ph = pm.width() * sc, pm.height() * sc
        p.translate(self.width() / 2 + tf.dx, self.height() * .96 + tf.dy); p.rotate(tf.rot); p.scale(tf.sx * self.facing, tf.sy)
        p.drawPixmap(QRectF(-pw / 2, -ph, pw, ph), pm, QRectF(pm.rect()))

    # ---- мышь ----
    def mousePressEvent(self, e):
        self.poke()
        if e.button() == Qt.MouseButton.RightButton: return self.menu(e.globalPosition().toPoint())
        self.dragging = True; self._moved = False; self.walking = False
        self._press = e.globalPosition().toPoint(); self._origin = self.pos(); self._lastx = self._press.x()
    def mouseMoveEvent(self, e):
        if not self.dragging: return
        g = e.globalPosition().toPoint(); d = g - self._press
        if abs(d.x()) > 14 or abs(d.y()) > 14: self._moved = True
        if self._moved:
            self.anim.extra_rot = max(-22, min(22, self.anim.extra_rot * .8 + (g.x() - self._lastx) * 1.1))
            self.move(self._origin + d); self.fx = float(self.x()); self.app.bubble.place() if self.app.bubble.isVisible() else None
        self._lastx = g.x()
    def mouseReleaseEvent(self, e):
        if not self.dragging: return
        self.dragging = False
        if self._moved:
            self.anim.react("land"); self.app.cfg["pos"] = [self.x(), self.y()]
        else:
            self.anim.react("hop")
            if self._click_t and self._click_t.isActive():
                self._click_t.stop(); self.toggle_mini()
            else:
                self._click_t = QTimer(self); self._click_t.setSingleShot(True); self._click_t.timeout.connect(self.app.toggle_panel); self._click_t.start(180)
    def toggle_mini(self):
        self.mini = not self.mini; self.resize_for(); self.fun("hop"); self.app.say(self.app.line("mini_on" if self.mini else "mini_off"), brief=True)
    def menu(self, pos):
        m = QMenu(); m.setStyleSheet(qss(self.app.pack.palette()) + f"QMenu{{background:{self.app.pack.palette()['bg']};border:2px solid {self.app.pack.palette()['accent']};border-radius:10px;padding:4px}} QMenu::item{{padding:6px 18px;border-radius:6px}} QMenu::item:selected{{background:{self.app.pack.palette()['accent']};color:#001}}")
        m.addAction("💬 Панель", self.app.toggle_panel); m.addAction("🤗 Погладить", self.app.pet); m.addAction("💃 Танец", lambda: self.fun("dance", 6000))
        m.addAction("⚙ Настройки", self.app.open_settings); m.addSeparator(); m.addAction("✖ Выход", self.app.quit); m.exec(pos)


class Panel(Card):
    def __init__(self, app):
        super().__init__(app, 24); self.setFixedWidth(440)
        self.title = QLabel(); self.title.setStyleSheet("font-weight:bold;font-size:12px;letter-spacing:2px;")
        self.input = QLineEdit(); self.input.setPlaceholderText("Напиши команду или вопрос…"); self.input.returnPressed.connect(self.run)
        self.status = QLabel(""); self.grid = QGridLayout(); self.grid.setSpacing(8)
        lay = QVBoxLayout(self); lay.setContentsMargins(18, 14, 18, 16); lay.setSpacing(10)
        lay.addWidget(self.title); lay.addWidget(self.input); lay.addLayout(self.grid); lay.addWidget(self.status)
        items = [("▶ Выполнить", self.run, "primary"), ("👁 Что на экране?", lambda: self.go("Опиши, что сейчас на экране, и чем можешь помочь."), ""),
                 ("💃 Танец", lambda: (self.app.mascot.fun("dance", 6000), self.app.say("Танцуем! ♪", brief=True)), ""), ("🎭 Анимации", self.app.demo, ""),
                 ("🤗 Погладить", self.app.pet, ""), ("🌙 Спать", self.app.sleep, ""), ("⚙ Настройки", self.app.open_settings, ""), ("⏹ Стоп", self.app.stop, "danger")]
        self.btns = []
        for i, (t, f, kind) in enumerate(items):
            b = FxButton(t, self.app.pack.palette, primary=(kind == "primary"), accent=("#FF5470" if kind == "danger" else None)); b.clicked.connect(f)
            self.grid.addWidget(b, i // 2, i % 2); self.btns.append(b)
    def refresh(self):
        pal = self.app.pack.palette(); self.setStyleSheet(qss(pal))
        self.title.setText(f"{self.app.pack.title.upper()}  •  {provider(self.app.cfg.pid)['title']}"); self.title.setStyleSheet(f"color:{pal['accent']};font-weight:bold;font-size:12px;letter-spacing:2px;")
        self.status.setStyleSheet(f"color:{pal['dim']};font-size:11px;"); self.status.setText(f"Модель: {self.app.cfg.model or '—'}")
    def run(self):
        t = self.input.text().strip()
        if t: self.input.clear(); self.go(t)
    def go(self, goal):
        self.hide(); self.app.run_goal(goal)
    def open_near(self):
        self.refresh(); self.adjustSize(); m = self.app.mascot; sc = QGuiApplication.primaryScreen().availableGeometry()
        x = max(sc.left() + 6, min(m.x() + m.width() // 2 - self.width() // 2, sc.right() - self.width() - 6)); y = m.y() - self.height() - 4
        if y < sc.top() + 6: y = min(m.y() + m.height(), sc.bottom() - self.height() - 6)
        self.move(x, y); self.show(); self.raise_(); self.activateWindow(); self.input.setFocus()
        for i, b in enumerate(self.btns): b.appear(min(i * 40, 480))


AI_PROMPT = """Создай файл модели для десктопного маскота: один валидный JSON, без пояснений и markdown.
Персонаж: <ОПИШИ ПЕРСОНАЖА>. Пиксель-арт 24x24 на кадр.
{"format":"miku-model","version":1,"name":"Имя","scale":8,
 "palette":{"1":"#000000","2":"#FFB74D","3":"#FFFFFF"},
 "frames":{"idle":["...","..."],"idle2":[...],"blink":[...],"talk1":[...],"talk2":[...],"walk1":[...],"walk2":[...],"happy":[...],"think1":[...],"sleep":[...],"surprised":[...],"sad":[...]},
 "animations":{"idle":{"loop":true,"frames":[["idle",450],["idle2",350]],"motion":{"bobY":1.2,"bobHz":0.5}},
               "walk":{"loop":true,"frames":[["walk1",130],["walk2",130]],"motion":{"bobY":2,"bobHz":4,"rotate":3,"rotateHz":2}}},
 "theme":{"accent":"#RRGGBB","accent2":"#RRGGBB"},          // необязательно: цвета интерфейса
 "personality":"Характер персонажа одной-двумя фразами",     // необязательно
 "lines":{"greet_day":["реплика 1","реплика 2"],"pet":["..."]} // необязательно: свои реплики ({n} — имя)
}
'.' — прозрачный пиксель. Все кадры одного размера (до 64x64). Обязателен кадр idle. Имена анимаций: idle, blink, talk, walk, run, think, happy, hop, cheer, laugh, wave, dance, dance_fast, surprised, held, sleep, yawn, love, pet, shy, wink, sparkle, sad, angry, look, land, spin, nod, shake, panic, bounce, proud, sigh, excited, bow, dizzy. Нарисуй минимум 10 кадров."""


class Settings(QDialog):
    def __init__(self, app):
        super().__init__(None, Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowTitleHint | Qt.WindowType.WindowCloseButtonHint)
        self.app, self.cfg = app, app.cfg; self.setWindowTitle("Настройки"); self.setMinimumWidth(560); self.setStyleSheet(qss(app.pack.palette()))
        tabs = QTabWidget(); lay = QVBoxLayout(self); lay.addWidget(tabs)
        # --- API ---
        w = QWidget(); f = QFormLayout(w); tabs.addTab(w, "🔌 Нейросеть")
        self.prov = QComboBox(); [self.prov.addItem(p["title"], p["id"]) for p in PROVIDERS]
        self.cur = self.cfg.pid; self.prov.setCurrentIndex(max(0, [p["id"] for p in PROVIDERS].index(self.cur)))
        self.url = QLineEdit(); self.key = QLineEdit(); self.key.setEchoMode(QLineEdit.EchoMode.Password)
        self.show_key = QCheckBox("показать ключ"); self.show_key.toggled.connect(lambda v: self.key.setEchoMode(QLineEdit.EchoMode.Normal if v else QLineEdit.EchoMode.Password))
        self.model = QComboBox(); self.model.setEditable(True); self.kind = QComboBox()
        for k, t in (("openai", "OpenAI-совместимый"), ("anthropic", "Anthropic-совместимый"), ("gemini", "Gemini-совместимый")): self.kind.addItem(t, k)
        self.kind.setCurrentIndex(self.kind.findData(self.cfg["custom_kind"]))
        pal = app.pack.palette; self.load_models = FxButton("🔄 Список моделей с сервера", pal, compact=True); self.test = FxButton("✅ Проверить подключение", pal, compact=True); self.res = QLabel("")
        self.res.setWordWrap(True)
        self.profs = QComboBox(); self.pname = QLineEdit(); self.pname.setPlaceholderText("имя профиля, напр. «Рабочий Gemini»")
        pr = QHBoxLayout()
        for t, fn in (("✨ Применить", self._p_apply), ("💾 Сохранить как профиль", self._p_save), ("🗑 Удалить", self._p_del)):
            b = FxButton(t, pal, compact=True); b.clicked.connect(fn); pr.addWidget(b)
        f.addRow("Мои профили (ключ+модель)", self.profs); f.addRow("", self.pname); f.addRow(pr); self._p_refresh()
        f.addRow("Провайдер", self.prov); f.addRow("URL (пусто = стандартный)", self.url); f.addRow("API-ключ", self.key); f.addRow("", self.show_key)
        f.addRow("Модель (можно любую)", self.model); f.addRow("", self.load_models); f.addRow("Тип API (свой)", self.kind); f.addRow("", self.test); f.addRow("", self.res)
        self._load(); self.prov.currentIndexChanged.connect(self._switch); self.load_models.clicked.connect(self._fetch); self.test.clicked.connect(self._ping)
        # --- характер ---
        w = QWidget(); v = QVBoxLayout(w); tabs.addTab(w, "🎭 Характер")
        self.pers = QPlainTextEdit(self.cfg["personality"]); self.notes = QPlainTextEdit(self.cfg["notes"]); self.notes.setPlaceholderText("Что Мику знает о тебе (она дополняет сама)")
        row = QHBoxLayout()
        for n, t in (("Весёлая", "Весёлая и энергичная помощница. Отвечает коротко, тепло, с юмором и эмодзи."), ("Деловая", "Спокойная и внимательная помощница. Говорит чётко и по делу."),
                     ("Нежная", "Нежная и заботливая подруга. Поддерживает, напоминает отдыхать."), ("Саркастичная", "Саркастичная, но добрая: шутит с иронией, но всегда помогает.")):
            b = QPushButton(n); b.clicked.connect(lambda _=0, t=t: self.pers.setPlainText(t)); row.addWidget(b)
        clr = QPushButton("🗑 Очистить историю диалога"); clr.clicked.connect(lambda: (self.cfg.__setitem__("history", []), self.res.setText("История очищена")))
        v.addWidget(QLabel("Характер")); v.addLayout(row); v.addWidget(self.pers); v.addWidget(QLabel("Долгая память")); v.addWidget(self.notes); v.addWidget(clr)
        # --- поведение ---
        w = QWidget(); f = QFormLayout(w); tabs.addTab(w, "⚙ Поведение")
        self.safe = QCheckBox("Безопасный режим: подтверждать ввод текста, клавиши, ссылки"); self.safe.setChecked(self.cfg["safe_mode"])
        self.ask = QCheckBox("Сначала спрашивать, а не делать без просьбы"); self.ask.setChecked(self.cfg["ask_first"])
        self.walk = QCheckBox("Маскот гуляет по экрану"); self.walk.setChecked(self.cfg["walk"])
        self.top = QCheckBox("Поверх всех окон (нужен перезапуск)"); self.top.setChecked(self.cfg["always_on_top"])
        self.rad = QCheckBox("Круговое меню вместо кнопок (нужен перезапуск)"); self.rad.setChecked(self.cfg["radial"])
        from PySide6.QtWidgets import QHBoxLayout, QPushButton
        self.hk = QLineEdit(self.cfg["hotkey"]); self.hk_btn = QPushButton("Записать"); self.hk_btn.clicked.connect(self._rec_hotkey)
        hk_row = QWidget(); hl = QHBoxLayout(hk_row); hl.setContentsMargins(0, 0, 0, 0); hl.addWidget(self.hk, 1); hl.addWidget(self.hk_btn)
        self.steps = QSpinBox(); self.steps.setRange(1, 40); self.steps.setValue(self.cfg["max_steps"])
        self.ctx = QSpinBox(); self.ctx.setRange(6, 120); self.ctx.setValue(self.cfg["context_turns"])
        self.typ = QSpinBox(); self.typ.setRange(8, 80); self.typ.setValue(self.cfg["type_ms"])
        self.chat = QComboBox(); self.chat.addItems(["Молчит", "Изредка", "Часто"]); self.chat.setCurrentIndex(self.cfg["chatter"])
        for x in (self.safe, self.ask, self.walk, self.top, self.rad): f.addRow(x)
        f.addRow("Быстрый вызов (глобально)", hk_row); f.addRow("Макс. шагов за задачу", self.steps); f.addRow("Память диалога (реплик)", self.ctx); f.addRow("Скорость печати, мс/буква", self.typ); f.addRow("Болтливость", self.chat)
        # --- модель ---
        w = QWidget(); v = QVBoxLayout(w); tabs.addTab(w, "🎨 Моя модель")
        self.mlab = QLabel(); v.addWidget(self.mlab)
        for t, fn in (("📥 Загрузить модель (.json)", self._load_model), ("📋 Скопировать промпт для ИИ", self._copy_prompt), ("💾 Сохранить шаблон", self._save_tpl), ("♻ Вернуть стандартную Мику", self._reset_model)):
            b = FxButton(t, pal); b.clicked.connect(fn); v.addWidget(b)
        v.addStretch(); self._mstatus()
        ok = FxButton("💾 Сохранить", pal, primary=True); ok.clicked.connect(self.save); lay.addWidget(ok)

    def _mstatus(self): self.mlab.setText(f"Сейчас: «{self.app.pack.name}»" if self.app.pack.custom else "Сейчас: стандартная Мику")
    def _store(self):
        c, pid = self.cfg, self.cur
        c["keys"][pid] = self.key.text().strip(); c["urls"][pid] = self.url.text().strip(); c["models"][pid] = self.model.currentText().strip(); c["custom_kind"] = self.kind.currentData()
    def _load(self):
        pid = self.prov.currentData(); self.cur = pid; self.cfg["provider"] = pid; p = provider(pid)
        self.key.setText(self.cfg["keys"].get(pid, "")); self.url.setText(self.cfg["urls"].get(pid, "")); self.url.setPlaceholderText(p["url"] or "https://…/v1/chat/completions")
        self.model.clear(); self.model.addItem(self.cfg["models"].get(pid) or p["model"]); self.model.setCurrentIndex(0)
        self.kind.setEnabled(pid == "custom")
    def _switch(self): self._store(); self._load()
    # --- профили ключей (как в Android v7) ---
    def _p_refresh(self):
        self.profs.clear()
        for p in self.cfg["profiles"]: self.profs.addItem(f"{p['name']}  —  {provider(p['provider'])['title']} · {p['model'] or 'модель по умолч.'}", p["name"])
    def _p_save(self):
        self._store(); pid = self.cur; p = provider(pid)
        name = self.pname.text().strip() or f"{p['title']} · {self.model.currentText().strip() or p['model']}"
        item = dict(name=name, provider=pid, key=self.key.text().strip(), url=self.url.text().strip(), model=self.model.currentText().strip(), kind=self.kind.currentData())
        self.cfg["profiles"] = [x for x in self.cfg["profiles"] if x["name"] != name] + [item]
        self.pname.clear(); self._p_refresh(); self.res.setText(f"✅ Профиль «{name}» сохранён")
    def _p_apply(self):
        name = self.profs.currentData(); pr = next((x for x in self.cfg["profiles"] if x["name"] == name), None)
        if not pr: return
        self._store(); pid = pr["provider"]; c = self.cfg
        c["keys"][pid], c["urls"][pid], c["models"][pid] = pr["key"], pr["url"], pr["model"]
        if pid == "custom": c["custom_kind"] = pr.get("kind", "openai"); self.kind.setCurrentIndex(self.kind.findData(c["custom_kind"]))
        self.prov.blockSignals(True); self.prov.setCurrentIndex([x["id"] for x in PROVIDERS].index(pid)); self.prov.blockSignals(False)
        self._load(); self.res.setText(f"✅ Применён профиль «{name}»")
    def _p_del(self):
        name = self.profs.currentData()
        self.cfg["profiles"] = [x for x in self.cfg["profiles"] if x["name"] != name]; self._p_refresh()
    def _async(self, work, done):
        def run():
            try: r = work(); err = None
            except Exception as e: r, err = None, str(e)
            self.app.gui.call(lambda: done(r, err))
        threading.Thread(target=run, daemon=True).start()
    def _fetch(self):
        self._store(); self.res.setText("Загружаю список…")
        def done(r, err):
            if err: self.res.setText("⚠ " + err); return
            cur = self.model.currentText(); self.model.clear(); self.model.addItems(r); self.model.setEditText(cur); self.res.setText(f"✅ Моделей: {len(r)}. Выбери из списка или впиши свою.")
        self._async(lambda: core.fetch_models(self.cfg), done)
    def _ping(self):
        self._store(); self.res.setText("Проверяю…")
        self._async(lambda: core.ping(self.cfg), lambda r, err: self.res.setText("✅ Всё работает!" if r is None and not err else "⚠ " + (r or err)))
    def _load_model(self):
        fn, _ = QFileDialog.getOpenFileName(self, "Модель персонажа", "", "JSON (*.json);;Все файлы (*)")
        if not fn: return
        err = self.app.pack.install(open(fn, encoding="utf-8").read())
        if err: QMessageBox.warning(self, "Не удалось загрузить модель", err + "\n\nСкопируй промпт для ИИ — он выдаст файл правильного формата."); return
        self._mstatus(); self.app.pack_changed(True)
    def _reset_model(self): self.app.pack.reset(); self._mstatus(); self.app.pack_changed(False)
    def _copy_prompt(self): QGuiApplication.clipboard().setText(AI_PROMPT); self.res.setText("Промпт скопирован — вставь в чат с ИИ")
    def _save_tpl(self):
        fn, _ = QFileDialog.getSaveFileName(self, "Шаблон", "my_miku_model.json", "JSON (*.json)")
        if fn: open(fn, "w", encoding="utf-8").write(open(core.asset("sample_model.json"), encoding="utf-8").read())
    def _rec_hotkey(self):
        from .hotkey import Recorder
        self.hk_btn.setText("Нажми сочетание… (Esc — отмена)"); self.hk_btn.setEnabled(False)
        try: self._rec = Recorder(lambda s: self.app.gui.call(lambda: self._hk_done(s))); self._rec.start()
        except Exception: self._hk_done(None)

    def _hk_done(self, s):
        self.hk_btn.setText("Записать"); self.hk_btn.setEnabled(True)
        if s: self.hk.setText(s)

    def save(self):
        self._store(); c = self.cfg
        from .hotkey import valid
        hk = self.hk.text().strip()
        if hk and hk != c["hotkey"]:
            if valid(hk): c["hotkey"] = hk
            else: QMessageBox.warning(self, "Горячая клавиша", "Неверное сочетание — оставляю прежнее. Пример: <ctrl>+<alt>+m")
        c["personality"] = self.pers.toPlainText().strip() or DEFAULT_PERSONALITY; c["notes"] = self.notes.toPlainText().strip()
        c["safe_mode"], c["ask_first"], c["walk"], c["always_on_top"], c["radial"] = self.safe.isChecked(), self.ask.isChecked(), self.walk.isChecked(), self.top.isChecked(), self.rad.isChecked()
        c["max_steps"], c["context_turns"], c["type_ms"], c["chatter"] = self.steps.value(), self.ctx.value(), self.typ.value(), self.chat.currentIndex()
        c.save(); self.accept(); self.app._hotkey(); self.app.say(self.app.line("saved"), brief=True); self.app.panel.refresh()


class MikuApp(QObject):
    def __init__(self):
        super().__init__(); self.cfg = Config(); self.pack = Pack(); self.gui = GuiCall()
        self.mascot = Mascot(self); self.bubble = Bubble(self); self.panel = RadialMenu(self) if self.cfg["radial"] else Panel(self); self.runner = Runner(self.cfg, self.pack, self.gui, self)
        self._hidden = {}; self.settings = None; self.next_chat = time.monotonic() + 120
        self.mascot.show(); self.mascot.anim.react("surprised", lambda: self.mascot.anim.react("wave"))
        QTimer.singleShot(900, lambda: self.say(self.line(self.greet_key()), brief=True))
        if not self.cfg.key and not provider(self.cfg.pid).get("nokey"): QTimer.singleShot(5200, lambda: self.say(self.line("key_missing")))
        self.chat_t = QTimer(self); self.chat_t.timeout.connect(self.chatter); self.chat_t.start(15000)
        self.tray = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = QSystemTrayIcon(QIcon(self.pack.pixmap("idle")), self); m = QMenu()
            m.addAction("Показать / спрятать", lambda: self.mascot.setVisible(not self.mascot.isVisible())); m.addAction("Панель", self.toggle_panel)
            m.addAction("Настройки", self.open_settings); m.addSeparator(); m.addAction("Выход", self.quit); self.tray.setContextMenu(m); self.tray.setToolTip(self.pack.title); self.tray.activated.connect(lambda r: self.toggle_panel() if r == QSystemTrayIcon.ActivationReason.Trigger else None); self.tray.show()

        self._hotkey()

    def _hotkey(self):
        """Ctrl+Alt+M — вызвать панель из любого окна (аналог быстрого вызова/плитки на Android). Нужен pynput."""
        try:
            if getattr(self, "_hk", None): self._hk.stop()
        except Exception: pass
        try:
            from pynput import keyboard
            self._hk = keyboard.GlobalHotKeys({self.cfg["hotkey"]: lambda: self.gui.call(self.toggle_panel, 5)}); self._hk.daemon = True; self._hk.start()
        except Exception:
            self._hk = None

    # --- сервисные вызовы для агента ---
    def line(self, key): return self.pack.pick_line(key, LINES.get(key, []))
    def greet_key(self):
        h = time.localtime().tm_hour
        return "greet_morning" if 5 <= h < 11 else "greet_day" if 11 <= h < 18 else "greet_evening" if 18 <= h < 23 else "greet_night"
    def say(self, text, emotion="", sticky=False, brief=False):
        if not text: return
        self.bubble.show_text(text, sticky and not brief)
        a = EMOTION_ANIM.get((emotion or "").lower())
        if a: self.mascot.fun(a)
    def set_state(self, st):
        self.mascot.thinking = (st == "think")
        if st == "idle" and self.bubble.isVisible() and self.bubble.sticky:
            self.bubble.sticky = False; self.bubble.hide_t.start(4000)
    def hide_all(self):
        self._hidden = {w: w.isVisible() for w in (self.mascot, self.bubble, self.panel)}
        for w in self._hidden: w.hide()
    def show_all(self):
        for w, v in self._hidden.items():
            if v: w.show()
    def ask_text(self, q):
        d = QInputDialog(); d.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint); d.setStyleSheet(qss(self.pack.palette()))
        d.setWindowTitle(self.pack.title); d.setLabelText(q); return d.textValue() if d.exec() else ""
    def confirm(self, desc):
        m = QMessageBox(); m.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint); m.setStyleSheet(qss(self.pack.palette())); m.setWindowTitle("Подтверди действие")
        m.setText(f"Безопасный режим. Подтвердить?\n{desc}"); m.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        return m.exec() == QMessageBox.StandardButton.Yes

    # --- действия ---
    def run_goal(self, goal):
        if not self.cfg.key and not provider(self.cfg.pid).get("nokey"): self.say(self.line("key_missing")); self.mascot.fun("sad"); return
        if self.runner.busy: return
        self.say(self.line("think"), sticky=True); self.runner.start(goal)
    def stop(self):
        self.runner.stop(); self.say(self.line("stopped"), brief=True); self.mascot.thinking = False
    def toggle_panel(self):
        if self.runner.busy: self.stop(); return
        if self.panel.isVisible(): self.panel.hide()
        else:
            from . import mac; mac.activate()
            self.panel.open_near()
    def pet(self): self.mascot.fun("pet"); self.say(self.line("pet"), brief=True)
    def sleep(self): self.panel.hide(); self.mascot.sleeping = True; self.mascot.walking = False
    def demo(self):
        self.panel.hide(); ids = ["walk", "run", "happy", "hop", "cheer", "laugh", "wave", "dance", "surprised", "love", "shy", "wink", "sparkle", "sad", "angry", "yawn", "spin", "nod", "shake", "bounce", "excited", "bow", "dizzy"]
        def nxt(i):
            if i >= len(ids): return
            self.mascot.fun(ids[i], 2200); self.bubble.show_text(ids[i], False); QTimer.singleShot(2300, lambda: nxt(i + 1))
        nxt(0)
    def chatter(self):
        lvl = self.cfg["chatter"]; now = time.monotonic(); m = self.mascot
        if not lvl or now < self.next_chat or m.sleeping or m.thinking or self.bubble.isVisible() or self.panel.isVisible() or self.runner.busy: return
        self.next_chat = now + (random.uniform(240, 480) if lvl == 1 else random.uniform(70, 180))
        self.say(self.line("chatter_night" if time.localtime().tm_hour < 5 else "chatter"), brief=True)
    def open_settings(self):
        self.panel.hide(); self.settings = Settings(self); self.settings.show()
    def pack_changed(self, loaded):
        self.mascot.anim.play("idle", True); self.panel.refresh()
        if self.tray: self.tray.setIcon(QIcon(self.pack.pixmap("idle"))); self.tray.setToolTip(self.pack.title)
        if self.settings: self.settings.setStyleSheet(qss(self.pack.palette()))
        self.mascot.fun("spin" if loaded else "wave"); self.say(self.line("model_loaded" if loaded else "model_reset"), brief=True)
    def quit(self):
        self.cfg.save(); self.runner.stop(); QApplication.quit()
