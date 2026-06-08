from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

from app.models.track import Track

class AudioPlayerService(QObject):
    position_changed = Signal(int)
    duration_changed = Signal(int)
    playback_finished = Signal()
    playback_error = Signal(str)
    media_status_changed = Signal(str)

    def __init__(self):
        super().__init__()

        self.player = QMediaPlayer()
        self.audio_output = QAudioOutput()

        self.player.setAudioOutput(self.audio_output)
        self.audio_output.setVolume(0.5)

        self.player.positionChanged.connect(self.position_changed.emit)
        self.player.durationChanged.connect(self.duration_changed.emit)
        self.player.mediaStatusChanged.connect(self._on_media_status_changed)
        self.player.errorOccurred.connect(self._on_error)
        self.player.playbackStateChanged.connect(self._on_playback_state_changed)

        self.current_track: Track | None = None

    def load_track(self, track: Track):
        self.current_track = track
        if track.stream_url:
            self.player.setSource(QUrl(track.stream_url))
        else:
            self.player.setSource(QUrl.fromLocalFile(str(track.path)))

    def is_streaming(self) -> bool:
        return self.current_track is not None and self.current_track.is_stream

    def play(self):
        self.player.play()

    def pause(self):
        self.player.pause()

    def stop(self):
        self.player.stop()

    def set_volume(self, volume: int):
        volume = max(0, min(100, volume))
        self.audio_output.setVolume(volume / 100)

    def set_position(self, position_ms: int):
        self.player.setPosition(position_ms)

    def get_position(self) -> int:
        return self.player.position()

    def get_duration(self) -> int:
        return self.player.duration()

    def _on_media_status_changed(self, status):

        label_map = {
            QMediaPlayer.NoMedia: "Источник не выбран",
            QMediaPlayer.LoadingMedia: "Загрузка потока…",
            QMediaPlayer.LoadedMedia: "Поток загружен",
            QMediaPlayer.StalledMedia: "Поток приостановлен (буферизация)",
            QMediaPlayer.BufferingMedia: "Буферизация…",
            QMediaPlayer.BufferedMedia: "Готово к воспроизведению",
            QMediaPlayer.EndOfMedia: "Воспроизведение завершено",
            QMediaPlayer.InvalidMedia: "Неверный источник",
        }
        text = label_map.get(status)
        if text:
            self.media_status_changed.emit(text)

        if status == QMediaPlayer.EndOfMedia:
            self.playback_finished.emit()
        elif status == QMediaPlayer.InvalidMedia:
            label = self.current_track.title if self.current_track else "поток"
            self.playback_error.emit(f"Не удалось открыть «{label}» — неверный формат или мёртвая ссылка.")

    def _on_playback_state_changed(self, state):

        if state == QMediaPlayer.PlayingState:
            self.media_status_changed.emit("Воспроизводится")
        elif state == QMediaPlayer.PausedState:
            self.media_status_changed.emit("Пауза")

    def _on_error(self, error, error_string: str):
        if error == QMediaPlayer.NoError:
            return
        label = self.current_track.title if self.current_track else "источник"
        detail = error_string or str(error)
        self.playback_error.emit(f"Ошибка воспроизведения «{label}»: {detail}")
