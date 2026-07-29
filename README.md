# Aspect Ratio Screenshot

A powerful, multi-monitor screenshot utility for Windows that allows you to easily capture regions of your screen with locked aspect ratios (e.g., 16:9, 4:3, 1:1, or any custom ratio). 

Unlike standard snipping tools, this app lets you mathematically lock the proportions of your selection box, making it perfect for capturing images for social media, presentations, or any format with strict ratio requirements.

## Features
- **Perfect Aspect Ratio Locking:** Select a region on your screen and the tool automatically enforces your chosen aspect ratio.
- **Dynamic Floating Toolbar:** Control everything directly from the overlay. Type in custom ratios (like 21:9) and watch the selection box resize in real-time.
- **Smart Edge Snapping:** Automatically snaps your selection box to monitor edges. Seamlessly handles complex multi-monitor setups with different resolutions and alignments.
- **Clipboard or File Save:** Copy your screenshot directly to the clipboard for instant pasting, or save it as a PNG/JPG.
- **Auto-Save Custom Ratios:** Any custom ratio you capture is permanently saved to a convenient dropdown menu.
- **Portable & Lightweight:** Can run as a standalone `.exe` without requiring an installation or admin privileges.
- **System Tray Integration:** Runs quietly in the background. Access settings, version info, or exit via the system tray.

## Requirements
- Windows 10/11
- Python 3.x (if running from source)
- Dependencies: `PyQt6`, `pynput`

## Running from Source
1. Clone the repository.
2. Install the requirements:
   ```cmd
   pip install PyQt6 pynput
   ```
3. Run the application:
   ```cmd
   python main.py
   ```

## Building the Executable (Portable)
You can compile the application into a single, standalone `.exe` file that can be distributed to anyone without them needing to install Python.
```cmd
pip install pyinstaller
python -m PyInstaller --noconsole --onefile --windowed --name "AspectRatioScreenshot" main.py
```
The compiled program will be located in the `dist/` folder.

## Usage
1. Run the application. An icon will appear in your system tray.
2. Press `PrintScreen` (or your configured shortcut) to activate the overlay.
3. Click and drag to select an area. 
4. Drag the corners or edges to resize your selection. The aspect ratio is mathematically locked.
5. Use the floating toolbar to change ratios on the fly, or lock/unlock the ratio for freeform selection.
6. Press `Enter` to capture, or `Esc` to cancel.

## Architecture
- `main.py`: The entry point. Handles the system tray icon, global keyboard hooks (listening for PrintScreen), and launching the overlay.
- `overlay.py`: The core UI and logic for the screen-dimming overlay, drawing the selection box, resizing geometry, handling multi-monitor math, and the floating toolbar.
- `settings.py`: The UI for the Settings dialog (accessible via the tray icon).
- `config.py`: Manages saving and loading user preferences (like saved ratios, last used position, etc.) to the local AppData folder.

## License
MIT License
