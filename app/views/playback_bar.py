import sys

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from app.core.theme import ThemeColors, ThemeManager

def _symbol_font(size: int) -> QFont:
    family = "Segoe UI Symbol" if sys.platform == "win32" else ""
    f = QFont(family, size)
    return f
from app.models.playback_state import PlaybackStatus
from app.viewmodels.playback_viewmodel import PlaybackViewModel

def _bar_style(c: ThemeColors) -> str:
    return f"""
        QWidget#PlaybackBar {{
            background-color: {c.bg_bar};
            border-top: 1px solid {c.border};
        }}
    """

def _now_playing_style(c: ThemeColors) -> str:
    return f"""
        QLabel {{
            color: {c.text_primary};
            font-size: 15px;
            font-weight: 600;
            letter-spacing: 0.3px;
            background: transparent;
        }}
    """

def _time_label_style(c: ThemeColors) -> str:
    return f"""
        QLabel {{
            color: {c.text_muted};
            font-size: 12px;
            font-weight: 400;
            background: transparent;
            min-width: 90px;
        }}
    """

def _volume_label_style(c: ThemeColors) -> str:
    return f"""
        QLabel {{
            color: {c.text_muted};
            font-size: 12px;
            background: transparent;
        }}
    """

def _progress_slider_style(c: ThemeColors) -> str:
    return f"""
        QSlider::groove:horizontal {{
            background: {c.track_color};
            height: 4px;
            border-radius: 2px;
            margin: 0px;
        }}
        QSlider::sub-page:horizontal {{
            background: {c.accent};
            height: 4px;
            border-radius: 2px;
        }}
        QSlider::handle:horizontal {{
            background: {c.accent};
            border: 2px solid {c.bg_bar};
            width: 14px;
            height: 14px;
            margin: -5px 0;
            border-radius: 7px;
        }}
        QSlider::handle:horizontal:hover {{
            background: {c.accent_hover};
            width: 16px;
            height: 16px;
            margin: -6px 0;
            border-radius: 8px;
        }}
        QSlider::handle:horizontal:disabled {{
            background: {c.track_color};
        }}
        QSlider::groove:horizontal:disabled {{
            background: {c.border_light};
        }}
        QSlider::sub-page:horizontal:disabled {{
            background: {c.border_light};
        }}
    """

def _volume_slider_style(c: ThemeColors) -> str:
    return f"""
        QSlider::groove:horizontal {{
            background: {c.track_color};
            height: 3px;
            border-radius: 2px;
            margin: 0px;
        }}
        QSlider::sub-page:horizontal {{
            background: {c.accent};
            height: 3px;
            border-radius: 2px;
        }}
        QSlider::handle:horizontal {{
            background: {c.bg_content if c.name == "light" else "#ffffff"};
            border: 2px solid {c.accent};
            width: 12px;
            height: 12px;
            margin: -5px 0;
            border-radius: 6px;
        }}
        QSlider::handle:horizontal:hover {{
            background: {c.accent_hover};
            border-color: {c.accent_hover};
        }}
    """

def _transport_button_style(c: ThemeColors) -> str:
    return f"""
        QPushButton {{
            background-color: transparent;
            color: {c.text_primary};
            border: 1.5px solid {c.border};
            border-radius: 20px;
            padding: 0px;
            font-size: 18px;
            min-width: 40px;
            max-width: 40px;
            min-height: 40px;
            max-height: 40px;
        }}
        QPushButton:hover {{
            border-color: {c.accent};
            color: {c.text_primary};
            background-color: rgba(124, 77, 255, 0.15);
        }}
        QPushButton:pressed {{
            background-color: rgba(124, 77, 255, 0.3);
            border-color: {c.accent};
        }}
        QPushButton:disabled {{
            color: {c.text_disabled};
            border-color: {c.border_light};
        }}
    """

def _play_button_style(c: ThemeColors) -> str:
    return f"""
        QPushButton {{
            background-color: {c.accent};
            color: #ffffff;
            border: none;
            border-radius: 26px;
            padding: 0px;
            font-size: 22px;
            min-width: 52px;
            max-width: 52px;
            min-height: 52px;
            max-height: 52px;
        }}
        QPushButton:hover {{
            background-color: {c.accent_hover};
        }}
        QPushButton:pressed {{
            background-color: {c.accent_press};
        }}
        QPushButton:disabled {{
            background-color: {c.bg_btn};
            color: {c.text_disabled};
        }}
    """

def _toggle_button_style(c: ThemeColors) -> str:
    return f"""
        QPushButton {{
            background-color: transparent;
            color: {c.text_muted};
            border: none;
            border-radius: 6px;
            padding: 5px 10px;
            font-size: 12px;
            font-weight: 500;
        }}
        QPushButton:hover {{
            color: {c.text_primary};
            background-color: {c.bg_btn};
        }}
        QPushButton:checked {{
            color: {c.accent};
            background-color: {c.bg_btn};
        }}
    """

class PlaybackBar(QWidget):
    track_changed = Signal(object)

    def __init__(self):
        super().__init__()

        self.view_model = PlaybackViewModel()
        self.is_user_seeking = False
        self._last_emitted_track = None

        self.setObjectName("PlaybackBar")
        self.setFixedHeight(130)

        root_layout = QVBoxLayout()
        root_layout.setContentsMargins(24, 10, 24, 10)
        root_layout.setSpacing(8)
        self.setLayout(root_layout)

        top_row = QHBoxLayout()
        top_row.setSpacing(12)

        self.now_playing_label = QLabel("Сейчас ничего не играет")

        self.time_label = QLabel("00:00 / 00:00")
        self.time_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        top_row.addWidget(self.now_playing_label)
        top_row.addStretch()
        top_row.addWidget(self.time_label)

        self.progress_slider = QSlider(Qt.Horizontal)
        self.progress_slider.setRange(0, 0)
        self.progress_slider.setValue(0)
        self.progress_slider.setFixedHeight(20)

        controls_row = QHBoxLayout()
        controls_row.setSpacing(6)

        self.prev_button = QPushButton("⏮")
        self.prev_button.setToolTip("Предыдущий трек")
        self.prev_button.setFont(_symbol_font(18))

        self.play_button = QPushButton("▶")
        self.play_button.setToolTip("Воспроизвести")
        self.play_button.setFont(_symbol_font(22))

        self.stop_button = QPushButton("⏹")
        self.stop_button.setToolTip("Остановить")
        self.stop_button.setFont(_symbol_font(18))

        self.next_button = QPushButton("⏭")
        self.next_button.setToolTip("Следующий трек")
        self.next_button.setFont(_symbol_font(18))

        self.repeat_button = QPushButton("↻ Без повтора")
        self.repeat_button.setCheckable(True)

        self.shuffle_button = QPushButton("⇄ Перемешать")
        self.shuffle_button.setCheckable(True)

        self.volume_label = QLabel("🔊")

        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(50)
        self.volume_slider.setFixedWidth(120)

        controls_row.addWidget(self.prev_button)
        controls_row.addWidget(self.play_button)
        controls_row.addWidget(self.stop_button)
        controls_row.addWidget(self.next_button)
        controls_row.addSpacing(8)
        controls_row.addWidget(self.repeat_button)
        controls_row.addWidget(self.shuffle_button)
        controls_row.addStretch()
        controls_row.addWidget(self.volume_label)
        controls_row.addSpacing(4)
        controls_row.addWidget(self.volume_slider)

        root_layout.addLayout(top_row)
        root_layout.addWidget(self.progress_slider)
        root_layout.addLayout(controls_row)

        self.play_button.clicked.connect(self.on_play_pause_clicked)
        self.stop_button.clicked.connect(self.on_stop_clicked)
        self.prev_button.clicked.connect(self.on_prev_clicked)
        self.next_button.clicked.connect(self.on_next_clicked)
        self.volume_slider.valueChanged.connect(self.on_volume_changed)

        self.progress_slider.sliderPressed.connect(self.on_slider_pressed)
        self.progress_slider.sliderReleased.connect(self.on_slider_released)

        self.repeat_button.clicked.connect(self.on_repeat_clicked)
        self.shuffle_button.clicked.connect(self.on_shuffle_clicked)

        self.view_model.player_service.position_changed.connect(self.update_position)
        self.view_model.player_service.duration_changed.connect(self.update_duration)
        self.view_model.player_service.playback_finished.connect(self.refresh_ui)
        self.view_model.track_changed.connect(lambda _t: self.refresh_ui())
        self.view_model.queue_changed.connect(self.refresh_ui)

        self.refresh_ui()

    def apply_theme(self, colors: ThemeColors):
        c = colors
        self.setStyleSheet(_bar_style(c))
        self.now_playing_label.setStyleSheet(_now_playing_style(c))
        self.time_label.setStyleSheet(_time_label_style(c))
        self.volume_label.setStyleSheet(_volume_label_style(c))
        self.progress_slider.setStyleSheet(_progress_slider_style(c))
        self.volume_slider.setStyleSheet(_volume_slider_style(c))

        transport = _transport_button_style(c)
        self.prev_button.setStyleSheet(transport)
        self.stop_button.setStyleSheet(transport)
        self.next_button.setStyleSheet(transport)

        self.play_button.setStyleSheet(_play_button_style(c))

        toggle = _toggle_button_style(c)
        self.repeat_button.setStyleSheet(toggle)
        self.shuffle_button.setStyleSheet(toggle)

    def start_playlist(self, tracks, index: int):
        self.view_model.set_playlist(tracks, index)
        self.view_model.play_track_at_index(index)
        self.refresh_ui()

    def on_play_pause_clicked(self):
        if self.view_model.state.status == PlaybackStatus.PLAYING:
            self.view_model.pause()
        else:
            self.view_model.play()
        self.refresh_ui()

    def on_stop_clicked(self):
        self.view_model.stop()
        self.progress_slider.setValue(0)
        self.time_label.setText(self.view_model.get_time_text())
        self.refresh_ui()

    def on_prev_clicked(self):
        self.view_model.play_previous()
        self.progress_slider.setValue(0)
        self.refresh_ui()

    def on_next_clicked(self):
        self.view_model.play_next()
        self.progress_slider.setValue(0)
        self.refresh_ui()

    def on_volume_changed(self, value: int):
        self.view_model.set_volume(value)

    def on_slider_pressed(self):
        self.is_user_seeking = True

    def on_slider_released(self):
        self.is_user_seeking = False
        self.view_model.seek(self.progress_slider.value())

    def on_repeat_clicked(self):
        mode = self.view_model.toggle_repeat_mode()
        self.repeat_button.setText(self._repeat_button_text(mode.value))
        self.update_buttons_state()

    def on_shuffle_clicked(self):
        enabled = self.view_model.toggle_shuffle()
        self.shuffle_button.setText("⇄ Перемешать: Вкл" if enabled else "⇄ Перемешать")
        self.update_buttons_state()

    def update_position(self, position_ms: int):
        if self.view_model.state.is_stream:
            return
        if not self.is_user_seeking:
            self.progress_slider.blockSignals(True)
            self.progress_slider.setValue(position_ms)
            self.progress_slider.blockSignals(False)

        self.time_label.setText(self.view_model.get_time_text())
        self.now_playing_label.setText(self.view_model.get_now_playing_text())
        self.update_buttons_state()

    def update_duration(self, duration_ms: int):
        if self.view_model.state.is_stream:
            return
        self.progress_slider.setRange(0, duration_ms)
        self.time_label.setText(self.view_model.get_time_text())
        self.now_playing_label.setText(self.view_model.get_now_playing_text())
        self.update_buttons_state()

    def refresh_ui(self):
        current = self.view_model.state.current_track
        if current is not self._last_emitted_track:
            self._last_emitted_track = current
            if current is not None:
                self.track_changed.emit(current)

        self.now_playing_label.setText(self.view_model.get_now_playing_text())

        current_track = self.view_model.state.current_track
        is_live = current_track.is_live if current_track else False
        if is_live:
            self.time_label.setText("● LIVE")
            self.progress_slider.setRange(0, 0)
            self.progress_slider.setValue(0)
        else:
            self.time_label.setText(self.view_model.get_time_text())
            duration_ms = self.view_model.get_duration_ms()
            self.progress_slider.setRange(0, duration_ms)
            if not self.is_user_seeking:
                self.progress_slider.setValue(self.view_model.get_position_ms())

        repeat_text = self._repeat_button_text(self.view_model.state.repeat_mode.value)
        self.repeat_button.setText(repeat_text)
        self.repeat_button.setChecked(self.view_model.state.repeat_mode.value != "off")

        shuffle_on = self.view_model.state.shuffle_enabled
        self.shuffle_button.setText("⇄ Перемешать: Вкл" if shuffle_on else "⇄ Перемешать")
        self.shuffle_button.setChecked(shuffle_on)

        self.update_buttons_state()

    def update_buttons_state(self):
        has_track = self.view_model.has_track()
        is_stream = self.view_model.state.is_stream

        track = self.view_model.state.current_track
        is_live = track.is_live if track else False

        self.play_button.setEnabled(has_track)
        self.stop_button.setEnabled(has_track)
        self.progress_slider.setEnabled(has_track and not is_live)

        if is_live:
            self.prev_button.setEnabled(False)
            self.next_button.setEnabled(False)
            self.repeat_button.setEnabled(False)
            self.shuffle_button.setEnabled(False)
        else:
            self.prev_button.setEnabled(self.view_model.can_go_previous())
            self.next_button.setEnabled(self.view_model.can_go_next())
            self.repeat_button.setEnabled(True)
            self.shuffle_button.setEnabled(True)

        if self.view_model.state.status == PlaybackStatus.PLAYING:
            self.play_button.setText("⏸")
            self.play_button.setToolTip("Пауза")
            self.play_button.setFont(_symbol_font(22))
        else:
            self.play_button.setText("▶")
            self.play_button.setToolTip("Воспроизвести")
            self.play_button.setFont(_symbol_font(22))

    def _repeat_button_text(self, value: str) -> str:
        if value == "off":
            return "↻ Без повтора"
        if value == "one":
            return "↻ Повтор трека"
        return "↻ Повтор плейлиста"
