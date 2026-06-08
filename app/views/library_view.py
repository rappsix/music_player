import json
from pathlib import Path

from PySide6.QtCore import QMimeData, Qt, Signal
from PySide6.QtGui import QAction, QColor, QDrag, QFontMetrics, QPainter, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QStyledItemDelegate,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.core.theme import ThemeColors, ThemeManager
from app.core.utils import ROW_MIME_TYPE, TRACKS_MIME_TYPE
from app.models.track import Track
from app.viewmodels.library_viewmodel import LibraryViewModel

class _NowPlayingDelegate(QStyledItemDelegate):

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_row = -1
        self._accent = "#7c4dff"

    def set_state(self, row: int, accent: str):
        self._current_row = row
        self._accent = accent

    def paint(self, painter: QPainter, option, index):
        if index.row() == self._current_row:
            color = QColor(self._accent)
            color.setAlpha(60)
            painter.fillRect(option.rect, color)
        super().paint(painter, option, index)

_CARD_W = 160
_CARD_H = 210
_CARD_IMG = 136
_GRID_COLS = 4
_GRID_SPACING = 12

def _library_style(c: ThemeColors) -> str:
    return f"""
        QWidget {{
            background-color: {c.bg_content};
            color: {c.text_primary};
            font-family: "Segoe UI", "SF Pro Display", "Helvetica Neue", Arial, sans-serif;
        }}
    """

def _title_style(c: ThemeColors) -> str:
    return f"""
        QLabel {{
            color: {c.text_primary};
            font-size: 22px;
            font-weight: 700;
            padding-bottom: 4px;
        }}
    """

def _add_folder_button_style(c: ThemeColors) -> str:
    return f"""
        QPushButton {{
            background-color: {c.accent};
            color: #ffffff;
            border: none;
            border-radius: 8px;
            padding: 8px 18px;
            font-size: 13px;
            font-weight: 600;
        }}
        QPushButton:hover {{
            background-color: {c.accent_hover};
        }}
        QPushButton:pressed {{
            background-color: {c.accent_press};
        }}
    """

def _search_input_style(c: ThemeColors) -> str:
    return f"""
        QLineEdit {{
            background-color: {c.bg_input};
            color: {c.text_primary};
            border: 1px solid {c.border};
            border-radius: 20px;
            padding: 7px 16px 7px 38px;
            font-size: 13px;
            selection-background-color: {c.accent};
        }}
        QLineEdit:focus {{
            border: 1px solid {c.accent};
        }}
        QLineEdit::placeholder {{
            color: {c.text_muted};
        }}
    """

def _view_button_style(c: ThemeColors, active: bool) -> str:
    if active:
        return f"""
            QPushButton {{
                background-color: {c.bg_btn};
                color: {c.accent};
                border: 1px solid {c.border};
                border-radius: 6px;
                padding: 4px 10px;
                font-size: 16px;
                font-weight: 600;
            }}
        """
    return f"""
        QPushButton {{
            background-color: transparent;
            color: {c.text_muted};
            border: 1px solid transparent;
            border-radius: 6px;
            padding: 4px 10px;
            font-size: 16px;
        }}
        QPushButton:hover {{
            background-color: {c.bg_hover};
            color: {c.text_primary};
            border-color: {c.border};
        }}
    """

def _table_style(c: ThemeColors) -> str:
    return f"""
        QTableWidget {{
            background-color: {c.bg_content};
            alternate-background-color: {c.bg_row_alt};
            color: {c.text_primary};
            border: none;
            gridline-color: transparent;
            outline: none;
            font-size: 13px;
            selection-background-color: transparent;
        }}
        QTableWidget::item {{
            padding: 6px 12px;
            border: none;
            color: {c.text_primary};
        }}
        QTableWidget::item:hover {{
            background-color: {c.bg_hover};
        }}
        QTableWidget::item:selected {{
            background-color: {c.bg_selected};
            color: {c.text_primary};
        }}
        QHeaderView::section {{
            background-color: {c.bg_panel};
            color: {c.text_muted};
            border: none;
            border-bottom: 1px solid {c.border};
            padding: 8px 12px;
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.8px;
            text-transform: uppercase;
        }}
        QHeaderView::section:first {{
            border-top-left-radius: 6px;
        }}
        QHeaderView::section:last {{
            border-top-right-radius: 6px;
        }}
        QScrollBar:vertical {{
            background-color: {c.bg_panel};
            width: 6px;
            border-radius: 3px;
        }}
        QScrollBar::handle:vertical {{
            background-color: {c.border};
            border-radius: 3px;
            min-height: 30px;
        }}
        QScrollBar::handle:vertical:hover {{
            background-color: {c.accent};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0px;
        }}
        QScrollBar:horizontal {{
            background-color: {c.bg_panel};
            height: 6px;
            border-radius: 3px;
        }}
        QScrollBar::handle:horizontal {{
            background-color: {c.border};
            border-radius: 3px;
            min-width: 30px;
        }}
        QScrollBar::handle:horizontal:hover {{
            background-color: {c.accent};
        }}
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
            width: 0px;
        }}
    """

def _grid_scroll_style(c: ThemeColors) -> str:
    return f"""
        QScrollArea {{
            background-color: {c.bg_content};
            border: none;
        }}
        QScrollBar:vertical {{
            background-color: {c.bg_content};
            width: 6px;
            border-radius: 3px;
        }}
        QScrollBar::handle:vertical {{
            background-color: {c.border};
            border-radius: 3px;
            min-height: 30px;
        }}
        QScrollBar::handle:vertical:hover {{
            background-color: {c.accent};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0px;
        }}
    """

def _right_panel_style(c: ThemeColors) -> str:
    return f"""
        QWidget#RightPanel {{
            background-color: {c.bg_panel};
            border-left: 1px solid {c.border};
        }}
    """

def _cover_label_style(c: ThemeColors) -> str:
    return f"""
        QLabel {{
            background-color: {c.bg_input};
            color: {c.text_muted};
            border: 1px solid {c.border};
            border-radius: 12px;
            font-size: 13px;
        }}
    """

def _cover_title_style(c: ThemeColors) -> str:
    return f"""
        QLabel {{
            color: {c.text_muted};
            font-size: 10px;
            font-weight: 600;
            letter-spacing: 1.5px;
            padding-bottom: 8px;
        }}
    """

def _cover_info_style(c: ThemeColors) -> str:
    return f"""
        QLabel {{
            color: {c.text_primary};
            font-size: 13px;
            font-weight: 500;
            padding-top: 8px;
        }}
    """

class TrackCard(QFrame):
    card_clicked = Signal(int)
    card_double_clicked = Signal(int)

    def __init__(self, track: Track, index: int, colors: ThemeColors):
        super().__init__()
        self.track = track
        self.index = index
        self._is_current = False
        self._has_cover = False
        self._colors = colors

        self.setObjectName("TrackCard")
        self.setFixedSize(_CARD_W, _CARD_H)
        self.setFrameShape(QFrame.NoFrame)
        self.setCursor(Qt.PointingHandCursor)

        layout = QVBoxLayout()
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)
        self.setLayout(layout)

        self._cover_lbl = QLabel()
        self._cover_lbl.setObjectName("CardCover")
        self._cover_lbl.setFixedSize(_CARD_IMG, _CARD_IMG)
        self._cover_lbl.setAlignment(Qt.AlignCenter)
        self._load_cover()

        fm = QFontMetrics(self.font())
        max_w = _CARD_W - 20

        self._title_lbl = QLabel(fm.elidedText(track.title, Qt.ElideRight, max_w))
        self._title_lbl.setObjectName("CardTitle")

        self._artist_lbl = QLabel(fm.elidedText(track.artist, Qt.ElideRight, max_w))
        self._artist_lbl.setObjectName("CardArtist")

        layout.addWidget(self._cover_lbl, alignment=Qt.AlignCenter)
        layout.addWidget(self._title_lbl)
        layout.addWidget(self._artist_lbl)
        layout.addStretch()

        self._apply_style()

    def _load_cover(self):
        pixmap = QPixmap()
        if self.track.cover_data:
            pixmap.loadFromData(self.track.cover_data)
        elif self.track.cover_path:
            pixmap = QPixmap(str(self.track.cover_path))

        if not pixmap.isNull():
            scaled = pixmap.scaled(
                _CARD_IMG, _CARD_IMG,
                Qt.KeepAspectRatioByExpanding,
                Qt.SmoothTransformation,
            )
            x = (scaled.width() - _CARD_IMG) // 2
            y = (scaled.height() - _CARD_IMG) // 2
            self._cover_lbl.setPixmap(scaled.copy(x, y, _CARD_IMG, _CARD_IMG))
            self._has_cover = True
        else:
            self._cover_lbl.setText("♪")

    def set_current(self, is_current: bool):
        self._is_current = is_current
        self._apply_style()

    def apply_colors(self, colors: ThemeColors):
        self._colors = colors
        self._apply_style()

    def _apply_style(self):
        c = self._colors
        if self._is_current:
            card_bg = c.bg_selected
            border_color = c.accent
            title_color = c.accent
        else:
            card_bg = c.bg_panel
            border_color = c.border
            title_color = c.text_primary

        cover_bg = "transparent" if self._has_cover else c.bg_input

        self.setStyleSheet(f"""
            QFrame#TrackCard {{
                background-color: {card_bg};
                border: 2px solid {border_color};
                border-radius: 10px;
            }}
            QLabel#CardTitle {{
                color: {title_color};
                font-size: 12px;
                font-weight: 600;
                background: transparent;
                border: none;
            }}
            QLabel#CardArtist {{
                color: {c.text_muted};
                font-size: 11px;
                background: transparent;
                border: none;
            }}
            QLabel#CardCover {{
                background-color: {cover_bg};
                color: {c.text_muted};
                border-radius: 6px;
                font-size: 36px;
                border: none;
            }}
        """)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.card_clicked.emit(self.index)
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.card_double_clicked.emit(self.index)
        super().mouseDoubleClickEvent(event)

class _LibraryTracksTable(QTableWidget):

    row_moved = Signal(int, int)

    def __init__(self):
        super().__init__()
        self._paths_provider = None
        self.setDragEnabled(True)
        self.setDragDropMode(QTableWidget.DragDrop)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setDropIndicatorShown(True)
        self.viewport().setAcceptDrops(True)

    def set_paths_provider(self, provider):
        self._paths_provider = provider

    def startDrag(self, supported_actions):
        row = self.currentRow()
        if row < 0:
            return
        mime = QMimeData()
        mime.setData(ROW_MIME_TYPE, str(row).encode())
        if self._paths_provider:
            paths = self._paths_provider(row)
            if paths:
                mime.setData(
                    TRACKS_MIME_TYPE,
                    json.dumps(paths, ensure_ascii=False).encode("utf-8"),
                )
        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.exec(Qt.CopyAction | Qt.MoveAction)

    def dragEnterEvent(self, event):
        if event.source() is self and event.mimeData().hasFormat(ROW_MIME_TYPE):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        if event.source() is self and event.mimeData().hasFormat(ROW_MIME_TYPE):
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
        else:
            event.ignore()

class LibraryView(QWidget):
    track_activated = Signal(object, int)
    folder_loaded = Signal(str)

    def __init__(self):
        super().__init__()

        self.view_model = LibraryViewModel()
        self._current_track: Track | None = None
        self._view_mode = "list"
        self._cards: list[TrackCard] = []
        self._playlists_vm = None
        self._playback_vm = None

        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        self.setLayout(main_layout)

        self._left_panel = QWidget()
        left_layout = QVBoxLayout()
        left_layout.setContentsMargins(24, 24, 24, 16)
        left_layout.setSpacing(14)
        self._left_panel.setLayout(left_layout)

        self._title_label = QLabel("Библиотека")

        toolbar = QWidget()
        toolbar.setStyleSheet("background-color: transparent;")
        toolbar_layout = QHBoxLayout()
        toolbar_layout.setContentsMargins(0, 0, 0, 0)
        toolbar_layout.setSpacing(10)
        toolbar.setLayout(toolbar_layout)

        self.add_folder_button = QPushButton("+ Добавить папку")
        self.add_folder_button.setFixedHeight(36)

        search_wrapper = QWidget()
        search_wrapper.setStyleSheet("background-color: transparent;")
        search_wrapper_layout = QHBoxLayout()
        search_wrapper_layout.setContentsMargins(0, 0, 0, 0)
        search_wrapper_layout.setSpacing(0)
        search_wrapper.setLayout(search_wrapper_layout)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("  Поиск по названию или исполнителю")
        self.search_input.setFixedHeight(36)

        search_wrapper_layout.addWidget(self.search_input)

        self._list_btn = QPushButton("☰")
        self._list_btn.setToolTip("Список")
        self._list_btn.setFixedSize(36, 36)

        self._grid_btn = QPushButton("⊞")
        self._grid_btn.setToolTip("Сетка")
        self._grid_btn.setFixedSize(36, 36)

        toolbar_layout.addWidget(self.add_folder_button)
        toolbar_layout.addWidget(search_wrapper, 1)
        toolbar_layout.addWidget(self._list_btn)
        toolbar_layout.addWidget(self._grid_btn)

        self.tracks_table = _LibraryTracksTable()
        self.tracks_table.set_paths_provider(self._paths_for_drag)
        self.tracks_table.row_moved.connect(self._on_row_moved)
        self.tracks_table.setColumnCount(5)
        self.tracks_table.setHorizontalHeaderLabels(
            ["Название", "Исполнитель", "Альбом", "Жанр", "Длительность"]
        )
        self.tracks_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tracks_table.setSelectionBehavior(QTableWidget.SelectRows)
        self.tracks_table.setSelectionMode(QTableWidget.SingleSelection)
        self.tracks_table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tracks_table.setAlternatingRowColors(True)
        self.tracks_table.setShowGrid(False)
        self.tracks_table.verticalHeader().setVisible(False)
        self.tracks_table.verticalHeader().setDefaultSectionSize(42)
        self.tracks_table.setFocusPolicy(Qt.NoFocus)
        self.tracks_table.horizontalHeader().setHighlightSections(False)

        self._row_delegate = _NowPlayingDelegate(self.tracks_table)
        self.tracks_table.setItemDelegate(self._row_delegate)
        self.tracks_table.setContextMenuPolicy(Qt.CustomContextMenu)

        self._grid_scroll = QScrollArea()
        self._grid_scroll.setWidgetResizable(True)
        self._grid_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self._grid_container = QWidget()
        grid_outer = QVBoxLayout()
        grid_outer.setContentsMargins(12, 12, 12, 12)
        grid_outer.setSpacing(0)
        self._grid_container.setLayout(grid_outer)

        self._grid_inner = QWidget()
        self._grid_layout = QGridLayout()
        self._grid_layout.setSpacing(_GRID_SPACING)
        self._grid_layout.setContentsMargins(0, 0, 0, 0)
        self._grid_inner.setLayout(self._grid_layout)

        grid_outer.addWidget(self._grid_inner, alignment=Qt.AlignTop | Qt.AlignLeft)
        grid_outer.addStretch()

        self._grid_scroll.setWidget(self._grid_container)

        self._stack = QStackedWidget()
        self._stack.addWidget(self.tracks_table)
        self._stack.addWidget(self._grid_scroll)

        left_layout.addWidget(self._title_label)
        left_layout.addWidget(toolbar)
        left_layout.addWidget(self._stack)

        self._right_panel = QWidget()
        self._right_panel.setObjectName("RightPanel")
        self._right_panel.setFixedWidth(256)

        right_layout = QVBoxLayout()
        right_layout.setContentsMargins(20, 28, 20, 20)
        right_layout.setSpacing(0)
        self._right_panel.setLayout(right_layout)

        self._cover_title = QLabel("ОБЛОЖКА АЛЬБОМА")

        self.cover_label = QLabel("Нет обложки")
        self.cover_label.setFixedSize(216, 216)
        self.cover_label.setAlignment(Qt.AlignCenter)

        self.cover_info_label = QLabel("Выберите трек")
        self.cover_info_label.setWordWrap(True)

        right_layout.addWidget(self._cover_title)
        right_layout.addWidget(self.cover_label)
        right_layout.addWidget(self.cover_info_label)
        right_layout.addStretch()

        main_layout.addWidget(self._left_panel, 1)
        main_layout.addWidget(self._right_panel)

        self.add_folder_button.clicked.connect(self.choose_folder)
        self.search_input.textChanged.connect(self.on_search_changed)
        self.tracks_table.itemSelectionChanged.connect(self.on_track_selected)
        self.tracks_table.itemDoubleClicked.connect(self.on_track_double_clicked)
        self.tracks_table.customContextMenuRequested.connect(self._on_table_context_menu)
        self._list_btn.clicked.connect(lambda: self._switch_view("list"))
        self._grid_btn.clicked.connect(lambda: self._switch_view("grid"))

        self.show_tracks([], empty_message="Пока нет треков")
        self.clear_cover()

    def _switch_view(self, mode: str):
        self._view_mode = mode
        if mode == "grid":
            self._build_grid(self.view_model.filtered_tracks)
            self._stack.setCurrentIndex(1)
        else:
            self._stack.setCurrentIndex(0)
        c = ThemeManager.instance().colors
        self._list_btn.setStyleSheet(_view_button_style(c, mode == "list"))
        self._grid_btn.setStyleSheet(_view_button_style(c, mode == "grid"))

    def _build_grid(self, tracks):

        while self._grid_layout.count():
            item = self._grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._cards = []

        colors = ThemeManager.instance().colors

        if not tracks:
            lbl = QLabel("Пока нет треков")
            lbl.setStyleSheet(
                f"color: {colors.text_muted}; font-size: 14px; padding: 24px; background: transparent;"
            )
            self._grid_layout.addWidget(lbl, 0, 0)
            return

        for i, track in enumerate(tracks):
            card = TrackCard(track, i, colors)
            card.card_clicked.connect(self._on_card_clicked)
            card.card_double_clicked.connect(self._on_card_double_clicked)
            self._grid_layout.addWidget(card, i // _GRID_COLS, i % _GRID_COLS)
            self._cards.append(card)

        self._highlight_grid()

    def _on_card_clicked(self, index: int):
        if index < len(self.view_model.filtered_tracks):
            self.show_cover(self.view_model.filtered_tracks[index])

    def _on_card_double_clicked(self, index: int):
        if index < len(self.view_model.filtered_tracks):
            self.track_activated.emit(self.view_model.filtered_tracks, index)

    def set_current_track(self, track: Track):
        self._current_track = track
        self._highlight_list()
        self._highlight_grid()

    def _highlight_list(self):
        c = ThemeManager.instance().colors
        current_row = -1

        if self._current_track is not None:
            for row, track in enumerate(self.view_model.filtered_tracks):
                if track.path == self._current_track.path:
                    current_row = row
                    break

        self.tracks_table.clearSelection()
        self._row_delegate.set_state(current_row, c.accent)
        self.tracks_table.viewport().update()

    def _highlight_grid(self):
        for card in self._cards:
            is_current = (
                self._current_track is not None
                and card.track.path == self._current_track.path
            )
            card.set_current(is_current)

    def apply_theme(self, colors: ThemeColors):
        c = colors
        self.setStyleSheet(_library_style(c))
        self._left_panel.setStyleSheet(f"background-color: {c.bg_content};")
        self._title_label.setStyleSheet(_title_style(c))
        self.add_folder_button.setStyleSheet(_add_folder_button_style(c))
        self.search_input.setStyleSheet(_search_input_style(c))
        self.tracks_table.setStyleSheet(_table_style(c))

        self._grid_scroll.setStyleSheet(_grid_scroll_style(c))
        self._grid_scroll.viewport().setStyleSheet(f"background-color: {c.bg_content};")
        self._grid_container.setStyleSheet(f"background-color: {c.bg_content};")
        self._grid_inner.setStyleSheet(f"background-color: {c.bg_content};")

        self._right_panel.setStyleSheet(_right_panel_style(c))
        self.cover_label.setStyleSheet(_cover_label_style(c))
        self._cover_title.setStyleSheet(_cover_title_style(c))
        self.cover_info_label.setStyleSheet(_cover_info_style(c))

        is_list = self._view_mode == "list"
        self._list_btn.setStyleSheet(_view_button_style(c, is_list))
        self._grid_btn.setStyleSheet(_view_button_style(c, not is_list))

        for card in self._cards:
            card.apply_colors(c)

        self._highlight_list()

    def choose_folder(self):
        folder_path = QFileDialog.getExistingDirectory(
            self,
            "Выберите папку с музыкой",
            "",
            QFileDialog.ShowDirsOnly | QFileDialog.DontUseNativeDialog,
        )

        if not folder_path:
            return

        self._load_folder(folder_path)

    def restore_folder(self, folder_path: str):
        if folder_path and Path(folder_path).is_dir():
            self._load_folder(folder_path)

    def _load_folder(self, folder_path: str):
        tracks = self.view_model.load_folder(folder_path)
        self.show_tracks(tracks, empty_message="В выбранной папке нет аудиофайлов")
        self.clear_cover()
        self.folder_loaded.emit(folder_path)

    def on_search_changed(self, text: str):
        tracks = self.view_model.filter_tracks(text)
        self.show_tracks(tracks, empty_message="Ничего не найдено")
        self.clear_cover()

    def show_tracks(self, tracks, empty_message="Пока нет треков"):

        self.tracks_table.clearContents()

        if not tracks:
            self.tracks_table.setRowCount(1)
            empty_item = QTableWidgetItem(empty_message)
            empty_item.setForeground(Qt.GlobalColor.darkGray)
            self.tracks_table.setItem(0, 0, empty_item)
            self.tracks_table.setItem(0, 1, QTableWidgetItem("-"))
            self.tracks_table.setItem(0, 2, QTableWidgetItem("-"))
            self.tracks_table.setItem(0, 3, QTableWidgetItem("-"))
            self.tracks_table.setItem(0, 4, QTableWidgetItem("00:00"))
        else:
            self.tracks_table.setRowCount(len(tracks))
            for row, track in enumerate(tracks):
                self.tracks_table.setItem(row, 0, QTableWidgetItem(track.title))
                self.tracks_table.setItem(row, 1, QTableWidgetItem(track.artist))
                self.tracks_table.setItem(row, 2, QTableWidgetItem(track.album))
                self.tracks_table.setItem(row, 3, QTableWidgetItem(track.genre))
                self.tracks_table.setItem(row, 4, QTableWidgetItem(track.duration_text))

        self.tracks_table.clearSelection()
        self._highlight_list()

        if self._view_mode == "grid":
            self._build_grid(tracks)

    def on_track_selected(self):
        selected_row = self.tracks_table.currentRow()
        if selected_row < 0 or selected_row >= len(self.view_model.filtered_tracks):
            self.clear_cover()
            return

        self.show_cover(self.view_model.filtered_tracks[selected_row])

    def on_track_double_clicked(self):
        selected_row = self.tracks_table.currentRow()
        if selected_row < 0 or selected_row >= len(self.view_model.filtered_tracks):
            return

        self.track_activated.emit(self.view_model.filtered_tracks, selected_row)

    def show_cover(self, track: Track):
        pixmap = QPixmap()

        if track.cover_data:
            pixmap.loadFromData(track.cover_data)
        elif track.cover_path is not None:
            pixmap = QPixmap(str(track.cover_path))

        if pixmap.isNull():
            self.clear_cover(track.title)
            return

        scaled_pixmap = pixmap.scaled(
            216,
            216,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )
        self.cover_label.setPixmap(scaled_pixmap)
        self.cover_label.setText("")
        self.cover_info_label.setText(f"{track.artist} — {track.title}")

    def clear_cover(self, track_title: str = ""):
        self.cover_label.clear()
        self.cover_label.setText("Нет обложки")
        if track_title:
            self.cover_info_label.setText(track_title)
        else:
            self.cover_info_label.setText("Выберите трек")

    def set_playback_vm(self, playback_vm):
        self._playback_vm = playback_vm

    def set_playlists_vm(self, playlists_vm):
        self._playlists_vm = playlists_vm

    def _on_row_moved(self, src: int, dst: int):
        ft = self.view_model.filtered_tracks
        if not (0 <= src < len(ft) and 0 <= dst < len(ft)):
            return
        track = ft.pop(src)
        ft.insert(dst, track)

        if not self.search_input.text():
            self.view_model.tracks = list(ft)
        self.show_tracks(ft)
        self.tracks_table.selectRow(dst)

    def _paths_for_drag(self, row: int) -> list[str]:
        tracks = self.view_model.filtered_tracks
        if not (0 <= row < len(tracks)):
            return []
        return [str(tracks[row].path)]

    def _on_table_context_menu(self, pos):
        row = self.tracks_table.indexAt(pos).row()
        tracks = self.view_model.filtered_tracks
        if not (0 <= row < len(tracks)):
            return
        track = tracks[row]
        self._show_track_menu(track, self.tracks_table.viewport().mapToGlobal(pos))

    def _show_track_menu(self, track: Track, global_pos):
        menu = QMenu(self)
        play_action = QAction("▶ Воспроизвести сейчас", menu)
        enqueue_action = QAction("＋ В очередь", menu)
        play_next_action = QAction("↗ Играть следующим", menu)
        menu.addAction(play_action)
        menu.addAction(enqueue_action)
        menu.addAction(play_next_action)

        actions_map = {}
        if self._playlists_vm is not None:
            menu.addSeparator()
            submenu = QMenu("Добавить в плейлист", menu)
            playlists = self._playlists_vm.playlists
            if playlists:
                for p in playlists:
                    act = QAction(p.name, submenu)
                    submenu.addAction(act)
                    actions_map[id(act)] = ("existing", p.id, act)
                submenu.addSeparator()
            new_act = QAction("＋ Новый плейлист…", submenu)
            submenu.addAction(new_act)
            actions_map[id(new_act)] = ("new", None, new_act)
            menu.addMenu(submenu)

        chosen = menu.exec(global_pos)
        if chosen is None:
            return

        if chosen is play_action:
            if self._playback_vm is not None:
                self._playback_vm.play_now(track)
            return
        if chosen is enqueue_action:
            if self._playback_vm is not None:
                self._playback_vm.enqueue(track)
            return
        if chosen is play_next_action:
            if self._playback_vm is not None:
                self._playback_vm.enqueue_next(track)
            return

        info = actions_map.get(id(chosen))
        if info is None or self._playlists_vm is None:
            return
        kind, playlist_id, _ = info
        if kind == "existing":
            self._playlists_vm.add_tracks_to_playlist(playlist_id, [str(track.path)])
        elif kind == "new":
            from PySide6.QtWidgets import QInputDialog

            name, ok = QInputDialog.getText(
                self, "Новый плейлист", "Название:", text="Мой плейлист"
            )
            if ok and name.strip():
                playlist = self._playlists_vm.create_playlist(name.strip())
                self._playlists_vm.add_tracks_to_playlist(
                    playlist.id, [str(track.path)]
                )
