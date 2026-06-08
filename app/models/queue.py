import random

from PySide6.QtCore import QObject, Signal

from app.models.playback_state import RepeatMode
from app.models.track import Track

class PlaybackQueue(QObject):
    queue_changed = Signal()
    current_index_changed = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._tracks: list[Track] = []
        self._current_index: int = -1

    @property
    def tracks(self) -> list[Track]:
        return list(self._tracks)

    @property
    def current_index(self) -> int:
        return self._current_index

    @property
    def current_track(self) -> Track | None:
        if 0 <= self._current_index < len(self._tracks):
            return self._tracks[self._current_index]
        return None

    def __len__(self) -> int:
        return len(self._tracks)

    def is_empty(self) -> bool:
        return not self._tracks

    def set_tracks(self, tracks: list[Track], start_index: int = 0):
        self._tracks = list(tracks)
        if not self._tracks:
            self._current_index = -1
        else:
            self._current_index = max(0, min(start_index, len(self._tracks) - 1))
        self.queue_changed.emit()
        self.current_index_changed.emit(self._current_index)

    def add(self, track: Track):
        self._tracks.append(track)
        if self._current_index < 0:
            self._current_index = 0
            self.current_index_changed.emit(self._current_index)
        self.queue_changed.emit()

    def extend(self, tracks: list[Track]):
        if not tracks:
            return
        was_empty = not self._tracks
        self._tracks.extend(tracks)
        if was_empty:
            self._current_index = 0
            self.current_index_changed.emit(self._current_index)
        self.queue_changed.emit()

    def add_next(self, track: Track):
        if self._current_index < 0:
            self.add(track)
            return
        self._tracks.insert(self._current_index + 1, track)
        self.queue_changed.emit()

    def insert(self, index: int, track: Track):
        index = max(0, min(index, len(self._tracks)))
        self._tracks.insert(index, track)
        if self._current_index < 0:
            self._current_index = 0
            self.current_index_changed.emit(self._current_index)
        elif index <= self._current_index:
            self._current_index += 1
            self.current_index_changed.emit(self._current_index)
        self.queue_changed.emit()

    def remove(self, index: int) -> bool:
        if not (0 <= index < len(self._tracks)):
            return False
        removed_current = index == self._current_index
        del self._tracks[index]

        if not self._tracks:
            self._current_index = -1
        elif index < self._current_index:
            self._current_index -= 1
        elif removed_current:
            if self._current_index >= len(self._tracks):
                self._current_index = len(self._tracks) - 1

        self.queue_changed.emit()
        self.current_index_changed.emit(self._current_index)
        return True

    def clear(self):
        self._tracks = []
        self._current_index = -1
        self.queue_changed.emit()
        self.current_index_changed.emit(self._current_index)

    def set_current(self, index: int) -> bool:
        if not (0 <= index < len(self._tracks)):
            return False
        self._current_index = index
        self.current_index_changed.emit(self._current_index)
        return True

    def move(self, from_index: int, to_index: int) -> bool:
        if not (0 <= from_index < len(self._tracks)):
            return False
        to_index = max(0, min(to_index, len(self._tracks) - 1))
        if from_index == to_index:
            return False
        track = self._tracks.pop(from_index)
        self._tracks.insert(to_index, track)

        if self._current_index == from_index:
            self._current_index = to_index
        elif from_index < self._current_index <= to_index:
            self._current_index -= 1
        elif to_index <= self._current_index < from_index:
            self._current_index += 1

        self.queue_changed.emit()
        self.current_index_changed.emit(self._current_index)
        return True

    def next_index(self, repeat_mode: RepeatMode, shuffle: bool, manual: bool = False) -> int | None:
        if not self._tracks:
            return None
        if self._current_index < 0:
            return 0

        if shuffle and len(self._tracks) > 1:
            choices = [i for i in range(len(self._tracks)) if i != self._current_index]
            return random.choice(choices)

        next_idx = self._current_index + 1
        if next_idx < len(self._tracks):
            return next_idx
        if repeat_mode in (RepeatMode.ALL, RepeatMode.ONE) and manual:
            return 0
        if repeat_mode == RepeatMode.ALL:
            return 0
        return None

    def previous_index(self, repeat_mode: RepeatMode, shuffle: bool) -> int | None:
        if not self._tracks:
            return None
        if self._current_index < 0:
            return 0

        if shuffle and len(self._tracks) > 1:
            choices = [i for i in range(len(self._tracks)) if i != self._current_index]
            return random.choice(choices)

        prev_idx = self._current_index - 1
        if prev_idx >= 0:
            return prev_idx
        if repeat_mode in (RepeatMode.ALL, RepeatMode.ONE):
            return len(self._tracks) - 1
        return None
