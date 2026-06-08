from dataclasses import dataclass

from PySide6.QtCore import QObject, Signal

@dataclass
class ThemeColors:
    name: str
    bg_deep: str
    bg_sidebar: str
    bg_content: str
    bg_row_alt: str
    bg_hover: str
    bg_selected: str
    bg_panel: str
    bg_input: str
    bg_bar: str
    bg_btn: str
    bg_btn_hover: str
    accent: str
    accent_hover: str
    accent_press: str
    text_primary: str
    text_muted: str
    text_disabled: str
    border: str
    border_light: str
    track_color: str

DARK = ThemeColors(
    name="dark",
    bg_deep="#0d0d1a",
    bg_sidebar="#12122a",
    bg_content="#1a1a2e",
    bg_row_alt="#1f1f38",
    bg_hover="#252545",
    bg_selected="#2d1b69",
    bg_panel="#16162e",
    bg_input="#12122a",
    bg_bar="#12122a",
    bg_btn="#1e1e3a",
    bg_btn_hover="#2a2a50",
    accent="#7c4dff",
    accent_hover="#9c6fff",
    accent_press="#6038cc",
    text_primary="#e8e8f0",
    text_muted="#7a7a9a",
    text_disabled="#3a3a5a",
    border="#2a2a4a",
    border_light="#1e1e3a",
    track_color="#2a2a4a",
)

LIGHT = ThemeColors(
    name="light",
    bg_deep="#f0f0f8",
    bg_sidebar="#e4e4f2",
    bg_content="#ffffff",
    bg_row_alt="#f7f7fd",
    bg_hover="#eaeaf5",
    bg_selected="#ddd0ff",
    bg_panel="#f0f0fa",
    bg_input="#e8e8f5",
    bg_bar="#ececf8",
    bg_btn="#e0e0f0",
    bg_btn_hover="#d0d0e8",
    accent="#7c4dff",
    accent_hover="#9c6fff",
    accent_press="#6038cc",
    text_primary="#1a1a2e",
    text_muted="#6868a0",
    text_disabled="#b0b0cc",
    border="#c4c4dc",
    border_light="#d8d8ee",
    track_color="#c8c8e0",
)

class ThemeManager(QObject):
    theme_changed = Signal(object)

    _instance: "ThemeManager | None" = None

    @classmethod
    def instance(cls) -> "ThemeManager":
        if cls._instance is None:
            cls._instance = ThemeManager()
        return cls._instance

    def __init__(self):
        super().__init__()
        self._colors: ThemeColors = DARK

    @property
    def colors(self) -> ThemeColors:
        return self._colors

    @property
    def is_dark(self) -> bool:
        return self._colors.name == "dark"

    def toggle(self):
        self._colors = LIGHT if self.is_dark else DARK
        self.theme_changed.emit(self._colors)
