"""Тонкая прослойка для macOS: меню-бар вместо Dock, окна поверх всех Spaces/fullscreen, запрос разрешений.
Всё необязательно: если pyobjc не установлен, приложение работает, просто без этих улучшений."""
import os, sys
from PySide6.QtCore import QObject, QEvent, QTimer, Qt
from PySide6.QtWidgets import QWidget

IS_MAC = sys.platform == "darwin"


def setup_app():
    """Скрыть значок из Dock (приложение живёт в меню-баре). MIKU_DOCK=1 — оставить значок."""
    if not IS_MAC or os.environ.get("MIKU_DOCK"): return
    try:
        from AppKit import NSApp, NSApplicationActivationPolicyAccessory
        NSApp.setActivationPolicy_(NSApplicationActivationPolicyAccessory)
    except Exception: pass


def activate():
    """Сделать приложение активным (нужно, чтобы поле ввода получало клавиатуру после вызова горячей клавишей)."""
    if not IS_MAC: return
    try:
        from AppKit import NSApp
        NSApp.activateIgnoringOtherApps_(True)
    except Exception: pass


def float_window(w: QWidget):
    """Окно видно на всех рабочих столах и поверх полноэкранных приложений."""
    try:
        import objc
        from AppKit import (NSStatusWindowLevel, NSWindowCollectionBehaviorCanJoinAllSpaces, NSWindowCollectionBehaviorFullScreenAuxiliary)
        win = objc.objc_object(c_void_p=int(w.winId())).window()
        if win is None: return
        win.setCollectionBehavior_(NSWindowCollectionBehaviorCanJoinAllSpaces | NSWindowCollectionBehaviorFullScreenAuxiliary)
        if w.windowFlags() & Qt.WindowType.WindowStaysOnTopHint: win.setLevel_(NSStatusWindowLevel)
    except Exception: pass


class _Fixer(QObject):
    def eventFilter(self, obj, ev):
        if isinstance(obj, QWidget) and obj.isWindow():
            t = ev.type()
            if t == QEvent.Type.Polish:
                a = getattr(Qt.WidgetAttribute, "WA_MacAlwaysShowToolWindow", None)  # Tool-окна не прячутся, когда приложение неактивно
                if a is not None: obj.setAttribute(a, True)
            elif t == QEvent.Type.Show and not obj.property("_mk_fl"):
                obj.setProperty("_mk_fl", True); QTimer.singleShot(0, lambda o=obj: float_window(o))
        return False


def install_fixer(app):
    if not IS_MAC: return
    app._mk_fixer = _Fixer(app); app.installEventFilter(app._mk_fixer)


def request_permissions():
    """Один раз вызывает системные запросы: Универсальный доступ (мышь/клавиатура) и Запись экрана (скриншоты)."""
    if not IS_MAC: return
    try:
        from .core import data_dir
        mark = os.path.join(data_dir(), ".perm_asked")
        if os.path.exists(mark): return
        open(mark, "w").write("1")
        from ApplicationServices import AXIsProcessTrustedWithOptions, kAXTrustedCheckOptionPrompt
        AXIsProcessTrustedWithOptions({kAXTrustedCheckOptionPrompt: True})
        from Quartz import CGRequestScreenCaptureAccess
        CGRequestScreenCaptureAccess()
    except Exception: pass
