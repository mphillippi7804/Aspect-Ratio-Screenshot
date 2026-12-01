"""
Main Application Entry Point

This module initializes the PyQt6 application and shows the main control window.
A pynput keyboard hook listens for PrintScreen (opens the overlay) and for the
user's "open main window" hotkey. If "Run in background" is off (the default),
closing the window exits the app; if it is on, the app stays in the system tray.
"""

import sys
import threading
from PyQt6.QtWidgets import (QApplication, QSystemTrayIcon, QMenu, QWidget, QVBoxLayout,
                             QHBoxLayout, QPushButton, QLabel, QFrame)
from PyQt6.QtGui import QIcon, QAction, QPixmap, QPainter, QColor, QDesktopServices
from PyQt6.QtCore import pyqtSignal, QObject, Qt, QRect, QTimer, QUrl

try:
    from pynput import keyboard
except Exception as e:  # pynput missing or no display/keyboard backend
    keyboard = None
    print(f"Global hotkeys disabled (pynput unavailable: {e})")

import config
import hotkeys
from overlay import Overlay
from settings import SettingsDialog


def generate_app_icon():
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setBrush(QColor(0, 120, 215))
    painter.drawRect(8, 16, 48, 32)
    painter.setPen(Qt.GlobalColor.white)
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "16:9")
    painter.end()
    return QIcon(pixmap)


class MainWindow(QWidget):
    """Small control window shown when the app starts."""

    def __init__(self, controller):
        super().__init__()
        self.controller = controller

        self.setWindowTitle("Aspect Ratio Screenshot")
        self.setWindowIcon(generate_app_icon())
        self.setFixedWidth(360)
        self.setStyleSheet("""
            QWidget { background-color: #202020; color: white; font-size: 13px; }
            QLabel#Title { font-size: 18px; font-weight: bold; }
            QLabel#Hint { color: #aaaaaa; }
            QFrame#Card { background-color: #2b2b2b; border-radius: 8px; }
            QPushButton { background-color: #444; border: 1px solid #444; border-radius: 6px;
                          padding: 8px 12px; font-weight: bold; }
            QPushButton:hover { background-color: #666; border: 1px solid #666; }
            QPushButton#Primary { background-color: #0078D7; border: 1px solid #0078D7; font-size: 15px; padding: 12px; }
            QPushButton#Primary:hover { background-color: #005A9E; border: 1px solid #005A9E; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        title = QLabel("📐 Aspect Ratio Screenshot")
        title.setObjectName("Title")
        layout.addWidget(title)

        hint = QLabel("Press PrintScreen anywhere, or click the button below. "
                      "Enter captures, Escape cancels.")
        hint.setObjectName("Hint")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        card = QFrame()
        card.setObjectName("Card")
        card_layout = QVBoxLayout(card)
        self.status_label = QLabel()
        card_layout.addWidget(self.status_label)
        layout.addWidget(card)

        # "Saved to ..." confirmation with a button to open the folder
        self.saved_row = QFrame()
        self.saved_row.setObjectName("Card")
        saved_layout = QHBoxLayout(self.saved_row)
        self.saved_label = QLabel()
        self.saved_label.setWordWrap(True)
        saved_layout.addWidget(self.saved_label, 1)
        btn_open_folder = QPushButton("📂 Open folder")
        btn_open_folder.clicked.connect(self.open_saved_folder)
        saved_layout.addWidget(btn_open_folder)
        self.saved_row.hide()
        self.last_saved_path = ""
        layout.addWidget(self.saved_row)

        btn_capture = QPushButton("📸 Take Screenshot")
        btn_capture.setObjectName("Primary")
        btn_capture.clicked.connect(self.start_capture)
        layout.addWidget(btn_capture)

        row = QHBoxLayout()
        btn_settings = QPushButton("⚙️ Settings")
        btn_settings.clicked.connect(controller.show_settings)
        self.btn_hide = QPushButton("Hide to Tray")
        self.btn_hide.clicked.connect(self.hide_to_tray)
        btn_exit = QPushButton("Exit")
        btn_exit.clicked.connect(QApplication.instance().quit)
        row.addWidget(btn_settings)
        row.addWidget(self.btn_hide)
        row.addWidget(btn_exit)
        layout.addLayout(row)

        self.refresh_status()

    def refresh_status(self):
        c = self.controller.app_config
        if c.get("save_mode"):
            ask = "ask each time" if c.get("ask_save_location", True) else "auto-save"
            mode = f"Save to file ({ask})<br>&nbsp;&nbsp;&nbsp;{config.get_save_folder(c)}"
        else:
            mode = "Copy to clipboard"
        lock = "locked" if c.get("ratio_locked", True) else "free"
        snap = "on" if c.get("snapping_enabled", True) else "off"
        if keyboard:
            capture_key = "PrintScreen"
            main_key = hotkeys.display_text(c.get("main_window_hotkey", ""))
        else:
            capture_key = main_key = "unavailable (install pynput)"
        background = "on (stays in tray)" if self.controller.background_enabled() else "off"
        self.status_label.setText(
            f"<b>Ratio:</b> {c.get('ratio_x', 16)}:{c.get('ratio_y', 9)} ({lock})<br>"
            f"<b>Output:</b> {mode}<br>"
            f"<b>Edge snapping:</b> {snap}<br>"
            f"<b>Dimmed overlay:</b> {'on' if c.get('show_overlay', True) else 'off'}<br>"
            f"<b>Screenshot key:</b> {capture_key}<br>"
            f"<b>Open window hotkey:</b> {main_key}<br>"
            f"<b>Run in background:</b> {background}")
        self.btn_hide.setVisible(self.controller.background_enabled())

    def show_saved(self, path):
        self.last_saved_path = path
        self.saved_label.setText(f"✅ Saved to:<br><small>{path}</small>")
        self.saved_row.show()
        self.adjustSize()

    def open_saved_folder(self):
        import os
        if not self.last_saved_path:
            return
        if sys.platform == "win32" and os.path.exists(self.last_saved_path):
            import subprocess
            subprocess.Popen(["explorer", "/select,", self.last_saved_path])  # highlights the file
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(self.last_saved_path)))

    def start_capture(self):
        # Hide first so this window is not in the screenshot, then show it again afterwards.
        self.controller.reopen_main_after_overlay = True
        self.hide()
        QTimer.singleShot(250, self.controller.show_overlay)

    def bring_up(self):
        self.refresh_status()
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def hide_to_tray(self):
        self.hide()
        tray = self.controller.tray_icon
        if tray is not None and not self.controller.tray_hint_shown:
            self.controller.tray_hint_shown = True
            tray.showMessage("Still running in the background",
                             "Aspect Ratio Screenshot is in the system tray. "
                             "Turn off 'Run in background' in Settings to exit on close.",
                             QSystemTrayIcon.MessageIcon.Information, 3000)

    def closeEvent(self, event):
        if self.controller.background_enabled():
            event.ignore()
            self.hide_to_tray()
        else:
            # Background mode off: closing the window exits the whole app.
            event.accept()
            QApplication.instance().quit()


class Controller(QObject):
    show_overlay_signal = pyqtSignal()
    show_settings_signal = pyqtSignal()
    capture_signal = pyqtSignal()
    cancel_signal = pyqtSignal()
    show_main_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.app_config = config.load_config()
        self.overlay_window = None
        self.settings_window = None
        self.main_window = None
        self.reopen_main_after_overlay = False
        self.tray_icon = None
        self.tray_hint_shown = False
        self.listener = None
        self._hotkey_lock = threading.Lock()
        self._main_hotkey = None  # pynput HotKey, used from the listener thread

        self.show_main_signal.connect(self.show_main_window)
        self.show_overlay_signal.connect(self.show_overlay)
        self.show_settings_signal.connect(self.show_settings)
        self.capture_signal.connect(self.trigger_capture)
        self.cancel_signal.connect(self.trigger_cancel)

    def trigger_capture(self):
        if self.overlay_window:
            self.overlay_window.execute_capture()

    def trigger_cancel(self):
        # Escape inside the Save As window is for that window, not the overlay.
        if self.overlay_window and not self.overlay_window.in_save_dialog:
            self.overlay_window.close()

    def show_overlay(self):
        if self.overlay_window is not None:
            return

        screens = QApplication.screens()
        virtual_rect = QRect()
        for screen in screens:
            virtual_rect = virtual_rect.united(screen.geometry())

        # Build the desktop image at the highest monitor scale (e.g. 1.5 at 150%)
        # so screenshots keep full native resolution instead of being downscaled.
        dpr = max(s.devicePixelRatio() for s in screens)
        full_pixmap = QPixmap(round(virtual_rect.width() * dpr), round(virtual_rect.height() * dpr))
        full_pixmap.setDevicePixelRatio(dpr)
        full_pixmap.fill(Qt.GlobalColor.black)

        painter = QPainter(full_pixmap)
        for screen in screens:
            pix = screen.grabWindow(0)
            offset = screen.geometry().topLeft() - virtual_rect.topLeft()
            painter.drawPixmap(QRect(offset, screen.geometry().size()), pix)
        painter.end()

        self.overlay_window = Overlay(self.app_config, full_pixmap, virtual_rect,
                                      self.on_overlay_close, self.on_overlay_close, self.show_settings)
        self.overlay_window.show()
        self.overlay_window.raise_()
        self.overlay_window.activateWindow()
        self.overlay_window.setFocus()

    def on_overlay_close(self):
        if self.overlay_window is None:
            return
        self.overlay_window = None
        saved = self.app_config.pop("last_saved_path", "")
        if saved and self.main_window is not None:
            self.main_window.show_saved(saved)
            if self.tray_icon is not None and self.tray_icon.isVisible() \
                    and not self.reopen_main_after_overlay:
                self.tray_icon.showMessage("Screenshot saved", saved,
                                           QSystemTrayIcon.MessageIcon.Information, 3000)
        if self.main_window is not None:
            self.main_window.refresh_status()
            if self.reopen_main_after_overlay:
                self.reopen_main_after_overlay = False
                # Slight delay so the overlay is fully gone first.
                QTimer.singleShot(150, self.main_window.bring_up)

    def show_settings(self):
        if self.settings_window is not None:
            self.settings_window.raise_()
            self.settings_window.activateWindow()
            return

        self.settings_window = SettingsDialog(self.app_config, self.on_settings_saved)
        self.settings_window.finished.connect(self.on_settings_close)
        self.settings_window.show()
        self.settings_window.raise_()
        self.settings_window.activateWindow()

    def on_settings_saved(self, new_config):
        self.app_config = new_config
        self.apply_settings()

    # ---- Background mode, tray and hotkeys ----

    def background_enabled(self):
        return bool(self.app_config.get("run_in_background", False)) and \
            QSystemTrayIcon.isSystemTrayAvailable()

    def show_main_window(self):
        if self.main_window is not None and self.overlay_window is None:
            self.main_window.bring_up()

    def apply_settings(self):
        """Apply background mode and the main-window hotkey from app_config."""
        if self.background_enabled():
            self.ensure_tray()
            self.tray_icon.show()
        elif self.tray_icon is not None:
            self.tray_icon.hide()
            # No tray to get back to, so make sure the window isn't left hidden.
            if self.main_window is not None and not self.main_window.isVisible() \
                    and self.overlay_window is None:
                self.main_window.bring_up()

        self.set_main_hotkey(self.app_config.get("main_window_hotkey", ""))
        if self.main_window is not None:
            self.main_window.refresh_status()

    def ensure_tray(self):
        if self.tray_icon is not None:
            return
        app = QApplication.instance()
        self.tray_icon = QSystemTrayIcon(generate_app_icon(), app)
        menu = QMenu()
        for text, slot in (("Open", self.show_main_window),
                           ("Take Screenshot", self.show_overlay),
                           ("Settings", self.show_settings)):
            action = QAction(text, menu)
            action.triggered.connect(slot)
            menu.addAction(action)
        menu.addSeparator()
        exit_action = QAction("Exit", menu)
        exit_action.triggered.connect(app.quit)
        menu.addAction(exit_action)
        self.tray_menu = menu  # keep a reference
        self.tray_icon.setContextMenu(menu)
        self.tray_icon.setToolTip("Aspect Ratio Screenshot")
        self.tray_icon.activated.connect(
            lambda reason: self.show_main_window()
            if reason in (QSystemTrayIcon.ActivationReason.Trigger,
                          QSystemTrayIcon.ActivationReason.DoubleClick) else None)

    def set_main_hotkey(self, portable_text):
        hk = None
        if keyboard is not None:
            combo, error = hotkeys.qt_to_pynput(portable_text)
            if combo:
                try:
                    hk = keyboard.HotKey(keyboard.HotKey.parse(combo), self.show_main_signal.emit)
                except ValueError as e:
                    print(f"Invalid hotkey {portable_text!r}: {e}")
            elif error:
                print(f"Ignoring hotkey {portable_text!r}: {error}")
        with self._hotkey_lock:
            self._main_hotkey = hk

    def start_listener(self):
        if keyboard is None:
            return

        def canonical(key):
            return self.listener.canonical(key) if self.listener else key

        def on_press(key):
            try:
                if key == keyboard.Key.print_screen:
                    self.show_overlay_signal.emit()
                elif self.overlay_window is not None:
                    if key == keyboard.Key.enter:
                        self.capture_signal.emit()
                    elif key == keyboard.Key.esc:
                        self.cancel_signal.emit()
                with self._hotkey_lock:
                    if self._main_hotkey is not None:
                        self._main_hotkey.press(canonical(key))
            except Exception:
                pass

        def on_release(key):
            try:
                with self._hotkey_lock:
                    if self._main_hotkey is not None:
                        self._main_hotkey.release(canonical(key))
            except Exception:
                pass

        try:
            self.listener = keyboard.Listener(on_press=on_press, on_release=on_release)
            self.listener.start()
        except Exception as e:
            self.listener = None
            print(f"Could not start global hotkey listener: {e}")

    def stop_listener(self):
        if self.listener is not None:
            self.listener.stop()

    def on_settings_close(self):
        self.settings_window = None


def ensure_single_instance():
    """Windows-only single-instance guard. Returns a handle that must stay alive."""
    if sys.platform != "win32":
        return None
    import ctypes
    handle = ctypes.windll.kernel32.CreateMutexW(None, False, "AspectRatioScreenshot_SingleInstance")
    if ctypes.windll.kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        print("Application is already running.")
        sys.exit(0)
    return handle


def remove_startup_shortcut():
    """Delete any 'Start on boot' shortcut left by an older version."""
    import os
    appdata = os.getenv("APPDATA")
    if sys.platform != "win32" or not appdata:
        return
    startup_dir = os.path.join(appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Startup")
    for name in ("Aspect Ratio Screenshot.lnk", "AspectRatioScreenshot.vbs"):
        path = os.path.join(startup_dir, name)
        if os.path.exists(path):
            try:
                os.remove(path)
            except OSError as e:
                print(f"Could not remove startup shortcut {path}: {e}")


def main():
    mutex = ensure_single_instance()  # noqa: F841 (kept alive for the app's lifetime)

    app = QApplication(sys.argv)
    # Quitting is handled by MainWindow.closeEvent. This stays False so the app doesn't
    # quit while the main window is briefly hidden during a capture.
    app.setQuitOnLastWindowClosed(False)
    remove_startup_shortcut()

    controller = Controller()

    # Main window
    main_window = MainWindow(controller)
    controller.main_window = main_window
    controller.apply_settings()  # tray (if background mode is on) and hotkey
    main_window.show()

    # PrintScreen + "open main window" hotkey listener (stops when the app exits)
    controller.start_listener()

    exit_code = app.exec()
    controller.stop_listener()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
