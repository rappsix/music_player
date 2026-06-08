import json

from PySide6.QtCore import QMimeData, Qt, Signal
from PySide6.QtGui import QAction, QDrag
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMenu,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.core.theme import ThemeColors, ThemeManager
from app.core.utils import ROW_MIME_TYPE, TRACKS_MIME_TYPE
from app.viewmodels.library_viewmodel import LibraryViewModel
from app.viewmodels.playback_viewmodel import PlaybackViewModel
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

def _info_style(c: ThemeColors) -> str:
    return f"color: {c.text_muted}; font-size: 13px; background: transparent;"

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
        QPushButton:disabled {{ background-color: {c.bg_btn}; color: {c.text_disabled}; }}
    """

def _secondary_button_style(c: ThemeColors) -> str:
    return f"""
        QPushButton {{
            background-color: {c.bg_btn};
            color: {c.text_primary};
            border: 1px solid {c.border};
            border-radius: 6px;
            padding: 6px 12px;
            font-size: 13px;
        }}
        QPushButton:hover {{
            background-color: {c.bg_btn_hover};
            border-color: {c.accent};
        }}
        QPushButton:disabled {{ color: {c.text_disabled}; }}
    """

class _QueueTable(QTableWidget):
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
                paths = json.loads(bytes(event.mimeData().data(TRACKS_MIME_TYPE)).decode("utf-8"))
                if isinstance(paths, list):
                    self.tracks_dropped.emit([str(p) for p in paths])
            except (ValueError, UnicodeDecodeError):
                pass
            event.acceptProposedAction()
        else:
            event.ignore()

class QueueView(QWidget):
    def __init__(self, playback_vm: PlaybackViewModel, library_vm: LibraryViewModel):
        super().__init__()
        self._playback_vm = playback_vm
        self._library_vm = library_vm

        root = QVBoxLayout()
        root.setContentsMargins(24, 24, 24, 16)
        root.setSpacing(12)
        self.setLayout(root)

        self._title_label = QLabel("Очередь воспроизведения")

        header_row = QHBoxLayout()
        self._info_label = QLabel("В очереди нет треков")
        self._clear_btn = QPushButton("✕ Очистить очередь")
        header_row.addWidget(self._info_label, 1)
        header_row.addWidget(self._clear_btn)

        self._table = _QueueTable()
        self._table.setColumnCount(5)
        self._table.setHorizontalHeaderLabels(
            ["#", "Название", "Исполнитель", "Альбом", "Длительность"]
        )
        header = self._table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        header.setSectionResizeMode(0, QHeaderView.Fixed)
        self._table.setColumnWidth(0, 52)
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
        root.addLayout(header_row)
        root.addWidget(self._table, 1)

        self._clear_btn.clicked.connect(self._on_clear)
        self._table.itemDoubleClicked.connect(self._on_double_clicked)
        self._table.customContextMenuRequested.connect(self._on_context_menu)
        self._table.tracks_dropped.connect(self._on_tracks_dropped)
        self._table.row_moved.connect(self._on_row_moved)

        self._playback_vm.queue_changed.connect(self._refresh)
        self._playback_vm.current_index_changed.connect(lambda _: self._refresh())
        self._playback_vm.track_changed.connect(lambda _: self._refresh())

        self._refresh()

    def _refresh(self):
        tracks = self._playback_vm.queue.tracks
        current = self._playback_vm.queue.current_index

        self._table.setRowCount(len(tracks))
        for row, t in enumerate(tracks):
            items = [
                str(row + 1),
                t.title,
                t.artist,
                t.album,
                t.duration_text,
            ]
            for col, text in enumerate(items):
                item = QTableWidgetItem(text)
                if col == 0:
                    item.setTextAlignment(Qt.AlignCenter)
                self._table.setItem(row, col, item)

        c = ThemeManager.instance().colors
        self._row_delegate.set_state(current, c.accent)
        self._table.viewport().update()

        count = len(tracks)
        if count == 0:
            self._info_label.setText("В очереди нет треков")
        else:
            self._info_label.setText(f"Треков в очереди: {count}")
        self._clear_btn.setEnabled(count > 0)

    def _on_clear(self):
        self._playback_vm.clear_queue()

    def _on_double_clicked(self, item):
        self._playback_vm.play_from_queue(item.row())

    def _on_context_menu(self, pos):
        row = self._table.indexAt(pos).row()
        if row < 0:
            return
        menu = QMenu(self)
        play_action = QAction("▶ Воспроизвести", menu)
        remove_action = QAction("✕ Удалить из очереди", menu)
        menu.addAction(play_action)
        menu.addSeparator()
        menu.addAction(remove_action)

        chosen = menu.exec(self._table.viewport().mapToGlobal(pos))
        if chosen is play_action:
            self._playback_vm.play_from_queue(row)
        elif chosen is remove_action:
            self._playback_vm.remove_from_queue(row)

    def _on_row_moved(self, src: int, dst: int):
        self._playback_vm.queue.move(src, dst)

    def _on_tracks_dropped(self, paths: list[str]):
        tracks_to_add = []
        by_path = {str(t.path): t for t in self._library_vm.tracks}
        for p in paths:
            t = by_path.get(p)
            if t is not None:
                tracks_to_add.append(t)
        if tracks_to_add:
            self._playback_vm.enqueue_many(tracks_to_add)

    def apply_theme(self, colors: ThemeColors):
        c = colors
        self.setStyleSheet(f"background-color: {c.bg_content}; color: {c.text_primary};")
        self._title_label.setStyleSheet(_title_style(c))
        self._info_label.setStyleSheet(_info_style(c))
        self._table.setStyleSheet(_table_style(c))
        self._clear_btn.setStyleSheet(_secondary_button_style(c))
        self._refresh()
