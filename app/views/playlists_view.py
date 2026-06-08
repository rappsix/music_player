import json

from PySide6.QtCore import QMimeData, Qt, Signal
from PySide6.QtGui import QAction, QCursor, QDrag
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.core.theme import ThemeColors, ThemeManager
from app.core.utils import ROW_MIME_TYPE, TRACKS_MIME_TYPE
from app.models.playlist import Playlist
from app.models.track import Track
from app.viewmodels.playback_viewmodel import PlaybackViewModel
from app.viewmodels.playlists_viewmodel import PlaylistsViewModel
from app.views.library_view import _NowPlayingDelegate, _table_style

def _title_style(c: ThemeColors) -> str:
    return f"""
        QLabel {{
            color: {c.text_primary};
            font-size: 22px;
            font-weight: 700;
            padding-bottom: 4px;
        }}
    """

def _sidepanel_title_style(c: ThemeColors) -> str:
    return (
        f"color: {c.text_muted}; font-size: 10px; font-weight: 600; "
        f"letter-spacing: 1.5px; padding: 4px 0px 8px 2px; background: transparent;"
    )

def _list_style(c: ThemeColors) -> str:
    return f"""
        QListWidget {{
            background-color: {c.bg_panel};
            color: {c.text_primary};
            border: 1px solid {c.border};
            border-radius: 8px;
            padding: 6px;
            font-size: 13px;
            outline: none;
        }}
        QListWidget::item {{
            padding: 8px 10px;
            border-radius: 6px;
            margin: 2px 0px;
        }}
        QListWidget::item:hover {{
            background-color: {c.bg_hover};
        }}
        QListWidget::item:selected {{
            background-color: {c.bg_selected};
            color: {c.accent};
        }}
    """

def _small_button_style(c: ThemeColors) -> str:
    return f"""
        QPushButton {{
            background-color: {c.bg_btn};
            color: {c.text_primary};
            border: 1px solid {c.border};
            border-radius: 6px;
            padding: 6px 10px;
            font-size: 13px;
        }}
        QPushButton:hover {{
            background-color: {c.bg_btn_hover};
            border-color: {c.accent};
        }}
        QPushButton:disabled {{
            color: {c.text_disabled};
            border-color: {c.border_light};
        }}
    """

def _icon_button_style(c: ThemeColors) -> str:
    return f"""
        QPushButton {{
            background-color: {c.bg_btn};
            color: {c.text_primary};
            border: 1px solid {c.border};
            border-radius: 6px;
            padding: 4px 8px;
            font-size: 14px;
            min-width: 28px;
        }}
        QPushButton:hover {{
            background-color: {c.bg_btn_hover};
            border-color: {c.accent};
        }}
        QPushButton:disabled {{
            color: {c.text_disabled};
            border-color: {c.border_light};
        }}
    """

def _accent_button_style(c: ThemeColors) -> str:
    return f"""
        QPushButton {{
            background-color: {c.accent};
            color: #ffffff;
            border: none;
            border-radius: 6px;
            padding: 6px 14px;
            font-size: 13px;
            font-weight: 600;
        }}
        QPushButton:hover {{ background-color: {c.accent_hover}; }}
        QPushButton:pressed {{ background-color: {c.accent_press}; }}
    """

class _PlaylistsListWidget(QListWidget):

    tracks_dropped = Signal(list)

    def __init__(self):
        super().__init__()
        self.setDragDropMode(QAbstractItemView.NoDragDrop)
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)

    def dragEnterEvent(self, event):
        if event.mimeData().hasFormat(TRACKS_MIME_TYPE):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if event.mimeData().hasFormat(TRACKS_MIME_TYPE):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        mime = event.mimeData()
        if mime.hasFormat(TRACKS_MIME_TYPE):
            try:
                paths = json.loads(
                    bytes(mime.data(TRACKS_MIME_TYPE)).decode("utf-8")
                )
                if isinstance(paths, list):
                    self.tracks_dropped.emit([str(p) for p in paths])
            except (ValueError, UnicodeDecodeError):
                pass
            event.acceptProposedAction()
        else:
            event.ignore()

class _PlaylistTracksTable(QTableWidget):

    tracks_dropped = Signal(list)
    row_moved = Signal(int, int)

    def __init__(self):
        super().__init__()
        self.setDragEnabled(True)
        self.setDragDropMode(QAbstractItemView.DragDrop)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setDropIndicatorShown(True)
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)

    def startDrag(self, supported_actions):
        row = self.currentRow()
        if row < 0:
            return
        mime = QMimeData()
        mime.setData(ROW_MIME_TYPE, str(row).encode())
        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.exec(Qt.MoveAction)

    def dragEnterEvent(self, event):
        if event.source() is self and event.mimeData().hasFormat(ROW_MIME_TYPE):
            event.acceptProposedAction()
        elif event.mimeData().hasFormat(TRACKS_MIME_TYPE):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if event.source() is self and event.mimeData().hasFormat(ROW_MIME_TYPE):
            event.acceptProposedAction()
        elif event.mimeData().hasFormat(TRACKS_MIME_TYPE):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        if event.source() is self and event.mimeData().hasFormat(ROW_MIME_TYPE):
            src = int(bytes(event.mimeData().data(ROW_MIME_TYPE)).decode())
            idx = self.indexAt(event.position().toPoint())
            dst = idx.row() if idx.isValid() else max(0, self.rowCount() - 1)
            if src != dst and 0 <= dst < self.rowCount():
                self.row_moved.emit(src, dst)
            event.acceptProposedAction()
        elif event.mimeData().hasFormat(TRACKS_MIME_TYPE):
            try:
                paths = json.loads(
                    bytes(event.mimeData().data(TRACKS_MIME_TYPE)).decode("utf-8")
                )
                if isinstance(paths, list):
                    self.tracks_dropped.emit([str(p) for p in paths])
            except (ValueError, UnicodeDecodeError):
                pass
            event.acceptProposedAction()
        else:
            event.ignore()

class PlaylistsView(QWidget):
    def __init__(self, playlists_vm: PlaylistsViewModel, playback_vm: PlaybackViewModel):
        super().__init__()
        self._vm = playlists_vm
        self._playback_vm = playback_vm
        self._current_track: Track | None = None

        root = QHBoxLayout()
        root.setContentsMargins(24, 24, 24, 16)
        root.setSpacing(16)
        self.setLayout(root)

        left_col = QVBoxLayout()
        left_col.setSpacing(8)

        self._side_title = QLabel("ПЛЕЙЛИСТЫ")

        self._list = _PlaylistsListWidget()
        self._list.setFixedWidth(240)
        self._list.tracks_dropped.connect(self._on_list_tracks_dropped)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        self._create_btn = QPushButton("+ Создать")
        self._delete_btn = QPushButton("− Удалить")
        self._rename_btn = QPushButton("Переим.")
        btn_row.addWidget(self._create_btn)
        btn_row.addWidget(self._delete_btn)
        btn_row.addWidget(self._rename_btn)

        left_col.addWidget(self._side_title)
        left_col.addWidget(self._list, 1)
        left_col.addLayout(btn_row)

        right_col = QVBoxLayout()
        right_col.setSpacing(8)

        self._title_label = QLabel("Плейлисты")

        header_row = QHBoxLayout()
        self._playlist_name_label = QLabel("Выберите плейлист")
        self._play_all_btn = QPushButton("▶ Воспроизвести всё")
        header_row.addWidget(self._playlist_name_label, 1)
        header_row.addWidget(self._play_all_btn)

        reorder_row = QHBoxLayout()
        reorder_row.setSpacing(6)
        reorder_lbl = QLabel("Порядок:")
        self._up_btn = QPushButton("↑")
        self._up_btn.setToolTip("Переместить вверх")
        self._down_btn = QPushButton("↓")
        self._down_btn.setToolTip("Переместить вниз")
        reorder_row.addWidget(reorder_lbl)
        reorder_row.addWidget(self._up_btn)
        reorder_row.addWidget(self._down_btn)
        reorder_row.addStretch()

        self._table = _PlaylistTracksTable()
        self._table.setColumnCount(5)
        self._table.setHorizontalHeaderLabels(
            ["Название", "Исполнитель", "Альбом", "Жанр", "Длительность"]
        )
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self._table.setSelectionBehavior(QTableWidget.SelectRows)
        self._table.setSelectionMode(QTableWidget.SingleSelection)
        self._table.setEditTriggers(QTableWidget.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        self._table.setShowGrid(False)
        self._table.verticalHeader().setVisible(False)
        self._table.verticalHeader().setDefaultSectionSize(40)
        self._table.setFocusPolicy(Qt.StrongFocus)
        self._table.horizontalHeader().setHighlightSections(False)
        self._table.setContextMenuPolicy(Qt.CustomContextMenu)

        self._row_delegate = _NowPlayingDelegate(self._table)
        self._table.setItemDelegate(self._row_delegate)

        right_col.addWidget(self._title_label)
        right_col.addLayout(header_row)
        right_col.addLayout(reorder_row)
        right_col.addWidget(self._table, 1)

        root.addLayout(left_col)
        root.addLayout(right_col, 1)

        self._create_btn.clicked.connect(self._on_create)
        self._delete_btn.clicked.connect(self._on_delete)
        self._rename_btn.clicked.connect(self._on_rename)
        self._list.currentItemChanged.connect(self._on_select_playlist)
        self._list.itemDoubleClicked.connect(lambda _: self._on_rename())
        self._play_all_btn.clicked.connect(self._on_play_all)
        self._up_btn.clicked.connect(self._on_move_up)
        self._down_btn.clicked.connect(self._on_move_down)
        self._table.itemDoubleClicked.connect(self._on_table_double_clicked)
        self._table.customContextMenuRequested.connect(self._on_table_context_menu)
        self._table.tracks_dropped.connect(self._on_tracks_dropped)
        self._table.row_moved.connect(self._on_row_moved)
        self._table.itemSelectionChanged.connect(self._update_reorder_buttons)

        self._vm.playlists_changed.connect(self._refresh_list)
        self._vm.selected_playlist_changed.connect(self._refresh_selected)
        self._playback_vm.track_changed.connect(self._on_playback_track_changed)

        self._refresh_list()
        self._refresh_selected(self._vm.selected_playlist)

    def _on_create(self):
        name, ok = QInputDialog.getText(
            self, "Новый плейлист", "Название:", text="Мой плейлист"
        )
        if ok and name.strip():
            self._vm.create_playlist(name.strip())

    def _on_delete(self):
        playlist = self._vm.selected_playlist
        if playlist is None:
            return
        msg = QMessageBox(self)
        msg.setWindowTitle("Удалить плейлист?")
        msg.setText(f"Удалить плейлист «{playlist.name}»?")
        msg.setIcon(QMessageBox.Question)
        yes_btn = msg.addButton("Да", QMessageBox.YesRole)
        msg.addButton("Нет", QMessageBox.NoRole)
        msg.setDefaultButton(yes_btn)
        msg.exec()
        if msg.clickedButton() is yes_btn:
            self._vm.delete_playlist(playlist.id)

    def _on_rename(self):
        playlist = self._vm.selected_playlist
        if playlist is None:
            return
        name, ok = QInputDialog.getText(
            self, "Переименовать", "Новое название:", text=playlist.name
        )
        if ok and name.strip():
            self._vm.rename_playlist(playlist.id, name.strip())

    def _on_select_playlist(self, current, _previous):
        playlist_id = current.data(Qt.UserRole) if current is not None else None
        self._vm.select_playlist(playlist_id)

    def _on_list_tracks_dropped(self, paths: list[str]):
        self._show_playlist_picker(paths)

    def _show_playlist_picker(self, paths: list[str]):
        playlists = self._vm.playlists
        if not playlists:
            name, ok = QInputDialog.getText(
                self, "Новый плейлист", "Название:", text="Мой плейлист"
            )
            if ok and name.strip():
                pl = self._vm.create_playlist(name.strip())
                self._vm.add_tracks_to_playlist(pl.id, paths)
            return
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { color: #1a1a1a; background-color: #ffffff; border: 1px solid #cccccc; }"
            "QMenu::item:selected { background-color: #e8e0ff; color: #1a1a1a; }"
            "QMenu::separator { background-color: #e0e0e0; height: 1px; margin: 4px 8px; }"
        )
        actions: dict[int, str] = {}
        for pl in playlists:
            act = menu.addAction(pl.name)
            actions[id(act)] = pl.id
        menu.addSeparator()
        new_act = menu.addAction("+ Создать новый плейлист…")
        chosen = menu.exec(QCursor.pos())
        if chosen is None:
            return
        if chosen is new_act:
            name, ok = QInputDialog.getText(
                self, "Новый плейлист", "Название:", text="Мой плейлист"
            )
            if ok and name.strip():
                pl = self._vm.create_playlist(name.strip())
                self._vm.add_tracks_to_playlist(pl.id, paths)
        else:
            playlist_id = actions.get(id(chosen))
            if playlist_id:
                self._vm.add_tracks_to_playlist(playlist_id, paths)

    def _on_move_up(self):
        self._move_selected(-1)

    def _on_move_down(self):
        self._move_selected(1)

    def _move_selected(self, delta: int):
        playlist = self._vm.selected_playlist
        if playlist is None:
            return
        row = self._table.currentRow()
        if row < 0:
            return
        new_row = row + delta
        if not (0 <= new_row < self._table.rowCount()):
            return
        self._vm.reorder(playlist.id, row, new_row)

        self._table.selectRow(new_row)

    def _on_row_moved(self, src: int, dst: int):
        playlist = self._vm.selected_playlist
        if playlist is None:
            return
        self._vm.reorder(playlist.id, src, dst)
        self._table.selectRow(dst)

    def _update_reorder_buttons(self):
        row = self._table.currentRow()
        count = self._table.rowCount()
        has_sel = row >= 0 and count > 0
        self._up_btn.setEnabled(has_sel and row > 0)
        self._down_btn.setEnabled(has_sel and row < count - 1)

    def _on_play_all(self):
        playlist = self._vm.selected_playlist
        if playlist is None:
            return
        tracks = self._vm.resolve_existing_tracks(playlist)
        if not tracks:
            return
        self._playback_vm.set_playlist(tracks, 0)
        self._playback_vm.play_track_at_index(0)

    def _on_table_double_clicked(self, item):
        playlist = self._vm.selected_playlist
        if playlist is None:
            return
        row = item.row()
        resolved = self._vm.resolve_tracks(playlist)
        if not (0 <= row < len(resolved)):
            return
        track, _ = resolved[row]
        if track is None:
            return
        all_tracks = self._vm.resolve_existing_tracks(playlist)
        start_idx = next(
            (i for i, t in enumerate(all_tracks) if t.path == track.path), 0
        )
        self._playback_vm.set_playlist(all_tracks, start_idx)
        self._playback_vm.play_track_at_index(start_idx)

    def _on_table_context_menu(self, pos):
        playlist = self._vm.selected_playlist
        if playlist is None:
            return
        row = self._table.indexAt(pos).row()
        if row < 0:
            return
        resolved = self._vm.resolve_tracks(playlist)
        if not (0 <= row < len(resolved)):
            return
        track, _ = resolved[row]

        menu = QMenu(self)
        play_action = QAction("▶ Воспроизвести сейчас", menu)
        enqueue_action = QAction("＋ В очередь", menu)
        play_next_action = QAction("↗ Играть следующим", menu)
        remove_action = QAction("✕ Удалить из плейлиста", menu)

        play_action.setEnabled(track is not None)
        enqueue_action.setEnabled(track is not None)
        play_next_action.setEnabled(track is not None)
        menu.addAction(play_action)
        menu.addAction(enqueue_action)
        menu.addAction(play_next_action)
        menu.addSeparator()
        menu.addAction(remove_action)

        chosen = menu.exec(self._table.viewport().mapToGlobal(pos))
        if chosen is play_action and track is not None:
            self._playback_vm.play_now(track)
        elif chosen is enqueue_action and track is not None:
            self._playback_vm.enqueue(track)
        elif chosen is play_next_action and track is not None:
            self._playback_vm.enqueue_next(track)
        elif chosen is remove_action:
            self._vm.remove_track(playlist.id, row)

    def _on_tracks_dropped(self, paths: list[str]):
        playlist = self._vm.selected_playlist
        if playlist is None:
            return
        self._vm.add_tracks_to_playlist(playlist.id, paths)

    def _refresh_list(self):
        self._list.blockSignals(True)
        self._list.clear()
        selected_id = self._vm.selected_playlist.id if self._vm.selected_playlist else None
        for p in self._vm.playlists:
            item = QListWidgetItem(p.name)
            item.setData(Qt.UserRole, p.id)
            self._list.addItem(item)
            if p.id == selected_id:
                self._list.setCurrentItem(item)
        self._list.blockSignals(False)
        has_any = bool(self._vm.playlists)
        self._delete_btn.setEnabled(has_any)
        self._rename_btn.setEnabled(has_any)

    def _refresh_selected(self, playlist: Playlist | None):
        self._table.setUpdatesEnabled(False)
        if playlist is None:
            self._playlist_name_label.setText("Выберите или создайте плейлист")
            self._play_all_btn.setEnabled(False)
            self._up_btn.setEnabled(False)
            self._down_btn.setEnabled(False)
            self._table.setRowCount(0)
            self._table.setUpdatesEnabled(True)
            return

        self._playlist_name_label.setText(
            f"{playlist.name}  ·  {len(playlist.track_paths)} треков"
        )
        self._play_all_btn.setEnabled(bool(playlist.track_paths))

        prev_row = self._table.currentRow()

        resolved = self._vm.resolve_tracks(playlist)
        self._table.setRowCount(len(resolved))
        for row, (track, path) in enumerate(resolved):
            if track is not None:
                cells = [
                    track.title, track.artist, track.album,
                    track.genre, track.duration_text,
                ]
            else:
                filename = path.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
                cells = [f"[Не найден] {filename}", "—", "—", "—", "—"]
            for col, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if track is None:
                    item.setForeground(Qt.gray)
                self._table.setItem(row, col, item)

        self._table.setUpdatesEnabled(True)

        if 0 <= prev_row < self._table.rowCount():
            self._table.selectRow(prev_row)

        self._highlight_current()
        self._update_reorder_buttons()

    def _highlight_current(self):
        playlist = self._vm.selected_playlist
        row = -1
        if playlist is not None and self._current_track is not None:
            for i, path in enumerate(playlist.track_paths):
                if path == str(self._current_track.path):
                    row = i
                    break
        self._table.clearSelection()
        c = ThemeManager.instance().colors
        self._row_delegate.set_state(row, c.accent)
        self._table.viewport().update()

    def _on_playback_track_changed(self, track):
        self._current_track = track
        self._highlight_current()

    def apply_theme(self, colors: ThemeColors):
        c = colors
        self.setStyleSheet(
            f"background-color: {c.bg_content}; color: {c.text_primary};"
        )
        self._title_label.setStyleSheet(_title_style(c))
        self._side_title.setStyleSheet(_sidepanel_title_style(c))
        self._list.setStyleSheet(_list_style(c))
        self._table.setStyleSheet(_table_style(c))
        self._create_btn.setStyleSheet(_small_button_style(c))
        self._delete_btn.setStyleSheet(_small_button_style(c))
        self._rename_btn.setStyleSheet(_small_button_style(c))
        self._play_all_btn.setStyleSheet(_accent_button_style(c))
        self._up_btn.setStyleSheet(_icon_button_style(c))
        self._down_btn.setStyleSheet(_icon_button_style(c))
        self._playlist_name_label.setStyleSheet(
            f"color: {c.text_primary}; font-size: 16px; font-weight: 600; "
            f"background: transparent;"
        )
        self._highlight_current()
