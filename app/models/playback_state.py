from dataclasses import dataclass
from enum import Enum

from app.models.track import Track

class PlaybackStatus(Enum):
    STOPPED = "stopped"
    PLAYING = "playing"
    PAUSED = "paused"

class RepeatMode(Enum):
    OFF = "off"
    ONE = "one"
    ALL = "all"

@dataclass
class PlaybackState:
    current_track: Track | None = None
    status: PlaybackStatus = PlaybackStatus.STOPPED
    current_position_seconds: int = 0
    total_duration_seconds: int = 0
    volume: int = 50
    repeat_mode: RepeatMode = RepeatMode.OFF
    shuffle_enabled: bool = False
    is_stream: bool = False
