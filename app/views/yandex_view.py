from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.core.theme import ThemeColors, ThemeManager
from app.models.track import Track
from app.viewmodels.yandex_viewmodel import YandexViewModel
from app.views.library_view import _NowPlayingDelegate, _search_input_style, _table_style


def _title_style(c: ThemeColors) -> str:
    return (
        f"color: {c.text_primary}; font-size: 22px; font-weight: 700; padding-bottom: 4px;"
    )


def _status_style(c: ThemeColors) -> str:
    return f"color: {c.text_muted}; font-size: 12px; background: transparent;"


def _accent_button_style(c: ThemeColors) -> str:
    return (
        f"QPushButton {{ background-color: {c.accent}; color: #ffffff; border: none; "
        f"border-radius: 6px; padding: 6px 14px; font-size: 13px; font-weight: 600; }}"
        f"QPushButton:hover {{ background-color: {c.accent_hover}; }}"
        f"QPushButton:pressed {{ background-color: {c.accent_press}; }}"
        f"QPushButton:disabled {{ background-color: {c.bg_btn}; color: {c.text_disabled}; }}"
    )


def _secondary_button_style(c: ThemeColors) -> str:
    return (
        f"QPushButton {{ background-color: {c.bg_btn}; color: {c.text_primary}; "
        f"border: 1px solid {c.border}; border-radius: 6px; padding: 6px 12px; font-size: 13px; }}"
        f"QPushButton:hover {{ background-color: {c.bg_btn_hover}; border-color: {c.accent}; }}"
        f"QPushButton:checked {{ background-color: {c.accent}; color: #ffffff; border-color: {c.accent}; }}"
        f"QPushButton:disabled {{ color: {c.text_disabled}; }}"
    )



class _LoginWidget(QWidget):
    def __init__(self, vm: YandexViewModel, parent: QWidget | None = None):
        super().__init__(parent)
        self._vm = vm

        layout = QVBoxLayout(self)
        layout.setContentsMargins(48, 48, 48, 48)
        layout.setSpacing(16)
        layout.setAlignment(Qt.AlignTop)

        self._title = QLabel("Яндекс Музыка")

        self._desc = QLabel(
            "Нажмите кнопку — откроется браузер со страницей подтверждения.\n"
            "Войдите в аккаунт, введите код — и вы авторизованы."
        )
        self._desc.setWordWrap(True)

        self._login_btn = QPushButton("  Войти через Яндекс")
        self._login_btn.setFixedHeight(42)
        self._login_btn.setFixedWidth(240)

        self._code_panel = QWidget()
        code_layout = QVBoxLayout(self._code_panel)
        code_layout.setContentsMargins(0, 8, 0, 0)
        code_layout.setSpacing(6)

        self._code_label = QLabel()
        self._code_label.setAlignment(Qt.AlignLeft)
        self._code_label.setTextInteractionFlags(Qt.TextSelectableByMouse)

        self._url_label = QLabel()
        self._url_label.setWordWrap(True)
        self._url_label.setOpenExternalLinks(True)

        self._waiting_label = QLabel("⏳ Ожидание подтверждения в браузере…")

        code_layout.addWidget(self._code_label)
        code_layout.addWidget(self._url_label)
        code_layout.addWidget(self._waiting_label)
        self._code_panel.setVisible(False)

        self._status = QLabel("")

        layout.addWidget(self._title)
        layout.addWidget(self._desc)
        layout.addSpacing(8)
        layout.addWidget(self._login_btn)
        layout.addWidget(self._code_panel)
        layout.addWidget(self._status)
        layout.addStretch()

        self._login_btn.clicked.connect(self._on_login)
        vm.status_message.connect(self._status.setText)
        vm.device_code_ready.connect(self._on_code_ready)

    def _on_login(self):
        self._login_btn.setEnabled(False)
        self._code_panel.setVisible(False)
        self._vm.start_device_auth()

    def _on_code_ready(self, url: str, user_code: str):
        import webbrowser
        self._code_label.setText(
            f"Код подтверждения:  <b style='font-size:18px; letter-spacing:3px;'>{user_code}</b>"
        )
        self._url_label.setText(
            f'Страница подтверждения: <a href="{url}">{url}</a>'
        )
        self._code_panel.setVisible(True)
        webbrowser.open(url)

    def reset(self):
        self._login_btn.setEnabled(True)
        self._code_panel.setVisible(False)

    def apply_theme(self, c: ThemeColors):
        self.setStyleSheet(f"background-color: {c.bg_content};")
        self._title.setStyleSheet(f"font-size: 22px; font-weight: 700; color: {c.text_primary};")
        self._desc.setStyleSheet(f"font-size: 13px; color: {c.text_muted};")
        self._login_btn.setStyleSheet(_accent_button_style(c))
        self._code_label.setStyleSheet(f"font-size: 14px; color: {c.text_primary};")
        self._url_label.setStyleSheet(f"font-size: 12px; color: {c.text_muted};")
        self._waiting_label.setStyleSheet(f"font-size: 12px; color: {c.text_muted};")
        self._status.setStyleSheet(_status_style(c))


class _TracksWidget(QWidget):
    def __init__(self, vm: YandexViewModel, parent: QWidget | None = None):
        super().__init__(parent)
        self._vm = vm
        self._displayed: list[Track] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 16)
        root.setSpacing(12)

        self._title_label = QLabel("Яндекс Музыка")

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("🔍  Поиск треков…")
        self._search_input.setClearButtonEnabled(True)

        self._search_btn = QPushButton("Найти")
        self._likes_btn = QPushButton("Мне нравится")
        self._likes_btn.setCheckable(True)
        self._chart_btn = QPushButton("Чарт")
        self._chart_btn.setCheckable(True)
        self._playlists_btn = QPushButton("Плейлисты ▾")
        self._albums_btn = QPushButton("Альбомы ▾")

        toolbar.addWidget(self._search_input, 1)
        toolbar.addWidget(self._search_btn)
        toolbar.addWidget(self._likes_btn)
        toolbar.addWidget(self._chart_btn)
        toolbar.addWidget(self._playlists_btn)
        toolbar.addWidget(self._albums_btn)

        self._status_label = QLabel("")

        self._table = QTableWidget()
        self._table.setColumnCount(4)
        self._table.setHorizontalHeaderLabels(["Название", "Исполнитель", "Альбом", "Длительность"])
        header = self._table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self._table.setSelectionBehavior(QTableWidget.SelectRows)
        self._table.setSelectionMode(QTableWidget.SingleSelection)
        self._table.setEditTriggers(QTableWidget.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        self._table.setShowGrid(False)
        self._table.verticalHeader().setVisible(False)
        self._table.verticalHeader().setDefaultSectionSize(40)
        self._table.setFocusPolicy(Qt.NoFocus)
        self._table.horizontalHeader().setHighlightSections(False)
        self._table.setContextMenuPolicy(Qt.CustomContextMenu)

        self._row_delegate = _NowPlayingDelegate(self._table)
        self._table.setItemDelegate(self._row_delegate)

        root.addWidget(self._title_label)
        root.addLayout(toolbar)
        root.addWidget(self._status_label)
        root.addWidget(self._table, 1)

        self._search_btn.clicked.connect(self._on_search)
        self._search_input.returnPressed.connect(self._on_search)
        self._likes_btn.clicked.connect(self._on_likes_toggled)
        self._chart_btn.clicked.connect(self._on_chart_toggled)
        self._playlists_btn.clicked.connect(self._on_playlists_clicked)
        self._albums_btn.clicked.connect(self._on_albums_clicked)
        self._table.itemDoubleClicked.connect(self._on_double_clicked)
        self._table.customContextMenuRequested.connect(self._on_context_menu)

        vm.tracks_changed.connect(self._refresh)
        vm.playlists_changed.connect(self._on_menu_items_loaded)
        vm.status_message.connect(self._status_label.setText)
        vm.current_track_changed.connect(self._on_current_track_changed)
        self._pending_menu: str = ""
        self._current_track = None

    def _on_search(self):
        self._likes_btn.setChecked(False)
        self._vm.set_tab("search")
        self._vm.search(self._search_input.text())

    def _on_likes_toggled(self):
        checked = self._likes_btn.isChecked()
        self._chart_btn.setChecked(False)
        if checked:
            self._vm.set_tab("likes")
            self._vm.load_likes()
        else:
            self._vm.set_tab("search")

    def _on_chart_toggled(self):
        checked = self._chart_btn.isChecked()
        self._likes_btn.setChecked(False)
        if checked:
            self._vm.set_tab("chart")
            self._vm.load_chart()
        else:
            self._vm.set_tab("search")

    def _on_playlists_clicked(self):
        self._pending_menu = "playlists"
        self._vm.load_user_playlists()

    def _on_albums_clicked(self):
        self._pending_menu = "albums"
        self._vm.load_liked_albums()

    def _on_menu_items_loaded(self, items: list):
        if not items:
            return
        source_btn = self._albums_btn if self._pending_menu == "albums" else self._playlists_btn
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { color: #1a1a1a; background-color: #ffffff; border: 1px solid #cccccc; }"
            "QMenu::item:selected { background-color: #e8e0ff; color: #1a1a1a; }"
        )
        actions = {}
        for entry in items:
            label = f"{entry[0]}  —  {entry[1]}" if len(entry) > 2 and entry[1] else entry[0]
            act = menu.addAction(label)
            actions[id(act)] = entry
        chosen = menu.exec(source_btn.mapToGlobal(source_btn.rect().bottomLeft()))
        if chosen is None:
            return
        entry = actions[id(chosen)]
        self._likes_btn.setChecked(False)
        self._chart_btn.setChecked(False)
        if self._pending_menu == "albums":
            title, artist, album_id = entry
            self._vm.set_tab("album")
            self._vm.load_album_tracks(album_id, title)
        else:
            title, kind, uid = entry
            self._vm.set_tab("playlist")
            self._vm.load_playlist_tracks(kind, uid, title)

    def _on_current_track_changed(self, track):
        self._current_track = track
        self._update_highlight()

    def _update_highlight(self):
        row = -1
        if self._current_track is not None:
            for i, t in enumerate(self._displayed):
                if t is self._current_track or (
                    t.path == self._current_track.path and t.title == self._current_track.title
                ):
                    row = i
                    break
        self._table.clearSelection()
        c = ThemeManager.instance().colors
        self._row_delegate.set_state(row, c.accent)
        self._table.viewport().update()

    def _refresh(self):
        self._displayed = self._vm.tracks
        self._table.setRowCount(len(self._displayed))
        for row, t in enumerate(self._displayed):
            cells = [t.title, t.artist, t.album, t.duration_text]
            for col, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if col == 3:
                    item.setTextAlignment(Qt.AlignCenter)
                self._table.setItem(row, col, item)
        self._update_highlight()

    def _on_double_clicked(self, item):
        row = item.row()
        if 0 <= row < len(self._displayed):
            self._vm.play_track(self._displayed[row])

    def _on_context_menu(self, pos):
        row = self._table.indexAt(pos).row()
        if not (0 <= row < len(self._displayed)):
            return
        track = self._displayed[row]
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { color: #1a1a1a; background-color: #ffffff; border: 1px solid #cccccc; }"
            "QMenu::item:selected { background-color: #e8e0ff; color: #1a1a1a; }"
        )
        play_act = QAction("▶ Слушать", menu)
        enqueue_act = QAction("+ В очередь", menu)
        menu.addAction(play_act)
        menu.addAction(enqueue_act)
        chosen = menu.exec(self._table.viewport().mapToGlobal(pos))
        if chosen is play_act:
            self._vm.play_track(track)
        elif chosen is enqueue_act:
            self._vm.play_track(track)

    def apply_theme(self, c: ThemeColors):
        self.setStyleSheet(f"background-color: {c.bg_content}; color: {c.text_primary};")
        self._title_label.setStyleSheet(_title_style(c))
        self._status_label.setStyleSheet(_status_style(c))
        self._search_input.setStyleSheet(_search_input_style(c))
        self._table.setStyleSheet(_table_style(c))
        self._search_btn.setStyleSheet(_accent_button_style(c))
        self._likes_btn.setStyleSheet(_secondary_button_style(c))
        self._chart_btn.setStyleSheet(_secondary_button_style(c))
        self._playlists_btn.setStyleSheet(_secondary_button_style(c))
        self._albums_btn.setStyleSheet(_secondary_button_style(c))
        self._refresh()


class YandexView(QWidget):
    def __init__(self, vm: YandexViewModel):
        super().__init__()
        self._vm = vm

        self._stack = QStackedWidget(self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._stack)

        self._login_widget = _LoginWidget(vm)
        self._tracks_widget = _TracksWidget(vm)

        self._stack.addWidget(self._login_widget)
        self._stack.addWidget(self._tracks_widget)

        vm.auth_state_changed.connect(self._on_auth_changed)

        if vm.is_authenticated:
            self._stack.setCurrentWidget(self._tracks_widget)

    def _on_auth_changed(self, ok: bool):
        if ok:
            self._stack.setCurrentWidget(self._tracks_widget)
        else:
            self._login_widget.reset()

    def apply_theme(self, colors: ThemeColors):
        self._login_widget.apply_theme(colors)
        self._tracks_widget.apply_theme(colors)
