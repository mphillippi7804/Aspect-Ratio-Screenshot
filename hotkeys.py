"""
Hotkey helpers

Converts a key combination recorded in the Qt settings UI (QKeySequence) into the
string format pynput's HotKey understands (e.g. "<ctrl>+<alt>+s"), and checks that
the combination is usable as a global shortcut.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence

_SPECIAL_KEYS = {
    Qt.Key.Key_Space: "<space>", Qt.Key.Key_Tab: "<tab>", Qt.Key.Key_Backspace: "<backspace>",
    Qt.Key.Key_Return: "<enter>", Qt.Key.Key_Enter: "<enter>", Qt.Key.Key_Escape: "<esc>",
    Qt.Key.Key_Insert: "<insert>", Qt.Key.Key_Delete: "<delete>", Qt.Key.Key_Home: "<home>",
    Qt.Key.Key_End: "<end>", Qt.Key.Key_PageUp: "<page_up>", Qt.Key.Key_PageDown: "<page_down>",
    Qt.Key.Key_Left: "<left>", Qt.Key.Key_Right: "<right>", Qt.Key.Key_Up: "<up>",
    Qt.Key.Key_Down: "<down>", Qt.Key.Key_Pause: "<pause>", Qt.Key.Key_ScrollLock: "<scroll_lock>",
    Qt.Key.Key_Print: "<print_screen>", Qt.Key.Key_Menu: "<menu>",
}
_MODIFIER_KEYS = {Qt.Key.Key_Control, Qt.Key.Key_Alt, Qt.Key.Key_Shift, Qt.Key.Key_Meta,
                  Qt.Key.Key_AltGr}
# Keys the app already uses (PrintScreen opens the overlay; Enter/Escape capture/cancel).
_RESERVED = {"<print_screen>", "<enter>", "<esc>"}


def qt_to_pynput(portable_text):
    """Return (pynput_string, error). Exactly one of them is None."""
    if not portable_text:
        return None, None
    seq = QKeySequence.fromString(portable_text, QKeySequence.SequenceFormat.PortableText)
    if seq.isEmpty():
        return None, "That key combination is not recognised."
    combo = seq[0]
    key = combo.key()
    mods = combo.keyboardModifiers()

    if key in _MODIFIER_KEYS:
        return None, "Add a regular key to the modifier (for example Ctrl+Alt+S)."

    parts = []
    if mods & Qt.KeyboardModifier.ControlModifier: parts.append("<ctrl>")
    if mods & Qt.KeyboardModifier.AltModifier: parts.append("<alt>")
    if mods & Qt.KeyboardModifier.ShiftModifier: parts.append("<shift>")
    if mods & Qt.KeyboardModifier.MetaModifier: parts.append("<cmd>")

    k = int(key.value)
    if Qt.Key.Key_F1.value <= k <= Qt.Key.Key_F24.value:
        name = f"<f{k - Qt.Key.Key_F1.value + 1}>"
        is_plain_char = False
    elif key in _SPECIAL_KEYS:
        name = _SPECIAL_KEYS[key]
        is_plain_char = False
    elif 0x20 < k < 0x7f:
        name = chr(k).lower()
        is_plain_char = True
    else:
        return None, "That key can't be used as a shortcut. Try a letter, number or F-key."

    if not parts and name in _RESERVED:
        return None, "PrintScreen, Enter and Escape are already used by the screenshot tool."
    if not parts and (is_plain_char or name in ("<space>", "<tab>", "<backspace>")):
        return None, "Add Ctrl, Alt or Shift, otherwise the shortcut would fire while you type."

    parts.append(name)
    return "+".join(parts), None


def display_text(portable_text):
    if not portable_text:
        return "None"
    return QKeySequence.fromString(portable_text, QKeySequence.SequenceFormat.PortableText).toString(
        QKeySequence.SequenceFormat.NativeText)
