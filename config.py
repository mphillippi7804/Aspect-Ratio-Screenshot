"""
Configuration Management Module

This module handles the loading, saving, and defaults for the user settings.
It stores the configuration file in the user's AppData directory to ensure
persistence across application restarts without requiring admin rights.
"""

import os
import json
import copy

APP_NAME = "AspectRatioScreenshot"
CONFIG_FILE = "config.json"

# Common aspect ratios shown in the dropdown, with a short note on where each is used
# (shown as a tooltip). Landscape first, then square, then portrait.
COMMON_RATIOS = [
    ("16:9",    "Widescreen: HD/4K video, YouTube, most monitors and TVs"),
    ("16:10",   "Laptop and productivity monitors (1920x1200, MacBook)"),
    ("21:9",    "Ultrawide monitors (2560x1080, 3440x1440)"),
    ("32:9",    "Super-ultrawide monitors (5120x1440)"),
    ("4:3",     "Classic monitors and TV, iPad, presentations"),
    ("3:2",     "Camera photos (DSLR/mirrorless), Surface laptops, 4x6 prints"),
    ("5:4",     "Older monitors (1280x1024), 8x10 prints"),
    ("191:100", "1.91:1 link previews, Facebook / LinkedIn / X post images"),
    ("37:20",   "1.85:1 widescreen cinema"),
    ("2:1",     "Univisium film, X (Twitter) in-feed images"),
    ("12:5",    "2.40:1 anamorphic / CinemaScope"),
    ("3:1",     "X (Twitter) header"),
    ("4:1",     "LinkedIn banner"),
    ("1:1",     "Square: Instagram post, profile pictures"),
    ("4:5",     "Portrait: Instagram / Facebook portrait post"),
    ("3:4",     "Portrait tablet, portrait photos"),
    ("2:3",     "Portrait photos, Pinterest pins"),
    ("9:16",    "Vertical video: phone screens, Stories, Reels, TikTok, Shorts"),
]
COMMON_RATIO_DESCRIPTIONS = dict(COMMON_RATIOS)

DEFAULT_CONFIG = {
    "ratio_x": 16,
    "ratio_y": 9,
    "ratio_locked": True,
    "custom_ratio": 16/9,
    "save_mode": False,
    "run_in_background": False,      # keep running in the tray when the window is closed
    "main_window_hotkey": "",        # Qt PortableText, e.g. "Ctrl+Alt+S" ("" = none)
    "show_overlay": True,            # dim the screen outside the selection while selecting
    "save_folder": "",               # where screenshots are saved ("" = Pictures\Screenshots)
    "ask_save_location": True,       # True: Save As window each time; False: save straight to save_folder
    "snapping_enabled": True,
    "saved_ratios": [r for r, _ in COMMON_RATIOS],
    "common_ratios_added": True,
    "last_x": -1,
    "last_y": -1,
    "last_width": 0,
    "last_height": 0
}

def pictures_folder():
    """The real Pictures folder. On Windows this follows OneDrive/folder redirection
    (e.g. C:\\Users\\you\\OneDrive\\Pictures), which a hard-coded ~/Pictures misses."""
    try:
        from PyQt6.QtCore import QStandardPaths
        path = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation)
        if path and os.path.isdir(path):
            return os.path.normpath(path)
    except Exception:
        pass
    path = os.path.join(os.path.expanduser("~"), "Pictures")
    return path if os.path.isdir(path) else os.path.expanduser("~")


def default_save_folder():
    """Pictures\\Screenshots if it exists, otherwise Pictures."""
    pictures = pictures_folder()
    screenshots = os.path.join(pictures, "Screenshots")
    return screenshots if os.path.isdir(screenshots) else pictures


def get_save_folder(cfg):
    folder = cfg.get("save_folder") or ""
    return folder if folder and os.path.isdir(folder) else default_save_folder()


def get_config_dir():
    appdata = os.getenv('APPDATA')
    if not appdata:
        appdata = os.path.expanduser("~")
    return os.path.join(appdata, APP_NAME)

def get_config_path():
    return os.path.join(get_config_dir(), CONFIG_FILE)

def load_config():
    path = get_config_path()
    if not os.path.exists(path):
        return copy.deepcopy(DEFAULT_CONFIG)
    
    try:
        with open(path, 'r') as f:
            data = json.load(f)
            config = copy.deepcopy(DEFAULT_CONFIG)
            config.update(data)
            # One-time upgrade for configs from older versions: add the common ratios
            # (keeping the user's own custom ratios after them). Done only once, so a
            # ratio the user later removes does not come back.
            if not data.get("common_ratios_added"):
                common = [r for r, _ in COMMON_RATIOS]
                extras = [r for r in config.get("saved_ratios", []) if r not in common]
                config["saved_ratios"] = common + extras
                config["common_ratios_added"] = True
                save_config(config)
            return config
    except Exception as e:
        print(f"Failed to load config: {e}")
        return copy.deepcopy(DEFAULT_CONFIG)

def save_config(config):
    path = get_config_path()
    config_dir = get_config_dir()
    
    try:
        if not os.path.exists(config_dir):
            os.makedirs(config_dir)
            
        with open(path, 'w') as f:
            json.dump(config, f, indent=4)
    except Exception as e:
        print(f"Failed to save config: {e}")
