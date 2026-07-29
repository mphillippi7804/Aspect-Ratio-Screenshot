"""
Configuration Management Module

This module handles the loading, saving, and defaults for the user settings.
It stores the configuration file in the user's AppData directory to ensure
persistence across application restarts without requiring admin rights.
"""

import os
import json

APP_NAME = "AspectRatioScreenshot"
CONFIG_FILE = "config.json"

DEFAULT_CONFIG = {
    "ratio_x": 16,
    "ratio_y": 9,
    "ratio_locked": True,
    "custom_ratio": 16/9,
    "start_on_boot": False,
    "save_mode": False,
    "snapping_enabled": True,
    "saved_ratios": ["16:9", "4:3", "1:1"],
    "last_x": -1,
    "last_y": -1,
    "last_width": 0,
    "last_height": 0
}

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
        return DEFAULT_CONFIG.copy()
    
    try:
        with open(path, 'r') as f:
            data = json.load(f)
            config = DEFAULT_CONFIG.copy()
            config.update(data)
            return config
    except Exception as e:
        print(f"Failed to load config: {e}")
        return DEFAULT_CONFIG.copy()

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
