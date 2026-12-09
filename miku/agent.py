"""Агент: скриншот → решение нейросети (JSON) → действие мышью/клавиатурой."""
import base64, json, os, platform, subprocess, sys, threading, time, webbrowser
from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtGui import QGuiApplication, QPainter, QColor, QPen, QFont
from .core import Config, call_model, Cancelled, reset_cancel, cancel_request

def _os_hint() -> str:
    s = f"{platform.system()} {platform.release()}"
    return s + " (macOS: вместо ctrl используй command; Spotlight — command+space; меню приложения — в верхней строке экрана)" if sys.platform == "darwin" else s


def _mkey(k) -> str:
    """Названия клавиш модели → pyautogui. На macOS ctrl/win/meta означают command, «control» — настоящий Control."""
    k = str(k).lower().strip()
    if sys.platform != "darwin": return k
    return {"ctrl": "command", "win": "command", "cmd": "command", "super": "command", "meta": "command", "control": "ctrl", "alt": "option"}.get(k, k)


RISKY = {"type", "key", "hotkey", "open_url", "run"}

PROMPT = """{persona}
Ты живёшь на рабочем столе компьютера ({os}) в виде пиксельного маскота и помогаешь пользователю. Можешь видеть экран и управлять мышью и клавиатурой.
Что ты знаешь о пользователе: "{notes}"
Диалог (старые сверху):
{history}
ЗАПРОС ПОЛЬЗОВАТЕЛЯ: "{goal}"
Уже выполненные шаги: {steps}
На скриншоте нарисована сетка: подписи — координаты 0..1000 (x слева направо, y сверху вниз). ВСЕ координаты в ответе — только в системе 0..1000.

Ответь ОДНИМ JSON-объектом без markdown:
{{"action":"...","x":0,"y":0,"x2":0,"y2":0,"text":"","keys":[],"amount":0,"reply":"живой ответ","emotion":"neutral","requires_confirm":false,"remember":""}}

action: click, double_click, right_click, move, drag (x,y → x2,y2), scroll (amount: + вниз, − вверх; в «щелчках»), type (text — вводит текст в сфокусированное поле), key (text — одна клавиша: enter, esc, tab, backspace…), hotkey (keys — например ["ctrl","l"]), open_url (text), open_app (text — название программы), wait (amount — мс), ask (вопрос пользователю в reply), done (задача выполнена / просто ответ).
Правила:
1. Клик — в ЦЕНТР нужного элемента. После каждого действия получишь новый скриншот и проверишь результат.
2. Не делай больше одного действия за шаг. Не повторяй провалившийся шаг больше раза.
3. Сообщения, покупки, удаление, оплата, отправка данных: requires_confirm=true.
4. Если пользователь просит что-то сделать на ПК (открыть, нажать, написать, прокрутить, найти), ОБЯЗАТЕЛЬНО выполни действие (open_app/open_url/click/type/hotkey/scroll), а не отказывайся текстом. action="done" используй только когда задача выполнена или это обычный разговор.
5. Не нажимай на себя (маскота) и на панель управления.
6. Новый устойчивый факт о пользователе (имя, привычки) — в "remember" одной фразой; пароли и номера карт не запоминай.
7. emotion: happy|love|laugh|surprised|sad|shy|wink|angry|think|excited|proud|neutral.
8. Отвечай на языке пользователя, коротко, тепло."""


def _extract(raw: str) -> dict:
    t = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    a, b = t.find("{"), t.rfind("}")
    return json.loads(t[a:b + 1] if a >= 0 and b > a else t)


class Runner:
    """Выполняет цель в фоновом потоке. Общение с окнами — через gui.call()."""
    def __init__(self, cfg: Config, pack, gui, ui):
        self.cfg, self.pack, self.gui, self.ui = cfg, pack, gui, ui
        self.cancel = threading.Event(); self.thread = None

    @property
    def busy(self): return bool(self.thread and self.thread.is_alive())

    def start(self, goal):
        if self.busy: return
        self.cancel.clear(); reset_cancel()
        self.thread = threading.Thread(target=self._run, args=(goal,), daemon=True); self.thread.start()

    def stop(self):
        self.cancel.set(); cancel_request()

    # ---------- экран ----------
    def _shot(self):
        self.gui.call(self.ui.hide_all); time.sleep(.3)
        def grab():
            pm = QGuiApplication.primaryScreen().grabWindow(0)
            self.ui.show_all()
            return pm
        pm = self.gui.call(grab)
        if pm is None or pm.isNull(): raise RuntimeError("Не удалось сделать скриншот (на Wayland запусти под X11/XWayland: QT_QPA_PLATFORM=xcb).")
        w = min(pm.width(), 1280)
        pm = pm.scaledToWidth(w) if pm.width() > w else pm
        p = QPainter(pm); p.setFont(QFont("Sans", max(8, w // 120)))
        for i in range(0, 1001, 100):
            x, y = int(pm.width() * i / 1000), int(pm.height() * i / 1000)
            p.setPen(QPen(QColor(255, 60, 140, 90), 1)); p.drawLine(x, 0, x, pm.height()); p.drawLine(0, y, pm.width(), y)
            p.setPen(QColor(255, 255, 0, 230)); p.drawText(min(x + 2, pm.width() - 30), 14, str(i)); p.drawText(2, min(y + 14, pm.height() - 2), str(i))
        p.end()
        buf = QBuffer(); buf.open(QIODevice.OpenModeFlag.WriteOnly); pm.save(buf, "JPEG", 72)
        return base64.b64encode(bytes(buf.data())).decode()

    # ---------- цикл ----------
    def _run(self, goal):
        cfg = self.cfg; ui = self.ui; steps = []; ui.set_state("think")
        try:
            cfg.remember("Пользователь", goal)
            for i in range(int(cfg["max_steps"])):
                if self.cancel.is_set(): break
                shot = self._shot()
                hist = "\n".join(f"{r}: {t}" for r, t in cfg["history"][-int(cfg["context_turns"]):-1]) or "(пусто)"
                pers = cfg["personality"]
                if pers.strip() == "" or pers == __import__("miku.core", fromlist=["x"]).DEFAULT_PERSONALITY:
                    pers = self.pack.personality or pers
                if self.pack.custom: pers = pers.replace("Хацунэ Мику", self.pack.title).replace("Мику", self.pack.title)
                prompt = PROMPT.format(persona=pers, os=_os_hint(), notes=cfg["notes"][-800:],
                                       history=hist, goal=goal, steps=json.dumps(steps[-10:], ensure_ascii=False) or "[]")
                raw = call_model(cfg, prompt, shot, True)
                try: st = _extract(raw)
                except Exception:
                    st = {"action": "done", "reply": raw.strip()[:400]}
                act = str(st.get("action", "done")).lower()
                if st.get("remember"): cfg.add_fact(st["remember"])
                reply = (st.get("reply") or "").strip()
                if reply: self.gui.call(lambda r=reply, e=st.get("emotion", ""): self.ui.say(r, emotion=e, sticky=act not in ("done", "ask")))
                if act == "done":
                    cfg.remember(self.pack.title, reply); break
                if act == "ask":
                    cfg.remember(self.pack.title, reply)
                    ans = self.gui.call(lambda: self.ui.ask_text(reply), 600)
                    if not ans: break
                    cfg.remember("Пользователь", ans); goal = f"{goal}\n(уточнение пользователя: {ans})"; steps.append({"ask": reply, "answer": ans}); continue
                if (st.get("requires_confirm") or (cfg["safe_mode"] and act in RISKY and cfg["ask_first"])):
                    desc = f"{act}: {st.get('text') or st.get('keys') or ''}".strip(": ")
                    if not self.gui.call(lambda d=desc: self.ui.confirm(d), 600): self.gui.call(lambda: self.ui.say(self.ui.line("cancel"))); break
                ok = self._exec(st, act)
                steps.append({"action": act, "x": st.get("x"), "y": st.get("y"), "text": st.get("text"), "executed": ok})
                time.sleep(.9)
            else:
                self.gui.call(lambda: self.ui.say(self.ui.line("steps_limit")))
        except Cancelled:
            pass
        except ConnectionError:
            self.gui.call(lambda: self.ui.say(self.ui.line("err_net"), emotion="sad"))
        except Exception as e:
            s = str(e)
            key = "err_key" if ("401" in s or "403" in s) else "err_model" if "404" in s else "err_busy" if ("429" in s or "503" in s) else "err_generic"
            self.gui.call(lambda k=key, s=s: self.ui.say(self.ui.line(k) + (f"\n({s[:90]})" if k == "err_generic" else ""), emotion="sad"))
        finally:
            self.cfg.save(); self.gui.call(lambda: self.ui.set_state("idle"))

    # ---------- действия ----------
    def _exec(self, st, act) -> bool:
        try:
            import pyautogui
        except Exception:
            if act in ("open_url",): webbrowser.open(st.get("text", "")); return True
            self.gui.call(lambda: self.ui.say("Для управления мышью нужен пакет pyautogui: pip install pyautogui")); return False
        pyautogui.FAILSAFE = True; pyautogui.PAUSE = .05
        W, H = pyautogui.size()
        px = lambda v: int(min(max(float(v or 0), 0), 1000) / 1000 * (W - 1)); py = lambda v: int(min(max(float(v or 0), 0), 1000) / 1000 * (H - 1))
        try:
            x, y = px(st.get("x")), py(st.get("y"))
            if act == "click": pyautogui.click(x, y, duration=.25)
            elif act == "double_click": pyautogui.doubleClick(x, y, duration=.25)
            elif act == "right_click": pyautogui.rightClick(x, y, duration=.25)
            elif act == "move": pyautogui.moveTo(x, y, duration=.3)
            elif act == "drag":
                pyautogui.moveTo(x, y, duration=.25); pyautogui.dragTo(px(st.get("x2")), py(st.get("y2")), duration=.6, button="left")
            elif act == "scroll": pyautogui.scroll(-int(st.get("amount") or 3) * (5 if sys.platform == "darwin" else 120))
            elif act == "type": self._paste(st.get("text", ""), pyautogui)
            elif act == "key": pyautogui.press(_mkey(st.get("text", "enter")))
            elif act == "hotkey": pyautogui.hotkey(*[_mkey(k) for k in st.get("keys", [])])
            elif act == "open_url": webbrowser.open(st.get("text", ""))
            elif act == "open_app": self._open_app(st.get("text", ""), pyautogui)
            elif act == "wait": time.sleep(min(int(st.get("amount") or 500), 5000) / 1000)
            else: return False
            return True
        except Exception as e:
            if "FailSafe" in type(e).__name__:
                self.stop(); self.gui.call(lambda: self.ui.say(self.ui.line("failsafe")))
            return False

    def _paste(self, text, pg):
        # кириллица и юникод через буфер обмена: pyautogui.write умеет только ASCII
        self.gui.call(lambda: QGuiApplication.clipboard().setText(text)); time.sleep(.1)
        pg.hotkey("command" if sys.platform == "darwin" else "ctrl", "v")

    def _open_app(self, name, pg):
        key = name.strip().lower()
        win_aliases = {
            "блокнот": "notepad", "notepad": "notepad",
            "калькулятор": "calc", "calculator": "calc", "calc": "calc",
            "проводник": "explorer", "файлы": "explorer", "explorer": "explorer",
            "браузер": "https://google.com", "хром": "chrome", "chrome": "chrome",
            "edge": "msedge", "firefox": "firefox", "диспетчер задач": "taskmgr",
            "командная строка": "cmd", "терминал": "cmd", "cmd": "cmd",
            "настройки": "ms-settings:", "панель управления": "control"
        }
        lin_aliases = {
            "блокнот": "gedit", "калькулятор": "gnome-calculator", "проводник": "xdg-open ~",
            "терминал": "x-terminal-emulator", "браузер": "xdg-open https://google.com",
            "хром": "google-chrome", "firefox": "firefox"
        }
        if sys.platform == "darwin":
            r = subprocess.run(["open", "-a", name], capture_output=True)
            if r.returncode == 0: return
            pg.hotkey("command", "space"); time.sleep(.6); self._paste(name, pg); time.sleep(.7); pg.press("enter"); return
        if sys.platform.startswith("win"):
            target = win_aliases.get(key)
            if target:
                if target.startswith("http") or target.endswith(":"):
                    webbrowser.open(target); return
                try:
                    subprocess.Popen(["cmd", "/c", "start", "", target], shell=False)
                    return
                except Exception:
                    pass
            pg.press("win"); time.sleep(.5); self._paste(name, pg); time.sleep(.7); pg.press("enter")
        else:
            target = lin_aliases.get(key, name.lower().replace(" ", "-"))
            if target.startswith("xdg-open "):
                subprocess.Popen(target.split(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); return
            try:
                subprocess.Popen([target], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pg.press("win"); time.sleep(.6); self._paste(name, pg); time.sleep(.7); pg.press("enter")
