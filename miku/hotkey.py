"""Запись и проверка глобальной горячей клавиши (pynput). Формат: <ctrl>+<alt>+m, на Mac удобно <ctrl>+<cmd>+m."""
import sys

ORDER = ["<ctrl>", "<alt>", "<shift>", "<cmd>"]
# коды клавиш macOS для букв/цифр (pynput отдаёт vk, а char с Option бывает «µ»)
MAC_VK = {0: "a", 1: "s", 2: "d", 3: "f", 4: "h", 5: "g", 6: "z", 7: "x", 8: "c", 9: "v", 11: "b", 12: "q", 13: "w", 14: "e", 15: "r", 16: "y", 17: "t",
          31: "o", 32: "u", 34: "i", 35: "p", 37: "l", 38: "j", 40: "k", 45: "n", 46: "m", 18: "1", 19: "2", 20: "3", 21: "4", 23: "5", 22: "6", 26: "7", 28: "8", 25: "9", 29: "0"}


def valid(s: str) -> bool:
    try:
        from pynput import keyboard
        keyboard.HotKey.parse(s); return bool(s.strip())
    except Exception:
        return False


class Recorder:
    """Слушает следующее сочетание. done(строка | None) вызывается из потока pynput."""
    def __init__(self, done): self.done = done; self.mods = []; self.l = None

    def _name(self, k, kb):
        if isinstance(k, kb.Key):
            return f"<{k.name}>" if k.name.startswith("f") and k.name[1:].isdigit() or k.name in ("space", "enter", "tab", "esc", "backspace", "delete", "home", "end", "up", "down", "left", "right") else None
        vk = getattr(k, "vk", None); ch = getattr(k, "char", None)
        if ch and ch.isascii() and ch.isalnum(): return ch.lower()
        if sys.platform == "darwin" and vk in MAC_VK: return MAC_VK[vk]
        if vk is not None:
            if 48 <= vk <= 57 or 97 <= vk <= 122: return chr(vk)
            if 65 <= vk <= 90: return chr(vk).lower()
        return None

    def start(self):
        from pynput import keyboard as kb
        M = {}
        for n, tag in (("ctrl", "<ctrl>"), ("alt", "<alt>"), ("shift", "<shift>"), ("cmd", "<cmd>")):
            for suf in ("", "_l", "_r"):
                key = getattr(kb.Key, n + suf, None)
                if key is not None: M[key] = tag
        if hasattr(kb.Key, "alt_gr"): M[kb.Key.alt_gr] = "<alt>"

        def press(k):
            if k == kb.Key.esc: self.done(None); return False
            if k in M:
                if M[k] not in self.mods: self.mods.append(M[k])
                return
            n = self._name(k, kb)
            if not n: return
            if not self.mods and not n.startswith("<f"): return  # без модификатора допустимы только F-клавиши
            self.done("+".join(sorted(self.mods, key=ORDER.index) + [n])); return False
        self.l = kb.Listener(on_press=press); self.l.daemon = True; self.l.start()
