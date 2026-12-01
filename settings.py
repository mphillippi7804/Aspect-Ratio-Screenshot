"""
Settings User Interface Module

This module provides the PyQt6 UI for the Settings dialog.
It lets the user choose whether the app keeps running in the background, set a
hotkey that opens the main window, and turn the dimmed selection overlay on or off.
It also shows how to disable the Windows Snipping Tool's PrintScreen shortcut.
"""

import os
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QCheckBox, QKeySequenceEdit,
                             QLabel, QPushButton, QMessageBox, QGroupBox, QLayout, QLineEdit,
                             QFileDialog)
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices, QKeySequence
import config
import hotkeys

class SettingsDialog(QDialog):
    def __init__(self, current_config, on_save_callback):
        super().__init__()
        self.setWindowTitle("Screenshot Settings")
        self.setFixedWidth(520)  # fixed width so wrapped text gets its full height
        self.current_config = current_config
        self.on_save_callback = on_save_callback
        
        layout = QVBoxLayout()

        # ---- General (top of the window) ----
        general_group = QGroupBox("General")
        general_layout = QVBoxLayout()

        self.background_checkbox = QCheckBox("Run in background")
        self.background_checkbox.setChecked(self.current_config.get("run_in_background", False))
        general_layout.addWidget(self.background_checkbox)
        bg_hint = QLabel("When on, closing the main window keeps the app in the system tray so "
                         "PrintScreen and the hotkey below keep working. When off, closing the "
                         "window exits the app.")
        bg_hint.setWordWrap(True)
        bg_hint.setStyleSheet("color: gray;")
        general_layout.addWidget(bg_hint)

        hotkey_row = QHBoxLayout()
        hotkey_row.addWidget(QLabel("Open main window hotkey:"))
        self.hotkey_edit = QKeySequenceEdit()
        if hasattr(self.hotkey_edit, "setMaximumSequenceLength"):
            self.hotkey_edit.setMaximumSequenceLength(1)  # one combination, e.g. Ctrl+Alt+S
        self.hotkey_edit.setKeySequence(QKeySequence.fromString(
            self.current_config.get("main_window_hotkey", ""), QKeySequence.SequenceFormat.PortableText))
        self.hotkey_edit.setToolTip("Click here, then press the key combination you want.")
        self.hotkey_edit.keySequenceChanged.connect(self.validate_hotkey)
        hotkey_row.addWidget(self.hotkey_edit, 1)
        clear_hotkey_btn = QPushButton("Clear")
        clear_hotkey_btn.clicked.connect(self.hotkey_edit.clear)
        hotkey_row.addWidget(clear_hotkey_btn)
        general_layout.addLayout(hotkey_row)
        self.hotkey_status = QLabel()
        self.hotkey_status.setWordWrap(True)
        general_layout.addWidget(self.hotkey_status)

        self.overlay_checkbox = QCheckBox("Show dimmed overlay while selecting a screenshot area")
        self.overlay_checkbox.setChecked(self.current_config.get("show_overlay", True))
        general_layout.addWidget(self.overlay_checkbox)

        general_group.setLayout(general_layout)
        layout.addWidget(general_group)

        # ---- Saving ----
        save_group = QGroupBox("Saving screenshots (Save File mode)")
        save_layout = QVBoxLayout()
        folder_row = QHBoxLayout()
        folder_row.addWidget(QLabel("Save folder:"))
        self.folder_edit = QLineEdit(config.get_save_folder(self.current_config))
        self.folder_edit.setReadOnly(True)
        folder_row.addWidget(self.folder_edit, 1)
        browse_btn = QPushButton("Browse…")
        browse_btn.clicked.connect(self.browse_folder)
        folder_row.addWidget(browse_btn)
        save_layout.addLayout(folder_row)
        self.ask_checkbox = QCheckBox("Ask for the file name and location every time")
        self.ask_checkbox.setChecked(self.current_config.get("ask_save_location", True))
        save_layout.addWidget(self.ask_checkbox)
        ask_hint = QLabel("When off, screenshots are saved straight into the folder above as "
                          "'Screenshot <date> <time>.png'. Switch the toolbar's mode button to "
                          "💾 Save File to save instead of copying to the clipboard.")
        ask_hint.setWordWrap(True)
        ask_hint.setStyleSheet("color: gray;")
        save_layout.addWidget(ask_hint)
        save_group.setLayout(save_layout)
        layout.addWidget(save_group)
        self.validate_hotkey()

        # Snipping tool instructions
        snip_group = QGroupBox("Windows Snipping Tool Conflict")
        snip_layout = QVBoxLayout()
        snip_label = QLabel("If the Windows Snipping Tool opens when you press PrintScreen, you must disable it in Windows Settings:\n\n1. Click 'Keyboard device' under Related Settings.\n2. Turn OFF: 'Use the Print screen key to open Snipping Tool'")
        snip_label.setWordWrap(True)
        snip_layout.addWidget(snip_label)
        
        open_settings_btn = QPushButton("Open Windows Keyboard Settings")
        open_settings_btn.clicked.connect(self.open_windows_settings)
        snip_layout.addWidget(open_settings_btn)
        
        snip_group.setLayout(snip_layout)
        layout.addWidget(snip_group)
        
        # Buttons and Version
        btn_layout = QHBoxLayout()
        help_btn = QPushButton("Help")
        help_btn.clicked.connect(self.show_help)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        self.save_btn = QPushButton("Save")
        self.save_btn.setDefault(True)
        self.save_btn.clicked.connect(self.save_settings)
        btn_layout.addWidget(help_btn)
        btn_layout.addStretch()
        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(self.save_btn)
        layout.addLayout(btn_layout)
        
        version_label = QLabel("Version: 5.0")
        version_label.setStyleSheet("color: gray; font-size: 10px;")
        layout.addWidget(version_label, alignment=Qt.AlignmentFlag.AlignRight)
        
        layout.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)  # height fits the wrapped text
        self.setLayout(layout)
        self.validate_hotkey()

    def browse_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Choose where to save screenshots",
                                                  self.folder_edit.text())
        if folder:
            self.folder_edit.setText(os.path.normpath(folder))

    def current_hotkey_text(self):
        return self.hotkey_edit.keySequence().toString(QKeySequence.SequenceFormat.PortableText)

    def validate_hotkey(self):
        if not hasattr(self, "save_btn"):
            return
        text = self.current_hotkey_text()
        _, error = hotkeys.qt_to_pynput(text)
        if error:
            self.hotkey_status.setText(f"⚠ {error}")
            self.hotkey_status.setStyleSheet("color: #d9534f;")
        elif text:
            self.hotkey_status.setText(f"Press {hotkeys.display_text(text)} anywhere to open the main window.")
            self.hotkey_status.setStyleSheet("color: gray;")
        else:
            self.hotkey_status.setText("No hotkey set.")
            self.hotkey_status.setStyleSheet("color: gray;")
        self.save_btn.setEnabled(error is None)

    def show_help(self):
        msg = QMessageBox(self)
        msg.setWindowTitle("Help & Information")
        msg.setTextFormat(Qt.TextFormat.RichText)
        msg.setText("""
        <h3>How to use Aspect Ratio Screenshot</h3>
        <b>Taking a Screenshot:</b> Click <b>Take Screenshot</b> in the main window, or press <code>PrintScreen</code> while the app is running. A dimmed overlay will appear (you can turn the dimming off in Settings).<br>
        <b>Main window hotkey:</b> Set a key combination in Settings to bring up the main window from anywhere.<br>
        <b>Selecting:</b> Click and drag to create a new selection, or use the last one.<br>
        <b>Resizing:</b> Drag any edge or corner. The box perfectly scales from the opposite side to maintain your exact ratio!<br>
        <b>Capturing:</b> Press <code>Enter</code> to capture the selection. Press <code>Escape</code> to cancel.<br><br>
        
        <h3>Toolbar Features</h3>
        <b>Lock/Unlock Ratio:</b> Toggle whether resizing freely scales the box or strictly locks the aspect ratio.<br>
        <b>Dropdown Menu:</b> Select saved aspect ratios, or type in new ones. The box dynamically resizes!<br>
        <b>Auto-Save Ratio:</b> If you type a new custom ratio and press Enter to take a screenshot, it will be automatically saved to your dropdown menu forever.<br>
        <b>Remove Ratio (❌):</b> Click the X button to delete the currently selected ratio from your saved list.<br>
        <b>Mode (Clipboard/Save):</b> Choose whether hitting Enter copies to the clipboard or saves a file. In Save mode a 'Save As' window lets you pick the location (it opens in your save folder, set in Settings), or turn off "Ask every time" to save straight into that folder.<br>
        <b>Snapping:</b> When ON, moving or resizing the box near monitor edges will magnetically snap to them.<br><br>
        
        <h3>Portability & Installation</h3>
        This app is 100% portable. It does not install to the Windows Registry.<br>
        It runs directly from wherever you placed the <code>.exe</code> file.<br>
        With <b>Run in background</b> off, closing the main window exits the app completely. With it on, the app stays in the system tray.<br>
        Config file location: <code>%APPDATA%\\AspectRatioScreenshot\\config.json</code>
        """)
        msg.exec()
        
    def open_windows_settings(self):
        QDesktopServices.openUrl(QUrl("ms-settings:easeofaccess-keyboard"))

    def save_settings(self):
        self.current_config["run_in_background"] = self.background_checkbox.isChecked()
        self.current_config["main_window_hotkey"] = self.current_hotkey_text()
        self.current_config["show_overlay"] = self.overlay_checkbox.isChecked()
        self.current_config["save_folder"] = self.folder_edit.text()
        self.current_config["ask_save_location"] = self.ask_checkbox.isChecked()
        config.save_config(self.current_config)
        if self.on_save_callback:
            self.on_save_callback(self.current_config)
        self.accept()
