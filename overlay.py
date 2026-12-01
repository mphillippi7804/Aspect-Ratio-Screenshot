"""
Overlay and Screen Capture Module

This module handles the core functionality of the screenshot tool:
- Drawing the full-screen dimming overlay.
- Handling mouse drag events to create and resize selection boxes.
- Mathematically enforcing aspect ratio locks.
- Resolving multi-monitor boundary coordinates and edge snapping.
- Displaying the dynamic floating toolbar for ratio adjustments.
"""

import os
from datetime import datetime
from PyQt6.QtWidgets import (QWidget, QApplication, QFrame, QHBoxLayout, QVBoxLayout, QGridLayout,
                             QPushButton, QFileDialog, QComboBox, QLineEdit, QLabel, QMessageBox)
from PyQt6.QtCore import Qt, QRect, QPoint, QTimer
from PyQt6.QtGui import QPainter, QColor, QPen, QCursor, QIntValidator
import config

class DragRegion:
    NONE = 0
    TOP_LEFT = 1
    TOP = 2
    TOP_RIGHT = 3
    RIGHT = 4
    BOTTOM_RIGHT = 5
    BOTTOM = 6
    BOTTOM_LEFT = 7
    LEFT = 8
    INSIDE = 9

class FloatingToolbar(QFrame):
    def __init__(self, parent):
        super().__init__(parent)
        self.setStyleSheet("""
            QFrame { background-color: #2b2b2b; border-radius: 6px; }
            QPushButton { color: white; font-weight: bold; background-color: #444; border: 1px solid #444; border-radius: 4px; margin: 0 2px; }
            QPushButton:hover { background-color: #666; border: 1px solid #666; }
            QPushButton:disabled { color: #777; background-color: #333; border: 1px solid #333; }
            QPushButton#CaptureBtn { background-color: #0078D7; border: 1px solid #0078D7; font-size: 14px; border-radius: 6px; margin-left: 4px; }
            QPushButton#CaptureBtn:hover { background-color: #005A9E; border: 1px solid #005A9E; }
            QLabel { color: white; font-weight: bold; }
            QLineEdit { background-color: #444; color: white; border: 1px solid #555; border-radius: 4px; padding: 0px 4px; font-weight: bold; }
        """)
        
        main_hbox = QHBoxLayout()
        main_hbox.setContentsMargins(8, 8, 8, 8)
        
        grid = QGridLayout()
        grid.setSpacing(4)
        
        from PyQt6.QtWidgets import QSizePolicy
        
        # Row 0: Ratio Controls
        # Size the ratio boxes from the actual (bold) font so 4 digits always fit,
        # whatever the Windows display scaling or font.
        from PyQt6.QtGui import QFontMetrics
        bold = self.font()
        bold.setBold(True)
        digits_w = QFontMetrics(bold).horizontalAdvance("9999")
        ratio_input_w = max(52, digits_w + 22)  # + padding (8), border (2), QLineEdit's inner margins
        self.lbl_h = QLabel("↔ H")
        self.ratio_x_input = QLineEdit()
        self.ratio_x_input.setValidator(QIntValidator(1, 9999))
        self.ratio_x_input.setFixedWidth(ratio_input_w)
        self.ratio_x_input.setFixedHeight(24)
        
        self.lbl_v = QLabel("↕ V")
        self.ratio_y_input = QLineEdit()
        self.ratio_y_input.setValidator(QIntValidator(1, 9999))
        self.ratio_y_input.setFixedWidth(ratio_input_w)
        self.ratio_y_input.setFixedHeight(24)
        
        self.btn_swap = QPushButton("🔁 Swap")
        self.btn_swap.setFixedWidth(80)
        self.btn_swap.setFixedHeight(24)
        
        from PyQt6.QtGui import QPalette, QColor
        from PyQt6.QtWidgets import QStyleFactory
        self.combo_saved = QComboBox()
        self.combo_saved.setStyle(QStyleFactory.create("Fusion"))
        pal = self.combo_saved.palette()
        pal.setColor(QPalette.ColorRole.Button, QColor("#444444"))
        pal.setColor(QPalette.ColorRole.ButtonText, QColor("#ffffff"))
        pal.setColor(QPalette.ColorRole.Window, QColor("#444444"))
        pal.setColor(QPalette.ColorRole.WindowText, QColor("#ffffff"))
        pal.setColor(QPalette.ColorRole.Base, QColor("#444444"))
        pal.setColor(QPalette.ColorRole.Text, QColor("#ffffff"))
        self.combo_saved.setPalette(pal)
        self.combo_saved.setFixedWidth(90)
        self.combo_saved.setFixedHeight(24)
        
        self.btn_remove_ratio = QPushButton("❌ Remove")
        self.btn_remove_ratio.setFixedWidth(100)
        self.btn_remove_ratio.setFixedHeight(24)
        
        grid.addWidget(self.lbl_h, 0, 0)
        grid.addWidget(self.ratio_x_input, 0, 1)
        grid.addWidget(self.lbl_v, 0, 2)
        grid.addWidget(self.ratio_y_input, 0, 3)
        grid.addWidget(self.btn_swap, 0, 4)
        grid.addWidget(self.combo_saved, 0, 5)
        grid.addWidget(self.btn_remove_ratio, 0, 6)
        
        # Row 1: Toggles & Settings
        self.btn_lock = QPushButton()
        self.btn_lock.setFixedHeight(24)
        self.btn_lock.setFixedWidth(145)
        
        self.btn_snap = QPushButton()
        self.btn_snap.setFixedHeight(24)
        self.btn_snap.setFixedWidth(80)
        
        self.btn_mode = QPushButton()
        self.btn_mode.setFixedHeight(24)
        self.btn_mode.setFixedWidth(90)
        
        self.btn_settings = QPushButton("⚙️ Settings")
        self.btn_settings.setFixedHeight(24)
        self.btn_settings.setFixedWidth(100)
        
        grid.addWidget(self.btn_lock, 1, 0, 1, 4)
        grid.addWidget(self.btn_snap, 1, 4)
        grid.addWidget(self.btn_mode, 1, 5)
        grid.addWidget(self.btn_settings, 1, 6)
        
        # Capture Button
        self.btn_capture = QPushButton("Take Screenshot\n(Enter)")
        self.btn_capture.setObjectName("CaptureBtn")
        self.btn_capture.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
        self.btn_capture.setFixedWidth(140)
        
        main_hbox.addLayout(grid)
        main_hbox.addWidget(self.btn_capture)
        
        self.setLayout(main_hbox)

class Overlay(QWidget):
    def __init__(self, current_config, full_pixmap, virtual_rect, on_capture=None, on_cancel=None, on_open_settings=None):
        super().__init__()
        self.current_config = current_config
        self.full_pixmap = full_pixmap
        self.on_capture = on_capture
        self.on_cancel = on_cancel
        self.on_open_settings = on_open_settings
        
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool)
        self.setGeometry(virtual_rect)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.CrossCursor)
        
        self.start_point = QPoint()
        self.is_drawing = False
        self._finished = False  # guards against double capture (Qt key event + global hotkey)
        self.in_save_dialog = False
        
        last_x = self.current_config.get("last_x", -1)
        last_y = self.current_config.get("last_y", -1)
        last_w = self.current_config.get("last_width", 0)
        last_h = self.current_config.get("last_height", 0)
        
        self.ratio_locked = self.current_config.get("ratio_locked", True)
        self.custom_ratio = self.current_config.get("custom_ratio", 16/9)
        self.save_mode = self.current_config.get("save_mode", False)
        self.snapping_enabled = self.current_config.get("snapping_enabled", True)
        self.saved_ratios = self.current_config.get("saved_ratios", [r for r, _ in config.COMMON_RATIOS])
        
        saved = QRect(last_x, last_y, last_w, last_h)
        # Only reuse the last selection if it is still fully on the current desktop
        # (monitors may have been unplugged or rearranged since last time).
        if last_w > 0 and last_h > 0 and self.rect().contains(saved):
            self.selection = saved
        else:
            ps = QApplication.primaryScreen().geometry()
            rx = self.current_config.get("ratio_x", 16)
            ry = self.current_config.get("ratio_y", 9)
            ratio = rx / ry
            
            def_w = int(ps.width() * 0.5)
            def_h = int(def_w / ratio)
            def_x = ps.x() - virtual_rect.x() + (ps.width() - def_w) // 2
            def_y = ps.y() - virtual_rect.y() + (ps.height() - def_h) // 2
            
            self.selection = QRect(def_x, def_y, def_w, def_h)
            
        self.drag_start_selection = QRect()
        self.active_drag_region = DragRegion.NONE
        self.resize_margin = 12
        
        # Toolbar Init
        self.toolbar = FloatingToolbar(self)
        self.toolbar.setCursor(Qt.CursorShape.ArrowCursor)
        self.toolbar.combo_saved.addItems(self.saved_ratios)
        self.toolbar.combo_saved.setMaxVisibleItems(20)  # show the whole list without scrolling
        for i, r in enumerate(self.saved_ratios):
            desc = config.COMMON_RATIO_DESCRIPTIONS.get(r)
            if desc:
                self.toolbar.combo_saved.setItemData(i, desc, Qt.ItemDataRole.ToolTipRole)
        
        rx = self.current_config.get("ratio_x", 16)
        ry = self.current_config.get("ratio_y", 9)
        self.toolbar.ratio_x_input.setText(str(rx))
        self.toolbar.ratio_y_input.setText(str(ry))
        ratio_str = f"{rx}:{ry}"
        if ratio_str in self.saved_ratios:
            self.toolbar.combo_saved.setCurrentText(ratio_str)
            
        # Wait until typing pauses for 200 ms before resizing the selection, so typing
        # "1920" doesn't resize the box for 1, 19 and 192 along the way.
        self.ratio_debounce = QTimer(self)
        self.ratio_debounce.setSingleShot(True)
        self.ratio_debounce.setInterval(200)
        self.ratio_debounce.timeout.connect(self.on_ratio_input_changed)
        self.toolbar.ratio_x_input.textChanged.connect(self.ratio_debounce.start)
        self.toolbar.ratio_y_input.textChanged.connect(self.ratio_debounce.start)
        self.toolbar.combo_saved.currentTextChanged.connect(self.on_combo_changed)
        self.toolbar.btn_remove_ratio.clicked.connect(self.remove_saved_ratio)
        self.toolbar.btn_swap.clicked.connect(self.swap_ratio)
        
        self.toolbar.btn_lock.clicked.connect(self.toggle_lock)
        self.toolbar.btn_mode.clicked.connect(self.toggle_mode)
        self.toolbar.btn_snap.clicked.connect(self.toggle_snap)
        
        # New buttons
        self.toolbar.btn_capture.clicked.connect(self.execute_capture)
        self.toolbar.btn_settings.clicked.connect(self.open_settings)
        
        self.update_toolbar_ui()
        self.position_toolbar()

    def swap_ratio(self):
        tx = self.toolbar.ratio_x_input.text()
        ty = self.toolbar.ratio_y_input.text()
        if tx and ty:
            self.toolbar.ratio_x_input.setText(ty)
            self.toolbar.ratio_y_input.setText(tx)
            # Swap is a button click, not typing: apply right away.
            self.flush_ratio_input()

    def flush_ratio_input(self):
        """Apply any pending typed ratio immediately."""
        self.ratio_debounce.stop()
        self.on_ratio_input_changed()

    def on_ratio_input_changed(self):
        tx = self.toolbar.ratio_x_input.text()
        ty = self.toolbar.ratio_y_input.text()
        if not tx or not ty: return
        try:
            rx = int(tx)
            ry = int(ty)
            if rx <= 0 or ry <= 0: return
            
            self.custom_ratio = rx / ry
            self.current_config["ratio_x"] = rx
            self.current_config["ratio_y"] = ry
            
            if not self.selection.isEmpty() and self.ratio_locked:
                new_h = int(self.selection.width() / self.custom_ratio)
                new_rect = QRect(self.selection.x(), self.selection.y(), self.selection.width(), new_h)
                
                if new_rect.bottom() > self.rect().bottom():
                    new_h = self.rect().bottom() - self.selection.y()
                    new_w = int(new_h * self.custom_ratio)
                    new_rect = QRect(self.selection.x(), self.selection.y(), new_w, new_h)
                
                self.selection = new_rect
                self.position_toolbar()
                self.update()
                
        except ValueError:
            pass

    def save_new_ratio(self, rx, ry):
        ratio_str = f"{rx}:{ry}"
        if ratio_str not in self.saved_ratios:
            self.saved_ratios.append(ratio_str)
            self.toolbar.combo_saved.blockSignals(True)
            self.toolbar.combo_saved.addItem(ratio_str)
            self.toolbar.combo_saved.setCurrentText(ratio_str)
            self.toolbar.combo_saved.blockSignals(False)
            
            self.current_config["saved_ratios"] = self.saved_ratios
            config.save_config(self.current_config)

    def on_combo_changed(self, text):
        if not text: return
        parts = text.split(":")
        if len(parts) == 2:
            self.toolbar.ratio_x_input.blockSignals(True)
            self.toolbar.ratio_y_input.blockSignals(True)
            
            self.toolbar.ratio_x_input.setText(parts[0])
            self.toolbar.ratio_y_input.setText(parts[1])
            
            self.toolbar.ratio_x_input.blockSignals(False)
            self.toolbar.ratio_y_input.blockSignals(False)
            
            self.flush_ratio_input()

    def showEvent(self, event):
        super().showEvent(event)
        from PyQt6.QtCore import QTimer
        # Take focus without grabKeyboard(): a keyboard grab sends every key to the
        # overlay, so the ratio text boxes and the Save As dialog could not be typed in.
        QTimer.singleShot(100, self._take_focus)

    def _take_focus(self):
        self.raise_()
        self.activateWindow()
        self.setFocus()

    def _pixmap_rect(self, rect):
        """Convert a rect in widget (logical) coords to full_pixmap pixel coords."""
        dpr = self.full_pixmap.devicePixelRatio()
        return QRect(round(rect.x() * dpr), round(rect.y() * dpr),
                     round(rect.width() * dpr), round(rect.height() * dpr))

    def execute_capture(self):
        if self._finished:
            return
        # If Enter is pressed within 200 ms of typing, apply the new ratio before capturing.
        if self.ratio_debounce.isActive():
            self.flush_ratio_input()
        if not self.selection.isEmpty() and self.selection.width() > 10 and self.selection.height() > 10:
            self._finished = True
            tx = self.toolbar.ratio_x_input.text()
            ty = self.toolbar.ratio_y_input.text()
            try:
                rx = int(tx)
                ry = int(ty)
                if rx > 0 and ry > 0:
                    self.save_new_ratio(rx, ry)
            except ValueError:
                pass
                
            intersected = self.selection.intersected(self.rect())
            cropped = self.full_pixmap.copy(self._pixmap_rect(intersected))
            cropped.setDevicePixelRatio(1.0)  # keep full native resolution
            
            self.current_config["last_saved_path"] = ""
            if self.save_mode:
                self.save_to_file(cropped)
            else:
                QApplication.clipboard().setPixmap(cropped)
            
            self.current_config["last_x"] = self.selection.x()
            self.current_config["last_y"] = self.selection.y()
            self.current_config["last_width"] = self.selection.width()
            self.current_config["last_height"] = self.selection.height()
            self.current_config["ratio_locked"] = self.ratio_locked
            self.current_config["custom_ratio"] = self.custom_ratio
            self.current_config["save_mode"] = self.save_mode
            self.current_config["snapping_enabled"] = self.snapping_enabled
            self.current_config["saved_ratios"] = self.saved_ratios
            config.save_config(self.current_config)
            
            if self.on_capture:
                self.on_capture()
            self.close()

    def save_to_file(self, pixmap):
        folder = config.get_save_folder(self.current_config)
        file_name = datetime.now().strftime("Screenshot %Y-%m-%d %H%M%S.png")

        if self.current_config.get("ask_save_location", True):
            # The overlay stays visible and is the dialog's parent. Windows always shows an
            # owned window above its owner and lets it take focus. (Hiding the overlay first
            # let Windows give focus to another program, so the Save As window could open
            # behind everything.)
            self.in_save_dialog = True
            png_filter = "PNG Image (*.png)"
            try:
                file_path, chosen_filter = QFileDialog.getSaveFileName(
                    self, "Save Screenshot", os.path.join(folder, file_name),
                    f"{png_filter};;JPEG Image (*.jpg *.jpeg)", png_filter)
            finally:
                self.in_save_dialog = False
            if not file_path:
                return  # cancelled
            # PNG unless the user explicitly chose JPEG. Any other or missing extension
            # (e.g. a name like "my.shot") gets .png added, so the save can't fail on it.
            ext = os.path.splitext(file_path)[1].lower()
            if ext not in (".png", ".jpg", ".jpeg"):
                file_path += ".jpg" if "JPEG" in (chosen_filter or "") else ".png"
        else:
            try:
                os.makedirs(folder, exist_ok=True)
            except OSError:
                pass
            file_path = os.path.join(folder, file_name)

        file_path = os.path.normpath(file_path)
        ext = os.path.splitext(file_path)[1].lower()
        fmt = "JPG" if ext in (".jpg", ".jpeg") else "PNG"
        image = pixmap.toImage()
        if fmt == "JPG":
            image = image.convertToFormat(image.Format.Format_RGB32)  # JPEG has no transparency
        if image.save(file_path, fmt, 95 if fmt == "JPG" else -1) and os.path.exists(file_path):
            # Remember the folder so next time starts there.
            self.current_config["save_folder"] = os.path.dirname(file_path)
            self.current_config["last_saved_path"] = file_path
        else:
            self.current_config["last_saved_path"] = ""
            QMessageBox.warning(self, "Save failed",
                                f"Could not save the screenshot to:\n{file_path}\n\n"
                                "Check that the folder exists and you can write to it.")

    def open_settings(self):
        if self.on_open_settings:
            self.on_open_settings()
        self.close()

    def remove_saved_ratio(self):
        text = self.toolbar.combo_saved.currentText()
        if text and text in self.saved_ratios:
            self.saved_ratios.remove(text)
            
            self.toolbar.combo_saved.blockSignals(True)
            idx = self.toolbar.combo_saved.findText(text)
            if idx >= 0:
                self.toolbar.combo_saved.removeItem(idx)
            self.toolbar.combo_saved.blockSignals(False)
            
            self.current_config["saved_ratios"] = self.saved_ratios
            config.save_config(self.current_config)

    def toggle_lock(self):
        self.ratio_locked = not self.ratio_locked
        if self.ratio_locked and not self.selection.isEmpty():
            self.custom_ratio = self.selection.width() / self.selection.height()
        self.update_toolbar_ui()
        self.update()

    def toggle_mode(self):
        self.save_mode = not self.save_mode
        self.update_toolbar_ui()
        
    def toggle_snap(self):
        self.snapping_enabled = not self.snapping_enabled
        self.update_toolbar_ui()

    def update_toolbar_ui(self):
        if self.ratio_locked:
            self.toolbar.btn_lock.setText("🔒 Ratio: Locked")
            self.toolbar.btn_lock.setStyleSheet("QPushButton { color: white; font-weight: bold; background-color: #d9534f; border: none; padding: 6px 12px; border-radius: 4px; } QPushButton:hover { background-color: #c9302c; }")
            self.toolbar.ratio_x_input.setEnabled(True)
            self.toolbar.ratio_y_input.setEnabled(True)
            self.toolbar.combo_saved.setEnabled(True)
            self.toolbar.btn_swap.setEnabled(True)
        else:
            self.toolbar.btn_lock.setText("🔓 Ratio: Unlocked")
            self.toolbar.btn_lock.setStyleSheet("QPushButton { color: white; font-weight: bold; background-color: #444; border: none; padding: 6px 12px; border-radius: 4px; } QPushButton:hover { background-color: #666; }")
            self.toolbar.ratio_x_input.setEnabled(False)
            self.toolbar.ratio_y_input.setEnabled(False)
            self.toolbar.combo_saved.setEnabled(False)
            self.toolbar.btn_swap.setEnabled(False)
        self.toolbar.btn_mode.setText("💾 Save File" if self.save_mode else "📋 Clipboard")
        if self.save_mode:
            where = config.get_save_folder(self.current_config)
            how = ("asks where to save (starts in " if self.current_config.get("ask_save_location", True)
                   else "saves straight to ")
            self.toolbar.btn_mode.setToolTip(f"Save File mode: {how}{where}" +
                                             (")" if how.startswith("asks") else "") +
                                             "\nChange the folder in Settings. Click to switch to Clipboard.")
        else:
            self.toolbar.btn_mode.setToolTip("Clipboard mode: Enter copies the screenshot.\nClick to switch to Save File.")
        self.toolbar.btn_snap.setText("🧲 Snap: ON" if self.snapping_enabled else "🧲 Snap: OFF")

    def position_toolbar(self):
        if self.selection.isEmpty():
            self.toolbar.hide()
        else:
            self.toolbar.adjustSize()
            tw = self.toolbar.width()
            th = self.toolbar.height()
            
            x = self.selection.center().x() - (tw // 2)
            
            # Map center to global coordinates to find the correct screen
            global_center = self.mapToGlobal(self.selection.center())
            screen = QApplication.screenAt(global_center)
            if screen:
                # Translate global screen geometry to local widget coordinates
                geom = screen.geometry().translated(-self.geometry().topLeft())
            else:
                geom = self.rect()
            
            if x < geom.left() + 5: x = geom.left() + 5
            elif x + tw > geom.right() - 5: x = geom.right() - tw - 5
            
            y = self.selection.bottom() + 15
            
            if y + th > geom.bottom() - 5:
                y = self.selection.top() - th - 15
                if y < geom.top() + 5:
                    y = self.selection.bottom() - th - 15
                    if y < geom.top() + 5:
                        y = geom.top() + 15
                        
            self.toolbar.move(x, y)
            self.toolbar.show()

    def paintEvent(self, event):
        painter = QPainter(self)
        
        painter.drawPixmap(0, 0, self.full_pixmap)
        
        if self.current_config.get("show_overlay", True):
            dim_color = QColor(0, 0, 0, 150)
            painter.fillRect(self.rect(), dim_color)
        
        intersected = self.selection.intersected(self.rect())
        if not intersected.isEmpty():
            painter.drawPixmap(intersected.topLeft(), self.full_pixmap, self._pixmap_rect(intersected))
            
            pen = QPen(QColor(0, 150, 255), 4)
            painter.setPen(pen)
            painter.drawRect(self.selection.adjusted(2, 2, -2, -2))

    def get_drag_region(self, pos):
        if self.selection.isEmpty():
            return DragRegion.NONE
            
        r = self.selection
        m = self.resize_margin
        
        if QRect(r.topLeft() - QPoint(m, m), r.topLeft() + QPoint(m, m)).contains(pos): return DragRegion.TOP_LEFT
        if QRect(r.topRight() - QPoint(m, m), r.topRight() + QPoint(m, m)).contains(pos): return DragRegion.TOP_RIGHT
        if QRect(r.bottomLeft() - QPoint(m, m), r.bottomLeft() + QPoint(m, m)).contains(pos): return DragRegion.BOTTOM_LEFT
        if QRect(r.bottomRight() - QPoint(m, m), r.bottomRight() + QPoint(m, m)).contains(pos): return DragRegion.BOTTOM_RIGHT
        
        if QRect(r.left() - m, r.top(), m*2, r.height()).contains(pos): return DragRegion.LEFT
        if QRect(r.right() - m, r.top(), m*2, r.height()).contains(pos): return DragRegion.RIGHT
        if QRect(r.left(), r.top() - m, r.width(), m*2).contains(pos): return DragRegion.TOP
        if QRect(r.left(), r.bottom() - m, r.width(), m*2).contains(pos): return DragRegion.BOTTOM
        
        if r.contains(pos):
            return DragRegion.INSIDE
            
        return DragRegion.NONE

    def set_cursor_for_region(self, region):
        if region in (DragRegion.TOP_LEFT, DragRegion.BOTTOM_RIGHT):
            self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        elif region in (DragRegion.TOP_RIGHT, DragRegion.BOTTOM_LEFT):
            self.setCursor(Qt.CursorShape.SizeBDiagCursor)
        elif region in (DragRegion.LEFT, DragRegion.RIGHT):
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        elif region in (DragRegion.TOP, DragRegion.BOTTOM):
            self.setCursor(Qt.CursorShape.SizeVerCursor)
        elif region == DragRegion.INSIDE:
            self.setCursor(Qt.CursorShape.SizeAllCursor)
        else:
            self.setCursor(Qt.CursorShape.CrossCursor)

    def enforce_aspect_ratio_drawing(self, rect, anchor_point):
        if not self.ratio_locked:
            return rect
            
        ratio = self.custom_ratio
        w = rect.width()
        h = rect.height()
        
        if w == 0 or h == 0:
            return rect
            
        new_w = w
        new_h = int(w / ratio)
        
        new_rect = QRect(rect.x(), rect.y(), new_w, new_h)
        if anchor_point:
            if anchor_point.x() > rect.x(): 
                new_rect.moveRight(rect.right())
            if anchor_point.y() > rect.y(): 
                new_rect.moveBottom(rect.bottom())
                
        return new_rect

    def snap_pos(self, pos, region=DragRegion.NONE, start_point=None):
        if not self.snapping_enabled:
            return pos
            
        snap_dist = 20
        best_dx = snap_dist
        best_dy = snap_dist
        snapped_x = pos.x()
        snapped_y = pos.y()
        
        check_left = False
        check_right = False
        check_top = False
        check_bottom = False
        
        if region != DragRegion.NONE and region != DragRegion.INSIDE:
            if region in (DragRegion.LEFT, DragRegion.TOP_LEFT, DragRegion.BOTTOM_LEFT): check_left = True
            elif region in (DragRegion.RIGHT, DragRegion.TOP_RIGHT, DragRegion.BOTTOM_RIGHT): check_right = True
            
            if region in (DragRegion.TOP, DragRegion.TOP_LEFT, DragRegion.TOP_RIGHT): check_top = True
            elif region in (DragRegion.BOTTOM, DragRegion.BOTTOM_LEFT, DragRegion.BOTTOM_RIGHT): check_bottom = True
        elif start_point is not None:
            if pos.x() > start_point.x(): check_right = True
            else: check_left = True
            
            if pos.y() > start_point.y(): check_bottom = True
            else: check_top = True
        else:
            check_left = check_right = check_top = check_bottom = True
        
        for screen in QApplication.screens():
            geom = screen.geometry().translated(-self.geometry().topLeft())
            
            if check_left:
                d = abs(pos.x() - geom.left())
                if d < best_dx:
                    best_dx = d
                    snapped_x = geom.left()
            if check_right:
                d = abs(pos.x() - geom.right())
                if d < best_dx:
                    best_dx = d
                    snapped_x = geom.right()
                    
            if check_top:
                d = abs(pos.y() - geom.top())
                if d < best_dy:
                    best_dy = d
                    snapped_y = geom.top()
            if check_bottom:
                d = abs(pos.y() - geom.bottom())
                if d < best_dy:
                    best_dy = d
                    snapped_y = geom.bottom()
            
        return QPoint(snapped_x, snapped_y)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self.toolbar.geometry().contains(event.pos()) and self.toolbar.isVisible():
                return
                
            pos = event.pos()
            self.start_point = pos
            self.active_drag_region = self.get_drag_region(pos)
            
            if self.active_drag_region == DragRegion.NONE:
                self.is_drawing = True
                self.selection = QRect()
            else:
                self.drag_start_selection = QRect(self.selection)
                
            self.update()

    def mouseMoveEvent(self, event):
        pos = self.snap_pos(event.pos(), self.active_drag_region, self.start_point if self.is_drawing else None)
        
        if event.buttons() == Qt.MouseButton.NoButton:
            region = self.get_drag_region(event.pos())
            self.set_cursor_for_region(region)
            return
            
        if self.is_drawing:
            raw_rect = QRect(self.start_point, pos).normalized()
            self.selection = self.enforce_aspect_ratio_drawing(raw_rect, self.start_point).intersected(self.rect())
            self.position_toolbar()
            self.update()
            
        elif self.active_drag_region != DragRegion.NONE:
            r = QRect(self.drag_start_selection)
            
            if self.active_drag_region == DragRegion.INSIDE:
                raw_pos = event.pos()
                dx = raw_pos.x() - self.start_point.x()
                dy = raw_pos.y() - self.start_point.y()
                
                new_rect = r.translated(dx, dy)
                
                if self.snapping_enabled:
                    snap_dist = 20
                    best_dx = snap_dist
                    best_dy = snap_dist
                    
                    target_dx = 0
                    target_dy = 0
                    
                    for screen in QApplication.screens():
                        geom = screen.geometry().translated(-self.geometry().topLeft())
                        
                        dl_l = abs(new_rect.left() - geom.left())
                        if dl_l < best_dx:
                            best_dx = dl_l
                            target_dx = geom.left() - new_rect.left()
                            
                        dr_r = abs(new_rect.right() - geom.right())
                        if dr_r < best_dx:
                            best_dx = dr_r
                            target_dx = geom.right() - new_rect.right()
                            
                        dt_t = abs(new_rect.top() - geom.top())
                        if dt_t < best_dy:
                            best_dy = dt_t
                            target_dy = geom.top() - new_rect.top()
                            
                        db_b = abs(new_rect.bottom() - geom.bottom())
                        if db_b < best_dy:
                            best_dy = db_b
                            target_dy = geom.bottom() - new_rect.bottom()
                            
                    if best_dx < snap_dist:
                        new_rect.translate(target_dx, 0)
                    if best_dy < snap_dist:
                        new_rect.translate(0, target_dy)
                        
                if new_rect.left() < self.rect().left(): new_rect.moveLeft(self.rect().left())
                if new_rect.right() > self.rect().right(): new_rect.moveRight(self.rect().right())
                if new_rect.top() < self.rect().top(): new_rect.moveTop(self.rect().top())
                if new_rect.bottom() > self.rect().bottom(): new_rect.moveBottom(self.rect().bottom())
                self.selection = new_rect
            else:
                if not self.ratio_locked:
                    if self.active_drag_region == DragRegion.TOP_LEFT: r.setTopLeft(pos)
                    elif self.active_drag_region == DragRegion.TOP_RIGHT: r.setTopRight(pos)
                    elif self.active_drag_region == DragRegion.BOTTOM_LEFT: r.setBottomLeft(pos)
                    elif self.active_drag_region == DragRegion.BOTTOM_RIGHT: r.setBottomRight(pos)
                    elif self.active_drag_region == DragRegion.LEFT: r.setLeft(pos.x())
                    elif self.active_drag_region == DragRegion.RIGHT: r.setRight(pos.x())
                    elif self.active_drag_region == DragRegion.TOP: r.setTop(pos.y())
                    elif self.active_drag_region == DragRegion.BOTTOM: r.setBottom(pos.y())
                else:
                    ratio = self.custom_ratio
                    if self.active_drag_region == DragRegion.TOP_LEFT:
                        w = r.right() - pos.x()
                        h = int(w / ratio)
                        r.setLeft(r.right() - w)
                        r.setTop(r.bottom() - h)
                    elif self.active_drag_region == DragRegion.BOTTOM_RIGHT:
                        w = pos.x() - r.left()
                        h = int(w / ratio)
                        r.setRight(r.left() + w)
                        r.setBottom(r.top() + h)
                    elif self.active_drag_region == DragRegion.TOP_RIGHT:
                        w = pos.x() - r.left()
                        h = int(w / ratio)
                        r.setRight(r.left() + w)
                        r.setTop(r.bottom() - h)
                    elif self.active_drag_region == DragRegion.BOTTOM_LEFT:
                        w = r.right() - pos.x()
                        h = int(w / ratio)
                        r.setLeft(r.right() - w)
                        r.setBottom(r.top() + h)
                    elif self.active_drag_region in (DragRegion.LEFT, DragRegion.RIGHT):
                        if self.active_drag_region == DragRegion.LEFT:
                            w = r.right() - pos.x()
                            r.setLeft(r.right() - w)
                        else:
                            w = pos.x() - r.left()
                            r.setRight(r.left() + w)
                        h = int(w / ratio)
                        cy = r.center().y()
                        r.setTop(int(cy - h/2))
                        r.setBottom(int(cy + h/2))
                    elif self.active_drag_region in (DragRegion.TOP, DragRegion.BOTTOM):
                        if self.active_drag_region == DragRegion.TOP:
                            h = r.bottom() - pos.y()
                            r.setTop(r.bottom() - h)
                        else:
                            h = pos.y() - r.top()
                            r.setBottom(r.top() + h)
                        w = int(h * ratio)
                        cx = r.center().x()
                        r.setLeft(int(cx - w/2))
                        r.setRight(int(cx + w/2))
                        
                self.selection = r.normalized().intersected(self.rect())
                
            self.position_toolbar()
            self.update()
            
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_drawing = False
            self.active_drag_region = DragRegion.NONE

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Enter or event.key() == Qt.Key.Key_Return:
            self.execute_capture()
        elif event.key() == Qt.Key.Key_Escape:
            self.close()

    def closeEvent(self, event):
        self._finished = True
        if self.on_cancel:
            self.on_cancel()
        super().closeEvent(event)
