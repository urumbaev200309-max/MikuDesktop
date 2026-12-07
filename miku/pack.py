"""Модель персонажа (miku-model JSON), анимации и цветовая гамма по модели."""
import base64, colorsys, json, math, os, random
from PySide6.QtGui import QImage, QPixmap, QColor, QPainter
from PySide6.QtCore import Qt
from .core import asset, data_dir

TAU = 2 * math.pi


class Tf:
    __slots__ = ("dx", "dy", "rot", "sx", "sy")
    def __init__(self): self.reset()
    def reset(self): self.dx = self.dy = self.rot = 0.0; self.sx = self.sy = 1.0


class Anim:
    def __init__(self, id, frames, loop=True, speed=1.0, motion=None):
        self.id, self.frames, self.loop, self.speed = id, frames, loop, speed
        self.motion = motion or (lambda t, o: None)
        self.total = sum(ms for _, ms in frames) / 1000.0


def s(t, hz, ph=0.0): return math.sin(TAU * hz * t + ph)


def _builtin():
    A = {}
    def reg(id, frames, loop=True, motion=None):
        A[id] = Anim(id, frames, loop, 1.0, motion)
    def seti(o, **k):
        for a, b in k.items(): setattr(o, a, b)
    reg("idle", [("idle", 420), ("idle2", 320), ("idle", 420), ("idle3", 320)], True,
        lambda t, o: seti(o, dy=s(t, .5) * -1.2, sy=1 + s(t, .5) * .012, sx=1 - s(t, .5) * .008))
    reg("blink", [("blink", 110)], False)
    reg("look", [("look_l", 500), ("idle", 250), ("look_r", 500), ("idle", 250)], False, lambda t, o: seti(o, dy=s(t, .5) * -1))
    reg("talk", [("talk1", 110), ("talk3", 130), ("idle", 90), ("talk2", 120), ("talk1", 100), ("idle", 120)], True,
        lambda t, o: seti(o, dy=abs(s(t, 3.2)) * -2, rot=s(t, 1.1) * 1.5))
    reg("walk", [("walk1", 120), ("walk2", 100), ("walk3", 120), ("walk4", 100)], True,
        lambda t, o: seti(o, dy=-abs(s(t, 4.2)) * 3, rot=s(t, 2.1) * 3))
    reg("run", [("walk1", 70), ("walk2", 60), ("walk3", 70), ("walk4", 60)], True,
        lambda t, o: seti(o, dy=-abs(s(t, 7)) * 4, rot=6, sx=1.04, sy=.97))
    reg("think", [("think1", 450), ("think2", 450), ("think3", 600), ("idle", 250)], True,
        lambda t, o: seti(o, rot=s(t, .4) * 3, dy=s(t, .8) * -1))
    reg("happy", [("happy", 220), ("happy2", 200), ("happy", 220), ("laugh2", 200)], True,
        lambda t, o: seti(o, dy=-abs(s(t, 2.2)) * 9, sy=1 + .05 * s(t, 4.4, 1.5), sx=1 - .03 * s(t, 4.4, 1.5)))
    def hop(t, o):
        p = min(max(t / .54, 0), 1); o.dy = -math.sin(p * math.pi) * 12
        o.sy = .88 if p < .12 else .92 if p > .88 else 1.08; o.sx = 2 - o.sy
    reg("hop", [("happy2", 260), ("happy", 160), ("idle", 120)], False, hop)
    reg("cheer", [("cheer1", 200), ("cheer2", 200)], True, lambda t, o: seti(o, dy=-abs(s(t, 2.5)) * 8, rot=s(t, 1.25) * 4))
    reg("laugh", [("laugh1", 130), ("laugh2", 130)], True, lambda t, o: seti(o, dy=s(t, 4) * -3, rot=s(t, 6) * 2))
    reg("wave", [("wave1", 170), ("wave2", 170), ("wave3", 170), ("wave2", 170), ("wave1", 170), ("wave2", 170), ("wave3", 170), ("idle", 200)],
        False, lambda t, o: seti(o, rot=s(t, 1.2) * 2))
    reg("dance", [("dance1", 240), ("dance2", 200), ("dance3", 240), ("dance4", 220)], True,
        lambda t, o: seti(o, dy=-abs(s(t, 2)) * 6, rot=s(t, 1) * 7, dx=s(t, 1) * 3, sy=1 + .04 * s(t, 4), sx=1 - .03 * s(t, 4)))
    reg("dance_fast", [("dance1", 120), ("dance4", 110), ("dance3", 120), ("dance2", 110), ("dance4", 110)], True,
        lambda t, o: seti(o, dy=-abs(s(t, 4)) * 8, rot=s(t, 2) * 9, dx=s(t, 2) * 4))
    def surpr(t, o):
        p = min(max(t / .25, 0), 1); seti(o, dy=-math.sin(p * math.pi) * 8, sy=1.1 - .1 * p, sx=.92 + .08 * p)
    reg("surprised", [("surprised", 200), ("surprised2", 400)], False, surpr)
    reg("held", [("held", 300), ("surprised2", 300)], True, lambda t, o: seti(o, sy=1.05, sx=.96, rot=s(t, 2) * 4))
    reg("sleep", [("sleep", 900), ("sleep2", 900), ("sleep3", 900), ("sleep2", 900)], True,
        lambda t, o: seti(o, dy=s(t, .28) * -.8, sy=1 + .02 * s(t, .28), rot=-3))
    def yawn(t, o):
        p = min(max(t / 1.5, 0), 1); seti(o, sy=1 + .05 * math.sin(p * math.pi), dy=-2 * math.sin(p * math.pi))
    reg("yawn", [("idle", 250), ("yawn", 1400), ("blink", 250), ("idle", 200)], False, yawn)
    reg("love", [("love1", 380), ("love2", 380)], True,
        lambda t, o: seti(o, dy=s(t, 1.3) * -3, rot=s(t, .65) * 4, sx=1 + .03 * s(t, 2.6), sy=1 + .03 * s(t, 2.6)))
    reg("pet", [("love1", 260), ("love2", 260), ("love1", 260), ("happy", 200)], False, lambda t, o: seti(o, dy=-abs(s(t, 1.7)) * 5, rot=s(t, 2) * 5))
    reg("shy", [("shy", 600), ("idle", 200), ("shy", 600)], False, lambda t, o: seti(o, rot=s(t, 1.2) * 3, dx=s(t, 1.2) * 1.5))
    reg("wink", [("wink", 650), ("idle", 150)], False, lambda t, o: seti(o, rot=2))
    reg("sparkle", [("sparkle", 280), ("happy", 200), ("sparkle", 280), ("happy2", 200)], True, lambda t, o: seti(o, dy=-abs(s(t, 1.6)) * 5, rot=s(t, .8) * 3))
    reg("sad", [("sad", 700), ("sad2", 700)], True, lambda t, o: seti(o, dy=2 + s(t, .5) * -.8, sy=.97, rot=s(t, .3) * 1.5))
    reg("angry", [("angry", 150), ("idle", 90)], True, lambda t, o: seti(o, dx=s(t, 9) * 2, sy=1 + .03 * s(t, 4.5)))
    def land(t, o):
        p = min(max(t / .28, 0), 1); o.sy = .84 + .16 * p * p; o.sx = 2 - o.sy
    reg("land", [("surprised2", 120), ("idle", 160)], False, land)
    # новые
    reg("spin", [("happy2", 300), ("happy", 300)], False, lambda t, o: seti(o, rot=min(t / .6, 1) * 360, dy=-math.sin(min(t / .6, 1) * math.pi) * 10))
    reg("nod", [("idle", 200), ("happy", 200)], False, lambda t, o: seti(o, rot=s(t, 2.5) * 5, dy=abs(s(t, 2.5)) * 2))
    reg("shake", [("sad", 200), ("idle", 200)], False, lambda t, o: seti(o, dx=s(t, 5) * 4, rot=s(t, 5) * 3))
    reg("panic", [("surprised", 90), ("surprised2", 90)], True, lambda t, o: seti(o, dx=s(t, 12) * 3, dy=-abs(s(t, 6)) * 4))
    reg("bounce", [("happy", 180), ("happy2", 180)], True, lambda t, o: seti(o, dy=-abs(s(t, 1.6)) * 14, sy=1 + .1 * s(t, 3.2, 1.2), sx=1 - .06 * s(t, 3.2, 1.2)))
    reg("proud", [("cheer1", 400), ("sparkle", 400)], False, lambda t, o: seti(o, sy=1.06, dy=-3, rot=s(t, .8) * 2))
    reg("sigh", [("sad", 600), ("sad2", 900)], False, lambda t, o: seti(o, sy=1 - .04 * math.sin(min(t / 1.5, 1) * math.pi), dy=2))
    reg("excited", [("cheer1", 110), ("cheer2", 110), ("happy2", 110)], True, lambda t, o: seti(o, dy=-abs(s(t, 3.5)) * 11, rot=s(t, 3.5) * 5))
    reg("bow", [("idle", 700)], False, lambda t, o: seti(o, rot=math.sin(min(t / .7, 1) * math.pi) * 22))
    reg("dizzy", [("surprised2", 300), ("held", 300)], True, lambda t, o: seti(o, rot=s(t, .9) * 14, dx=s(t, 1.8) * 4))
    return A


BUILTIN = _builtin()
EMOTION_ANIM = dict(happy="happy", love="love", laugh="laugh", surprised="surprised", sad="sad", shy="shy", wink="wink",
                    angry="angry", think="think", excited="excited", proud="proud", sigh="sigh", nod="nod", shake="shake", panic="panic")


class Pack:
    """Текущая модель: стандартная Мику или пользовательская из JSON."""
    def __init__(self):
        self.name = None; self.frames = {}; self.anims = {}; self.personality = None; self.lines = {}
        self.theme = {}; self.custom = False; self.version = 0
        self._default = {}
        self.load()

    @property
    def path(self): return os.path.join(data_dir(), "custom_model.json")

    def load(self):
        if os.path.exists(self.path):
            try:
                self._apply(self.parse(open(self.path, encoding="utf-8").read())); return
            except Exception:
                pass
        self.reset(False)

    def reset(self, delete=True):
        if delete and os.path.exists(self.path): os.remove(self.path)
        if not self._default:
            d = asset("sprites")
            for fn in os.listdir(d):
                if fn.startswith("miku_") and fn.endswith(".png"):
                    self._default[fn[5:-4]] = QPixmap(os.path.join(d, fn))
        self.name, self.frames, self.anims, self.personality, self.lines, self.theme, self.custom = \
            None, self._default, {}, None, {}, {}, False
        self.version += 1

    def install(self, text: str):
        """None — успех, иначе текст ошибки."""
        try:
            p = self.parse(text)
        except ValueError as e:
            return str(e)
        except Exception as e:
            return f"Не удалось прочитать файл: {str(e)[:80]}"
        with open(self.path, "w", encoding="utf-8") as f: f.write(text)
        self._apply(p); return None

    def _apply(self, p):
        self.name, self.frames, self.anims, self.personality, self.lines, self.theme = p
        self.custom = True; self.version += 1

    def parse(self, text):
        if len(text) > 8_000_000: raise ValueError("Файл слишком большой (максимум ~8 МБ).")
        try: root = json.loads(text)
        except Exception: raise ValueError("Это не JSON-файл.")
        if root.get("format") != "miku-model": raise ValueError('Нет поля "format": "miku-model".')
        fr = root.get("frames")
        if not isinstance(fr, dict): raise ValueError('Нет блока "frames".')
        if len(fr) > 150: raise ValueError("Слишком много кадров (максимум 150).")
        scale = min(max(int(root.get("scale", 8)), 1), 16)
        pal = {}
        for k, v in (root.get("palette") or {}).items():
            c = QColor(v)
            if len(k) != 1 or not c.isValid(): raise ValueError(f"Неверный цвет в палитре: {v}")
            pal[k] = c
        frames = {}
        for key, v in fr.items():
            if isinstance(v, dict) and "png" in v:
                img = QImage()
                if not img.loadFromData(base64.b64decode(v["png"].split("base64,")[-1])):
                    raise ValueError(f"Кадр «{key}»: не удалось прочитать PNG.")
                if img.width() > 1024 or img.height() > 1024: raise ValueError(f"Кадр «{key}» больше 1024 px.")
                frames[key] = QPixmap.fromImage(img)
            elif isinstance(v, list) and v:
                h, w = len(v), len(v[0])
                if h > 128 or w > 128: raise ValueError(f"Кадр «{key}»: максимум 128x128.")
                img = QImage(w, h, QImage.Format.Format_ARGB32); img.fill(0)
                for y, row in enumerate(v):
                    for x in range(w):
                        ch = row[x] if x < len(row) else "."
                        if ch in ". ": continue
                        if ch not in pal: raise ValueError(f"Кадр «{key}»: символа '{ch}' нет в палитре.")
                        img.setPixelColor(x, y, pal[ch])
                frames[key] = QPixmap.fromImage(img.scaled(w * scale, h * scale))
            else:
                raise ValueError(f"Кадр «{key}»: нужен массив строк или {{\"png\": \"...\"}}.")
        if "idle" not in frames: raise ValueError('Обязателен кадр "idle".')
        anims = {}
        for id, a in (root.get("animations") or {}).items():
            fl = [(str(e[0]), min(max(int(e[1]) if len(e) > 1 else 300, 30), 5000)) for e in a.get("frames", [])]
            if not fl: continue
            m = a.get("motion") or {}
            g = lambda k, d=0.0: float(m.get(k, d))
            bobY, bobHz, rot, rotHz, swayX, hp, hopHz, sq, tilt = g("bobY"), g("bobHz", .5), g("rotate"), g("rotateHz", .5), g("swayX"), g("hop"), g("hopHz", 1), g("squash"), g("tilt")
            def motion(t, o, bobY=bobY, bobHz=bobHz, rot=rot, rotHz=rotHz, swayX=swayX, hp=hp, hopHz=hopHz, sq=sq, tilt=tilt):
                o.dy = -bobY * s(t, bobHz) - hp * abs(math.sin(math.pi * hopHz * t))
                o.rot = rot * s(t, rotHz) + tilt; o.dx = swayX * s(t, rotHz)
                o.sy = 1 + sq * s(t, bobHz); o.sx = 1 - sq * s(t, bobHz)
            anims[id] = Anim(id, fl, bool(a.get("loop", True)), min(max(float(a.get("speed", 1)), .2), 4), motion)
        lines = {k: [str(x) for x in v] for k, v in (root.get("lines") or {}).items() if isinstance(v, list)}
        return (str(root.get("name") or "Моя модель")[:40], frames, anims, root.get("personality"), lines, root.get("theme") or {})

    def anim(self, id): return self.anims.get(id) or BUILTIN.get(id) or BUILTIN["idle"]
    def pixmap(self, name): return self.frames.get(name) or self.frames["idle"]
    @property
    def title(self): return self.name or "Мику"

    # ----- цвета -----
    def palette(self):
        key = self.version
        if getattr(self, "_pk", None) == key: return self._pal
        acc2 = None
        top = self._top_colors()
        acc = QColor(self.theme["accent"]) if self.theme.get("accent") else (top[0] if top else QColor("#00E5CC"))
        if self.theme.get("accent2"): acc2 = QColor(self.theme["accent2"])
        else:
            h = acc.hslHueF()
            for c in top[1:]:
                dh = abs(c.hslHueF() - h); dh = min(dh, 1 - dh)
                if dh > .1: acc2 = c; break
            if acc2 is None:
                a = colorsys.rgb_to_hsv(acc.redF(), acc.greenF(), acc.blueF())
                r = colorsys.hsv_to_rgb((a[0] + .45) % 1, .75, 1); acc2 = QColor.fromRgbF(*r)
        if not self.custom and not self.theme: acc, acc2 = QColor("#00E5CC"), QColor("#FF4D8D")
        def norm(c, smin=.5, v=.97):
            h, sat, _ = colorsys.rgb_to_hsv(c.redF(), c.greenF(), c.blueF())
            return QColor.fromRgbF(*colorsys.hsv_to_rgb(h, max(sat, smin), v))
        acc, acc2 = norm(acc), norm(acc2)
        h = colorsys.rgb_to_hsv(acc.redF(), acc.greenF(), acc.blueF())[0]
        def dark(v, sat=.6): return QColor.fromRgbF(*colorsys.hsv_to_rgb(h, sat, v))
        self._pal = dict(accent=acc.name(), accent2=acc2.name(), bg=dark(.11).name(), surface=dark(.18).name(), surface2=dark(.26).name(),
                         text="#F4FFFE", dim=dark(.8, .25).name())
        self._pk = key
        return self._pal

    def _top_colors(self, n=6):
        pm = self.pixmap("idle"); img = pm.toImage().convertToFormat(QImage.Format.Format_ARGB32)
        step = max(1, min(img.width(), img.height()) // 48); cnt = {}
        for y in range(0, img.height(), step):
            for x in range(0, img.width(), step):
                c = img.pixelColor(x, y)
                if c.alpha() < 200: continue
                if c.valueF() < .3 or c.saturationF() < .18: continue
                k = (c.red() & 0xF0, c.green() & 0xF0, c.blue() & 0xF0); cnt[k] = cnt.get(k, 0) + 1
        return [QColor(*k) for k, _ in sorted(cnt.items(), key=lambda kv: -kv[1])[:n]]

    def pick_line(self, key, default_list):
        own = self.lines.get(key)
        lst = own if own and (random.random() < .8 or not default_list) else default_list
        return random.choice(lst).replace("{n}", self.title) if lst else ""


class Animator:
    def __init__(self, pack: Pack):
        self.pack = pack; self.cur = "idle"; self.t0 = 0.0; self.now = 0.0
        self.over = None; self.over_end = None; self.over_t0 = 0.0
        self.tf = Tf(); self.tg = Tf(); self.tempo = 1.0; self.extra_rot = 0.0; self.frame = "idle"

    def play(self, id, force=False):
        if self.cur == id and not force: return
        self.cur = id; self.t0 = self.now; self.over = None

    def react(self, id, then=None):
        self.over = id; self.over_end = then; self.over_t0 = self.now

    @property
    def reacting(self): return self.over is not None

    @property
    def current(self): return self.over or self.cur

    def step(self, dt):
        self.now += dt
        a = self.pack.anim(self.over or self.cur)
        t0 = self.over_t0 if self.over else self.t0
        t = (self.now - t0) * a.speed * self.tempo
        tt = t
        if a.total > 0:
            if a.loop: tt = t % a.total
            elif t >= a.total:
                if self.over:
                    cb = self.over_end; self.over = None; self.over_end = None
                    if cb: cb()
                return
        acc, name = 0.0, a.frames[-1][0]
        for n, ms in a.frames:
            acc += ms / 1000.0
            if tt < acc: name = n; break
        self.frame = name
        self.tg.reset(); a.motion(t, self.tg); self.tg.rot += self.extra_rot
        k = 1 - math.exp(-dt * 18)
        for f in ("dx", "dy", "rot", "sx", "sy"):
            setattr(self.tf, f, getattr(self.tf, f) + (getattr(self.tg, f) - getattr(self.tf, f)) * k)
