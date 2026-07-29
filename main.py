"""
Main Application Entry Point

This module initializes the PyQt6 application, sets up the system tray icon,
and registers global keyboard hooks using pynput to listen for the PrintScreen key.
It bridges the background listener with the PyQt main event loop.
"""

import sys
import os
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PyQt6.QtGui import QIcon, QAction, QPixmap, QPainter, QColor
from PyQt6.QtCore import pyqtSignal, QObject, Qt
from pynput import keyboard

import config
from overlay import Overlay
from settings import SettingsDialog

class Controller(QObject):
    show_overlay_signal = pyqtSignal()
    show_settings_signal = pyqtSignal()
    capture_signal = pyqtSignal()
    cancel_signal = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.app_config = config.load_config()
        self.overlay_window = None
        self.settings_window = None

        self.show_overlay_signal.connect(self.show_overlay)
        self.show_settings_signal.connect(self.show_settings)
        self.capture_signal.connect(self.trigger_capture)
        self.cancel_signal.connect(self.trigger_cancel)

    def trigger_capture(self):
        if self.overlay_window:
            self.overlay_window.execute_capture()

    def trigger_cancel(self):
        w = self.overlay_window
        if w:
            w.close()

    def generate_tray_icon(self):
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setBrush(QColor(0, 120, 215))
        painter.drawRect(8, 16, 48, 32)
        
        painter.setPen(Qt.GlobalColor.white)
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "16:9")
        painter.end()
        return QIcon(pixmap)

    def show_overlay(self):
        if self.overlay_window is not None:
            return
            
        from PyQt6.QtCore import QRect
        screens = QApplication.screens()
        virtual_rect = QRect()
        for screen in screens:
            virtual_rect = virtual_rect.united(screen.geometry())
            
        full_pixmap = QPixmap(virtual_rect.size())
        full_pixmap.fill(Qt.GlobalColor.black)
        
        painter = QPainter(full_pixmap)
        for screen in screens:
            pix = screen.grabWindow(0)
            offset = screen.geometry().topLeft() - virtual_rect.topLeft()
            painter.drawPixmap(offset, pix)
        painter.end()
        
        self.overlay_window = Overlay(self.app_config, full_pixmap, virtual_rect, self.on_overlay_close, self.on_overlay_close, self.show_settings)
        self.overlay_window.show()
        self.overlay_window.raise_()
        self.overlay_window.activateWindow()
        self.overlay_window.setFocus()

    def on_overlay_close(self):
        self.overlay_window = None

    def show_settings(self):
        if self.settings_window is not None:
            self.settings_window.raise_()
            self.settings_window.activateWindow()
            return
            
        self.settings_window = SettingsDialog(self.app_config, self.on_settings_saved)
        self.settings_window.finished.connect(self.on_settings_close)
        self.settings_window.show()

    def on_settings_saved(self, new_config):
        self.app_config = new_config

    def on_settings_close(self):
        self.settings_window = None

def main():
    import ctypes
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "AspectRatioScreenshot_SingleInstance")
    if ctypes.windll.kernel32.GetLastError() == 183: # ERROR_ALREADY_EXISTS
        print("Application is already running.")
        sys.exit(0)
        
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    controller = Controller()

    # System Tray
    tray_icon = QSystemTrayIcon(controller.generate_tray_icon(), app)
    tray_menu = QMenu()
    
    settings_action = QAction("Settings")
    settings_action.triggered.connect(controller.show_settings)
    tray_menu.addAction(settings_action)
    
    tray_menu.addSeparator()
    
    exit_action = QAction("Exit")
    exit_action.triggered.connect(app.quit)
    tray_menu.addAction(exit_action)
    
    tray_icon.setContextMenu(tray_menu)
    tray_icon.setToolTip("Aspect Ratio Screenshot")
    tray_icon.show()

    # Hotkey Listener
    current_keys = set()
    
    def on_press(key):
        try:
            current_keys.add(key)
            if key == keyboard.Key.print_screen:
                controller.show_overlay_signal.emit()
            elif controller.overlay_window is not None:
                if key == keyboard.Key.enter:
                    controller.capture_signal.emit()
                elif key == keyboard.Key.esc:
                    controller.cancel_signal.emit()
        except Exception as e:
            pass
            
    def on_release(key):
        try:
            current_keys.remove(key)
        except KeyError:
            pass

    listener = keyboard.Listener(on_press=on_press, on_release=on_release)
    listener.start()

    sys.exit(app.exec())

if __name__ == "__main__":
    main()
