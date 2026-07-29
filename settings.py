"""
Settings User Interface Module

This module provides the PyQt6 UI for the Settings dialog.
It allows the user to configure boot behaviors and view instructions on
how to disable the default Windows Snipping Tool shortcut to prevent conflicts.
"""

import os
import sys
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, 
                             QLabel, QLineEdit, QCheckBox, QPushButton, QMessageBox, QGroupBox)
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
import config

class SettingsDialog(QDialog):
    def __init__(self, current_config, on_save_callback):
        super().__init__()
        self.setWindowTitle("Screenshot Settings")
        self.setFixedSize(380, 240)
        self.current_config = current_config
        self.on_save_callback = on_save_callback
        
        layout = QVBoxLayout()
        
        # Start on Boot
        self.boot_checkbox = QCheckBox("Start on boot (Runs silently in background)")
        self.boot_checkbox.setChecked(self.current_config.get("start_on_boot", False))
        layout.addWidget(self.boot_checkbox)
        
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
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.save_settings)
        btn_layout.addWidget(help_btn)
        btn_layout.addWidget(save_btn)
        layout.addLayout(btn_layout)
        
        version_label = QLabel("Version: 5.0")
        version_label.setStyleSheet("color: gray; font-size: 10px;")
        layout.addWidget(version_label, alignment=Qt.AlignmentFlag.AlignRight)
        
        self.setLayout(layout)
        
    def show_help(self):
        msg = QMessageBox(self)
        msg.setWindowTitle("Help & Information")
        msg.setTextFormat(Qt.TextFormat.RichText)
        msg.setText("""
        <h3>How to use Aspect Ratio Screenshot</h3>
        <b>Taking a Screenshot:</b> Press <code>PrintScreen</code>. A dimmed overlay will appear.<br>
        <b>Selecting:</b> Click and drag to create a new selection, or use the last one.<br>
        <b>Resizing:</b> Drag any edge or corner. The box perfectly scales from the opposite side to maintain your exact ratio!<br>
        <b>Capturing:</b> Press <code>Enter</code> to capture the selection. Press <code>Escape</code> to cancel.<br><br>
        
        <h3>Toolbar Features</h3>
        <b>Lock/Unlock Ratio:</b> Toggle whether resizing freely scales the box or strictly locks the aspect ratio.<br>
        <b>Dropdown Menu:</b> Select saved aspect ratios, or type in new ones. The box dynamically resizes!<br>
        <b>Auto-Save Ratio:</b> If you type a new custom ratio and press Enter to take a screenshot, it will be automatically saved to your dropdown menu forever.<br>
        <b>Remove Ratio (❌):</b> Click the X button to delete the currently selected ratio from your saved list.<br>
        <b>Mode (Clipboard/Save):</b> Choose whether hitting Enter instantly copies to clipboard, or opens a 'Save As' window.<br>
        <b>Snapping:</b> When ON, moving or resizing the box near monitor edges will magnetically snap to them.<br><br>
        
        <h3>Portability & Installation</h3>
        This app is 100% portable. It does not install to the Windows Registry.<br>
        It runs directly from wherever you placed the <code>.exe</code> file.<br>
        <b>If you move the .exe:</b> You must open these settings, turn "Start on boot" OFF and back ON so the startup shortcut knows the new location.<br>
        Config file location: <code>%APPDATA%\\AspectRatioScreenshot\\config.json</code>
        """)
        msg.exec()
        
    def open_windows_settings(self):
        QDesktopServices.openUrl(QUrl("ms-settings:easeofaccess-keyboard"))

    def save_settings(self):
        start_on_boot = self.boot_checkbox.isChecked()
        self.current_config["start_on_boot"] = start_on_boot
        
        config.save_config(self.current_config)
        self.handle_startup_shortcut(start_on_boot)
        
        if self.on_save_callback:
            self.on_save_callback(self.current_config)
            
        self.accept()

    def handle_startup_shortcut(self, enable):
        import subprocess
        if getattr(sys, 'frozen', False):
            exe_path = sys.executable
        else:
            exe_path = os.path.abspath(sys.argv[0])
            
        startup_dir = os.path.join(os.getenv("APPDATA"), "Microsoft", "Windows", "Start Menu", "Programs", "Startup")
        lnk_path = os.path.join(startup_dir, "Aspect Ratio Screenshot.lnk")
        vbs_path = os.path.join(startup_dir, "AspectRatioScreenshot.vbs") # legacy cleanup
        
        # Clean up legacy vbs file if it exists
        if os.path.exists(vbs_path):
            try:
                os.remove(vbs_path)
            except Exception:
                pass
                
        if enable:
            ps_script = f'''
            $WshShell = New-Object -comObject WScript.Shell
            $Shortcut = $WshShell.CreateShortcut("{lnk_path}")
            $Shortcut.TargetPath = "{exe_path}"
            $Shortcut.Description = "Aspect Ratio Screenshot Tool"
            $Shortcut.Save()
            '''
            try:
                subprocess.run(["powershell", "-Command", ps_script], 
                               creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0)
            except Exception as e:
                print(f"Failed to create startup shortcut: {e}")
        else:
            if os.path.exists(lnk_path):
                try:
                    os.remove(lnk_path)
                except Exception as e:
                    print(f"Failed to remove startup shortcut: {e}")
