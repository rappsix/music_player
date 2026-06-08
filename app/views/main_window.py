import json

from PySide6.QtCore import QByteArray, QTimer, Signal
from PySide6.QtGui import QColor, QCursor
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.core.theme import ThemeColors, ThemeManager
from app.core.utils import TRACKS_MIME_TYPE
from app.services.settings_storage import SettingsStorage
from app.viewmodels.playlists_viewmodel import PlaylistsViewModel
from app.viewmodels.radio_viewmodel import RadioViewModel
from app.viewmodels.yandex_viewmodel import YandexViewModel
from app.views.library_view import LibraryView
from app.views.playback_bar import PlaybackBar
from app.views.playlists_view import PlaylistsView
from app.views.queue_view import QueueView
from app.views.radio_view import RadioView
from app.views.yandex_view import YandexView

class _NavDropButton(QPushButton):

    paths_dropped = Signal(list)

    def __init__(self, text: str):
        super().__init__(text)
        self.setCheckable(True)
        self.setAcceptDrops(True)
        self._base_style = ""
        self._hover_drop_style = ""

    def set_styles(self, base: str, hover_drop: str):
        self._base_style = base
        self._hover_drop_style = hover_drop
        self.setStyleSheet(base)

    def dragEnterEvent(self, event):
        if event.mimeData().hasFormat(TRACKS_MIME_TYPE):
            self.setStyleSheet(self._hover_drop_style)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self.setStyleSheet(self._base_style)
        super().dragLeaveEvent(event)

    def dragMoveEvent(self, event):
        if event.mimeData().hasFormat(TRACKS_MIME_TYPE):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        self.setStyleSheet(self._base_style)
        if event.mimeData().hasFormat(TRACKS_MIME_TYPE):
            try:
                raw = bytes(event.mimeData().data(TRACKS_MIME_TYPE)).decode("utf-8")
                paths = json.loads(raw)
                if isinstance(paths, list):
                    self.paths_dropped.emit([str(p) for p in paths])
            except (ValueError, UnicodeDecodeError):
                pass
            event.acceptProposedAction()
        else:
            event.ignore()

def _sidebar_style(c: ThemeColors) -> str:
    return f"""
        QFrame#Sidebar {{
            background-color: {c.bg_sidebar};
            border-right: 1px solid {c.border};
        }}
    """

def _sidebar_title_style(c: ThemeColors) -> str:
    return f"""
        QLabel {{
            color: {c.text_primary};
            font-size: 20px;
            font-weight: 700;
            letter-spacing: 1px;
            padding: 4px 0px 2px 0px;
            background: transparent;
        }}
    """

def _sidebar_subtitle_style(c: ThemeColors) -> str:
    return f"""
        QLabel {{
            color: {c.accent};
            font-size: 11px;
            font-weight: 500;
            letter-spacing: 2px;
            padding-bottom: 12px;
            background: transparent;
        }}
    """

def _sidebar_divider_style(c: ThemeColors) -> str:
    return f"""
        QFrame {{
            background-color: {c.border};
            border: none;
            max-height: 1px;
        }}
    """

def _nav_section_style(c: ThemeColors) -> str:
    return (
        f"color: {c.text_muted}; font-size: 10px; font-weight: 600; "
        f"letter-spacing: 1.5px; padding: 16px 0px 4px 4px; background: transparent;"
    )

def _nav_button_style(c: ThemeColors) -> str:
    return f"""
        QPushButton {{
            background-color: transparent;
            color: {c.text_muted};
            border: none;
            border-radius: 8px;
            padding: 10px 16px;
            text-align: left;
            font-size: 14px;
            font-weight: 500;
        }}
        QPushButton:hover {{
            background-color: {c.bg_hover};
            color: {c.text_primary};
        }}
        QPushButton:pressed {{
            background-color: {c.accent};
            color: #ffffff;
        }}
        QPushButton:checked {{
            background-color: {c.bg_hover};
            color: {c.accent};
            font-weight: 600;
        }}
    """

def _theme_button_style(c: ThemeColors) -> str:
    return f"""
        QPushButton {{
            background-color: transparent;
            color: {c.text_muted};
            border: 1px solid {c.border};
            border-radius: 8px;
            padding: 8px 12px;
            font-size: 12px;
            font-weight: 500;
            text-align: left;
        }}
        QPushButton:hover {{
            background-color: {c.bg_hover};
            color: {c.text_primary};
            border-color: {c.accent};
        }}
        QPushButton:pressed {{
            background-color: {c.accent};
            color: #ffffff;
            border-color: {c.accent};
        }}
    """

def _nav_button_drop_style(c: ThemeColors) -> str:
    return f"""
        QPushButton {{
            background-color: {c.accent};
            color: #ffffff;
            border: none;
            border-radius: 8px;
            padding: 10px 16px;
            text-align: left;
            font-size: 14px;
            font-weight: 600;
        }}
    """

def _main_window_style(c: ThemeColors) -> str:
    return f"""
        QMainWindow {{
            background-color: {c.bg_deep};
        }}
        QWidget {{
            color: {c.text_primary};
            font-family: "Segoe UI", "SF Pro Display", "Helvetica Neue", Arial, sans-serif;
        }}
    """

def _central_widget_style(c: ThemeColors) -> str:
    return f"QWidget#CentralWidget {{ background-color: {c.bg_deep}; }}"

def _top_area_style(c: ThemeColors) -> str:
    return f"background-color: {c.bg_deep};"

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self._theme = ThemeManager.instance()
        self._settings = SettingsStorage()

        self.setWindowTitle("Music Player")
        self.resize(1200, 800)

        central_widget = QWidget()
        central_widget.setObjectName("CentralWidget")
        self.setCentralWidget(central_widget)

        root_layout = QVBoxLayout()
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        central_widget.setLayout(root_layout)

        self._top_area = QWidget()
        top_layout = QHBoxLayout()
        top_layout.setContentsMargins(0, 0, 0, 0)
        top_layout.setSpacing(0)
        self._top_area.setLayout(top_layout)

        self._sidebar = QFrame()
        self._sidebar.setObjectName("Sidebar")
        self._sidebar.setFixedWidth(220)
        self._sidebar.setFrameShape(QFrame.NoFrame)

        sidebar_layout = QVBoxLayout()
        sidebar_layout.setContentsMargins(16, 24, 16, 24)
        sidebar_layout.setSpacing(4)
        self._sidebar.setLayout(sidebar_layout)

        self._sidebar_title = QLabel("MUSIC")
        self._sidebar_tag = QLabel("PLAYER")

        self._divider = QFrame()
        self._divider.setFrameShape(QFrame.HLine)
        self._divider.setFixedHeight(1)

        self._nav_section = QLabel("НАВИГАЦИЯ")

        self._library_button = QPushButton("  Библиотека")
        self._library_button.setCheckable(True)
        self._library_button.setChecked(True)

        self._playlists_button = _NavDropButton("  Плейлисты")

        self._queue_button = _NavDropButton("  Очередь")

        self._radio_button = QPushButton("  Радио")
        self._radio_button.setCheckable(True)

        self._yandex_button = QPushButton("  Яндекс Музыка")
        self._yandex_button.setCheckable(True)

        self._nav_buttons = [
            self._library_button,
            self._playlists_button,
            self._queue_button,
            self._radio_button,
            self._yandex_button,
        ]

        self._settings_section = QLabel("НАСТРОЙКИ")
        self._theme_button = QPushButton()

        sidebar_layout.addWidget(self._sidebar_title)
        sidebar_layout.addWidget(self._sidebar_tag)
        sidebar_layout.addWidget(self._divider)
        sidebar_layout.addWidget(self._nav_section)
        sidebar_layout.addWidget(self._library_button)
        sidebar_layout.addWidget(self._playlists_button)
        sidebar_layout.addWidget(self._queue_button)
        sidebar_layout.addWidget(self._radio_button)
        sidebar_layout.addWidget(self._yandex_button)
        sidebar_layout.addStretch()
        sidebar_layout.addWidget(self._settings_section)
        sidebar_layout.addWidget(self._theme_button)

        self.library_view = LibraryView()
        self.playback_bar = PlaybackBar()

        self._playback_vm = self.playback_bar.view_model

        self._playlists_vm = PlaylistsViewModel(self.library_view.view_model, parent=self)
        self.playlists_view = PlaylistsView(self._playlists_vm, self._playback_vm)
        self.queue_view = QueueView(self._playback_vm, self.library_view.view_model)

        self._radio_vm = RadioViewModel(self._playback_vm, parent=self)
        self.radio_view = RadioView(self._radio_vm)

        self._yandex_vm = YandexViewModel(self._playback_vm, parent=self)
        self.yandex_view = YandexView(self._yandex_vm)

        self.library_view.set_playback_vm(self._playback_vm)
        self.library_view.set_playlists_vm(self._playlists_vm)

        self._content_stack = QStackedWidget()
        self._content_stack.addWidget(self.library_view)
        self._content_stack.addWidget(self.playlists_view)
        self._content_stack.addWidget(self.queue_view)
        self._content_stack.addWidget(self.radio_view)
        self._content_stack.addWidget(self.yandex_view)

        self.playback_bar.track_changed.connect(self.library_view.set_current_track)

        self.library_view.track_activated.connect(self._on_library_track_activated)

        self.library_view.view_model_loaded = None

        top_layout.addWidget(self._sidebar)
        top_layout.addWidget(self._content_stack)

        root_layout.addWidget(self._top_area)
        root_layout.addWidget(self.playback_bar)

        self._library_button.clicked.connect(lambda: self._show_page(0))
        self._playlists_button.clicked.connect(lambda: self._show_page(1))
        self._queue_button.clicked.connect(lambda: self._show_page(2))
        self._radio_button.clicked.connect(lambda: self._show_page(3))
        self._yandex_button.clicked.connect(lambda: self._show_page(4))

        self._theme_button.clicked.connect(self._on_theme_toggle)

        self.library_view.folder_loaded.connect(self._on_folder_loaded)

        self._queue_button.paths_dropped.connect(self._on_drop_to_queue)
        self._playlists_button.paths_dropped.connect(self._on_drop_to_playlists)

        last_folder = self._settings.get("last_folder")
        if last_folder:
            self.library_view.restore_folder(last_folder)

        self.apply_theme(self._theme.colors)

        self._theme.theme_changed.connect(self.apply_theme)

    def _show_page(self, index: int):
        self._content_stack.setCurrentIndex(index)
        for i, btn in enumerate(self._nav_buttons):
            btn.setChecked(i == index)

    def _on_library_track_activated(self, tracks, index: int):
        if not (0 <= index < len(tracks)):
            return
        self._playback_vm.set_playlist(tracks, index)
        self._playback_vm.play_track_at_index(index)

    def _on_folder_loaded(self, folder_path: str):

        self._settings.set("last_folder", folder_path)

        selected = self._playlists_vm.selected_playlist
        self._playlists_vm.selected_playlist_changed.emit(selected)

    def _on_theme_toggle(self):
        self._theme.toggle()

    def _on_drop_to_queue(self, paths: list):
        by_path = {str(t.path): t for t in self.library_view.view_model.tracks}
        tracks = [by_path[p] for p in paths if p in by_path]
        if tracks:
            self._playback_vm.enqueue_many(tracks)
            self._show_page(2)

    def _on_drop_to_playlists(self, paths: list):
        QTimer.singleShot(0, lambda: self._pick_playlist_for_paths(paths))

    def _pick_playlist_for_paths(self, paths: list):
        playlists = self._playlists_vm.playlists
        if not playlists:
            name, ok = QInputDialog.getText(
                self, "Новый плейлист", "Название:", text="Мой плейлист"
            )
            if ok and name.strip():
                pl = self._playlists_vm.create_playlist(name.strip())
                self._playlists_vm.add_tracks_to_playlist(pl.id, paths)
                self._show_page(1)
            return

        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { color: #1a1a1a; background-color: #ffffff; border: 1px solid #cccccc; }"
            "QMenu::item:selected { background-color: #e8e0ff; color: #1a1a1a; }"
            "QMenu::separator { background-color: #e0e0e0; height: 1px; margin: 4px 8px; }"
        )
        actions = {}
        for pl in playlists:
            act = menu.addAction(pl.name)
            actions[id(act)] = pl.id
        menu.addSeparator()
        new_act = menu.addAction("＋ Создать новый плейлист…")

        chosen = menu.exec(QCursor.pos())
        if chosen is None:
            return
        if chosen is new_act:
            name, ok = QInputDialog.getText(
                self, "Новый плейлист", "Название:", text="Мой плейлист"
            )
            if ok and name.strip():
                pl = self._playlists_vm.create_playlist(name.strip())
                self._playlists_vm.add_tracks_to_playlist(pl.id, paths)
                self._show_page(1)
        else:
            playlist_id = actions.get(id(chosen))
            if playlist_id:
                self._playlists_vm.add_tracks_to_playlist(playlist_id, paths)
                self._show_page(1)

    def apply_theme(self, colors: ThemeColors):
        c = colors

        self.setStyleSheet(_main_window_style(c))
        self.centralWidget().setStyleSheet(_central_widget_style(c))
        self._top_area.setStyleSheet(_top_area_style(c))

        self._sidebar.setStyleSheet(_sidebar_style(c))
        self._sidebar_title.setStyleSheet(_sidebar_title_style(c))
        self._sidebar_tag.setStyleSheet(_sidebar_subtitle_style(c))
        self._divider.setStyleSheet(_sidebar_divider_style(c))

        self._nav_section.setStyleSheet(_nav_section_style(c))
        self._settings_section.setStyleSheet(
            f"color: {c.text_muted}; font-size: 10px; font-weight: 600; "
            f"letter-spacing: 1.5px; padding: 12px 0px 4px 4px; background: transparent;"
        )

        nav_style = _nav_button_style(c)
        drop_style = _nav_button_drop_style(c)
        for btn in self._nav_buttons:
            if isinstance(btn, _NavDropButton):
                btn.set_styles(nav_style, drop_style)
            else:
                btn.setStyleSheet(nav_style)

        self._theme_button.setStyleSheet(_theme_button_style(c))
        icon = "☾" if c.name == "dark" else "☀"
        label = "Светлая тема" if c.name == "dark" else "Тёмная тема"
        self._theme_button.setText(f"  {icon}  {label}")

        self.library_view.apply_theme(c)
        self.playlists_view.apply_theme(c)
        self.queue_view.apply_theme(c)
        self.radio_view.apply_theme(c)
        self.yandex_view.apply_theme(c)
        self.playback_bar.apply_theme(c)
