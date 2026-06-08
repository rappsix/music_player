from PySide6.QtCore import QObject, Signal

from app.core.utils import format_duration
from app.models.playback_state import PlaybackState, PlaybackStatus, RepeatMode
from app.models.queue import PlaybackQueue
from app.models.track import Track
from app.services.audio_player_service import AudioPlayerService

class PlaybackViewModel(QObject):
    track_changed = Signal(object)
    queue_changed = Signal()
    current_index_changed = Signal(int)
    playback_error = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.player_service = AudioPlayerService()
        self.state = PlaybackState()
        self.queue = PlaybackQueue(self)

        self.queue.queue_changed.connect(self.queue_changed)
        self.queue.current_index_changed.connect(self.current_index_changed)

        self.player_service.position_changed.connect(self._on_position_changed)
        self.player_service.duration_changed.connect(self._on_duration_changed)
        self.player_service.playback_finished.connect(self._on_playback_finished)
        self.player_service.playback_error.connect(self.playback_error.emit)

        self.player_service.set_volume(self.state.volume)

    def set_playlist(self, tracks: list[Track], start_index: int):
        self.queue.set_tracks(tracks, start_index)

    def enqueue(self, track: Track):
        self.queue.add(track)

    def enqueue_many(self, tracks: list[Track]):
        self.queue.extend(tracks)

    def enqueue_next(self, track: Track):
        self.queue.add_next(track)

    def clear_queue(self):
        self.queue.clear()
        self.stop()
        self.state.current_track = None
        self.state.current_position_seconds = 0
        self.state.total_duration_seconds = 0
        self.track_changed.emit(None)

    def remove_from_queue(self, index: int):
        was_current = index == self.queue.current_index
        if not self.queue.remove(index):
            return
        if was_current:
            current = self.queue.current_track
            if current is None:
                self.stop()
                self.state.current_track = None
                self.state.current_position_seconds = 0
                self.state.total_duration_seconds = 0
                self.track_changed.emit(None)
            else:
                self.load_track(current)
                self.play()
                self.track_changed.emit(current)

    def play_now(self, track: Track):
        existing = -1
        for i, t in enumerate(self.queue.tracks):
            if t.path == track.path:
                existing = i
                break

        if existing >= 0:
            self.queue.set_current(existing)
        elif self.queue.is_empty():
            self.queue.add(track)
        else:
            insert_pos = self.queue.current_index + 1
            self.queue.insert(insert_pos, track)
            self.queue.set_current(insert_pos)

        self.load_track(self.queue.current_track)
        self.play()
        self.track_changed.emit(self.queue.current_track)

    def play_from_queue(self, index: int):
        if not self.queue.set_current(index):
            return
        track = self.queue.current_track
        if track is None:
            return
        self.load_track(track)
        self.play()
        self.track_changed.emit(track)

    def load_track(self, track: Track):
        self.state.current_track = track
        self.state.current_position_seconds = 0
        self.state.total_duration_seconds = track.duration_seconds
        self.state.is_stream = track.is_stream
        self.player_service.load_track(track)

    def play_stream(self, track: Track):
        self.stop()
        self.queue.set_tracks([track], 0)
        self.load_track(track)
        self.play()
        self.track_changed.emit(track)

    def reload_current(self):
        track = self.queue.current_track
        if track is None:
            return
        self.load_track(track)
        self.play()
        self.track_changed.emit(track)

    def play_track(self, track: Track):
        self.load_track(track)
        self.play()
        self.track_changed.emit(track)

    def play_track_at_index(self, index: int):
        if not self.queue.set_current(index):
            return
        track = self.queue.current_track
        if track is None:
            return
        self.load_track(track)
        self.play()
        self.track_changed.emit(track)

    def play(self):
        if self.state.current_track is None:
            return
        self.player_service.play()
        self.state.status = PlaybackStatus.PLAYING

    def pause(self):
        if self.state.current_track is None:
            return
        self.player_service.pause()
        self.state.status = PlaybackStatus.PAUSED

    def stop(self):
        if self.state.current_track is None:
            return
        self.player_service.stop()
        self.state.status = PlaybackStatus.STOPPED
        self.state.current_position_seconds = 0

    def play_next(self):
        next_index = self.queue.next_index(
            self.state.repeat_mode, self.state.shuffle_enabled, manual=True
        )
        if next_index is None:
            return
        self.play_track_at_index(next_index)

    def play_previous(self):
        previous_index = self.queue.previous_index(
            self.state.repeat_mode, self.state.shuffle_enabled
        )
        if previous_index is None:
            return
        self.play_track_at_index(previous_index)

    def set_volume(self, volume: int):
        self.state.volume = volume
        self.player_service.set_volume(volume)

    def seek(self, position_ms: int):
        if self.state.current_track is None:
            return
        self.player_service.set_position(position_ms)

    def toggle_repeat_mode(self):
        if self.state.repeat_mode == RepeatMode.OFF:
            self.state.repeat_mode = RepeatMode.ONE
        elif self.state.repeat_mode == RepeatMode.ONE:
            self.state.repeat_mode = RepeatMode.ALL
        else:
            self.state.repeat_mode = RepeatMode.OFF
        return self.state.repeat_mode

    def toggle_shuffle(self):
        self.state.shuffle_enabled = not self.state.shuffle_enabled
        return self.state.shuffle_enabled

    def get_now_playing_text(self) -> str:
        if self.state.current_track is None:
            return "Сейчас ничего не играет"
        return f"{self.state.current_track.artist} — {self.state.current_track.title}"

    def get_time_text(self) -> str:
        current_text = format_duration(self.state.current_position_seconds)
        total_text = format_duration(self.state.total_duration_seconds)
        return f"{current_text} / {total_text}"

    def get_duration_ms(self) -> int:
        return self.state.total_duration_seconds * 1000

    def get_position_ms(self) -> int:
        return self.state.current_position_seconds * 1000

    def has_track(self) -> bool:
        return self.state.current_track is not None

    def can_go_next(self) -> bool:
        if self.queue.is_empty():
            return False
        if self.state.shuffle_enabled and len(self.queue) > 1:
            return True
        if self.queue.current_index < len(self.queue) - 1:
            return True
        return self.state.repeat_mode in (RepeatMode.ALL, RepeatMode.ONE)

    def can_go_previous(self) -> bool:
        if self.queue.is_empty():
            return False
        if self.state.shuffle_enabled and len(self.queue) > 1:
            return True
        if self.queue.current_index > 0:
            return True
        return self.state.repeat_mode in (RepeatMode.ALL, RepeatMode.ONE)

    @property
    def playlist(self) -> list[Track]:
        return self.queue.tracks

    @property
    def current_index(self) -> int:
        return self.queue.current_index

    def _on_position_changed(self, position_ms: int):
        self.state.current_position_seconds = position_ms // 1000

    def _on_duration_changed(self, duration_ms: int):
        duration_seconds = duration_ms // 1000
        if duration_seconds > 0:
            self.state.total_duration_seconds = duration_seconds

    def _on_playback_finished(self):
        if self.state.repeat_mode == RepeatMode.ONE and self.queue.current_index >= 0:
            self.play_track_at_index(self.queue.current_index)
            return

        next_index = self.queue.next_index(
            self.state.repeat_mode, self.state.shuffle_enabled, manual=False
        )
        if next_index is not None:
            self.play_track_at_index(next_index)
            return

        self.state.status = PlaybackStatus.STOPPED
        self.state.current_position_seconds = 0
