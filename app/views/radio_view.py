from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.core.theme import ThemeColors, ThemeManager
from app.models.radio_station import RadioStation
from app.viewmodels.radio_viewmodel import RadioViewModel
from app.views.library_view import _NowPlayingDelegate, _search_input_style, _table_style

def _title_style(c: ThemeColors) -> str:
    return f"""
        QLabel {{
            color: {c.text_primary};
            font-size: 22px;
            font-weight: 700;
            padding-bottom: 4px;
        }}
    """

def _status_style(c: ThemeColors) -> str:
    return f"color: {c.text_muted}; font-size: 12px; background: transparent;"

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

class _AddStationDialog(QDialog):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("Добавить радиостанцию")
        self.setMinimumWidth(420)

        layout = QFormLayout(self)
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Например: My Favorite Station")
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("https://stream.example.com/...")
        self.genre_input = QLineEdit()
        self.genre_input.setPlaceholderText("Опционально")

        layout.addRow("Название:", self.name_input)
        layout.addRow("URL потока:", self.url_input)
        layout.addRow("Жанр:", self.genre_input)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Добавить")
        buttons.button(QDialogButtonBox.Cancel).setText("Отмена")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def get_values(self) -> tuple[str, str, str]:
        return (
            self.name_input.text().strip(),
            self.url_input.text().strip(),
            self.genre_input.text().strip(),
        )

class RadioView(QWidget):
    def __init__(self, vm: RadioViewModel):
        super().__init__()
        self._vm = vm
        self._displayed: list[RadioStation] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 16)
        root.setSpacing(12)

        self._title_label = QLabel("Радио")

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍  Поиск по названию, жанру, стране…")
        self.search_input.setClearButtonEnabled(True)

        self._add_btn = QPushButton("+ Добавить")
        self._import_btn = QPushButton("Импорт M3U/PLS")
        self._refresh_btn = QPushButton("Обновить из сети")

        toolbar.addWidget(self.search_input, 1)
        toolbar.addWidget(self._add_btn)
        toolbar.addWidget(self._import_btn)
        toolbar.addWidget(self._refresh_btn)

        self._status_label = QLabel("Готово")
        self._status_label.setWordWrap(False)
        self._status_label.setMaximumHeight(20)

        self._table = QTableWidget()
        self._table.setColumnCount(5)
        self._table.setHorizontalHeaderLabels(
            ["Название", "Жанр", "Страна", "Bitrate", "Источник"]
        )
        header = self._table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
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

        self.search_input.textChanged.connect(self._vm.set_search)
        self._add_btn.clicked.connect(self._on_add)
        self._import_btn.clicked.connect(self._on_import)
        self._refresh_btn.clicked.connect(self._vm.refresh_presets)
        self._table.itemDoubleClicked.connect(self._on_double_clicked)
        self._table.customContextMenuRequested.connect(self._on_context_menu)

        self._vm.stations_changed.connect(self._refresh)
        self._vm.status_message.connect(self._status_label.setText)
        self._vm.current_station_changed.connect(lambda _s: self._refresh())

        self._refresh()

    def _refresh(self):
        self._displayed = self._vm.stations()
        self._table.setRowCount(len(self._displayed))
        for row, st in enumerate(self._displayed):
            cells = [
                st.name,
                st.genre or "—",
                st.country or "—",
                st.bitrate_text,
                "Моя" if st.source == "user" else ("Сеть" if st.source == "online" else "Базовый"),
            ]
            for col, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if col == 4:
                    item.setTextAlignment(Qt.AlignCenter)
                self._table.setItem(row, col, item)

        current = self._vm.current_station
        row = -1
        if current is not None:
            for i, st in enumerate(self._displayed):
                if st.id == current.id:
                    row = i
                    break
        c = ThemeManager.instance().colors
        self._row_delegate.set_state(row, c.accent)
        self._table.viewport().update()

    def _on_add(self):
        dlg = _AddStationDialog(self)
        if dlg.exec() == QDialog.Accepted:
            name, url, genre = dlg.get_values()
            self._vm.add_station(name, url, genre)

    def _on_import(self):
        path, _filter = QFileDialog.getOpenFileName(
            self,
            "Импорт списка станций",
            "",
            "Плейлисты (*.m3u *.m3u8 *.pls);;Все файлы (*)",
        )
        if not path:
            return
        self._vm.import_from_file(path)

    def _on_double_clicked(self, item):
        row = item.row()
        if not (0 <= row < len(self._displayed)):
            return
        self._vm.play_station(self._displayed[row])

    def _on_context_menu(self, pos):
        row = self._table.indexAt(pos).row()
        if not (0 <= row < len(self._displayed)):
            return
        station = self._displayed[row]

        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { color: #1a1a1a; background-color: #ffffff; border: 1px solid #cccccc; }"
            "QMenu::item:selected { background-color: #e8e0ff; color: #1a1a1a; }"
            "QMenu::separator { background-color: #e0e0e0; height: 1px; margin: 4px 8px; }"
        )
        play_action = QAction("▶ Слушать", menu)
        copy_url_action = QAction("📋 Копировать URL", menu)
        menu.addAction(play_action)
        menu.addAction(copy_url_action)

        delete_action: QAction | None = None
        if station.source == "user":
            menu.addSeparator()
            delete_action = QAction("✕ Удалить", menu)
            menu.addAction(delete_action)

        chosen = menu.exec(self._table.viewport().mapToGlobal(pos))
        if chosen is play_action:
            self._vm.play_station(station)
        elif chosen is copy_url_action:
            from PySide6.QtWidgets import QApplication
            QApplication.clipboard().setText(station.url)
            self._status_label.setText("URL скопирован в буфер обмена.")
        elif delete_action is not None and chosen is delete_action:
            msg = QMessageBox(self)
            msg.setWindowTitle("Удалить станцию?")
            msg.setText(f"Удалить «{station.name}» из списка?")
            msg.setIcon(QMessageBox.Question)
            yes_btn = msg.addButton("Да", QMessageBox.YesRole)
            msg.addButton("Нет", QMessageBox.NoRole)
            msg.setDefaultButton(yes_btn)
            msg.exec()
            if msg.clickedButton() is yes_btn:
                self._vm.remove_station(station.id)

    def apply_theme(self, colors: ThemeColors):
        c = colors
        self.setStyleSheet(f"background-color: {c.bg_content}; color: {c.text_primary};")
        self._title_label.setStyleSheet(_title_style(c))
        self._status_label.setStyleSheet(_status_style(c))
        self.search_input.setStyleSheet(_search_input_style(c))
        self._table.setStyleSheet(_table_style(c))
        self._add_btn.setStyleSheet(_accent_button_style(c))
        self._import_btn.setStyleSheet(_secondary_button_style(c))
        self._refresh_btn.setStyleSheet(_secondary_button_style(c))
        self._refresh()
