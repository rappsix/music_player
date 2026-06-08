from dataclasses import dataclass
from pathlib import Path

@dataclass
class Track:
    path: Path
    title: str
    artist: str
    album: str
    genre: str
    duration_seconds: int
    duration_text: str
    cover_path: Path | None = None
    cover_data: bytes | None = None
    stream_url: str | None = None
    is_live: bool = False

    @property
    def is_stream(self) -> bool:
        return self.stream_url is not None
