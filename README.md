First a shout out to Roel-Schmitz for creating this. I forked his repository and made some practicality tweaks.
Most of the adjustments that I have made were centered around not knowing what button is print screen for keyboards that don't have it clearly labeled.


# Aspect Ratio Screenshot

A lightweight, background-running Windows utility that allows you to take precise, locked aspect ratio screenshots. Perfect for cropping images to exact dimensions (like 16:9 for YouTube, 1:1 for Instagram, etc.) without requiring a heavy photo editor.

## Features

- **Hotkey (PrintScreen)**: Runs silently in the system tray and instantly activates on `PrintScreen`.
- **Locked Aspect Ratio**: Drag a selection box that is mathematically locked to your desired ratio (e.g. 16:9, 4:3).
- **Freeform Mode**: Unlock the ratio to capture freeform snips.
- **Magnetic Snapping**: Automatically snaps your selection box to the edges of your monitors for perfect full-screen or half-screen captures.
- **Quick Save**: Copies directly to your clipboard, or toggles to save directly to a `.png` file.
- **Customizable**: Save custom aspect ratios, set it to run on Windows boot, and more via a built-in settings UI.

## Installation

You can download the pre-compiled `.exe` file from the [Releases](#) page.
1. Download `Aspect Ratio Screenshot.exe`
2. Run it! (A pop up window will appear that allows you to directly interact with the software)

## Development & Compilation

If you wish to modify the code or compile it yourself, you need Python 3.

### Dependencies

```powershell
pip install PyQt6 pynput pyinstaller
```

### File Structure

- `main.py`: The entry point. Handles the background system tray icon, global keyboard hooks (`pynput`), and screen capturing logic.
- `overlay.py`: The core UI. Handles drawing the dark screen overlay, the crop selection rectangle, mouse drag-and-resize mathematics, and the floating toolbar.
- `settings.py`: The settings window UI for configuring auto-start, editing saved ratios, and viewing hotkeys.
- `config.py`: A utility module for safely reading and saving user preferences to `%APPDATA%`.
- `hotkeys.py`: Handles the keypress to bring the tool the active foreground.

### Building the Executable

To compile this project into a single `.exe` file that doesn't require a console window, run:

```powershell
python -m PyInstaller --noconsole --onefile --windowed --name "AspectRatioScreenshot" main.py -y
```

The compiled program will be located in the `dist/` folder.

## Usage & Hotkeys

While the app is running in the background:
- **`PrintScreen`**: Open the screenshot overlay.

While the overlay is open:
- **`Left Click & Drag`**: Draw a new selection box.
- **`Drag Edges/Corners`**: Resize the existing box.
- **`Drag Center`**: Move the box around the screen.
- **`Enter`**: Take the screenshot (copies to clipboard or saves to file).
- **`Escape`**: Cancel and close the overlay.
- **`Settings Button`**: Open the configuration menu to adjust defaults.

## License
Open Source. Feel free to fork, modify, and distribute.
