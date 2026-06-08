import uuid
from dataclasses import dataclass, field
from pathlib import Path

from app.models.track import Track

@dataclass
class RadioStation:

    name: str
    url: str
    genre: str = ""
    country: str = ""
    bitrate: int = 0
    codec: str = ""
    source: str = "user"
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    @property
    def is_user(self) -> bool:
        return self.source == "user"

    @property
    def bitrate_text(self) -> str:
        return f"{self.bitrate} kbps" if self.bitrate else "—"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "url": self.url,
            "genre": self.genre,
            "country": self.country,
            "bitrate": self.bitrate,
            "codec": self.codec,
            "source": self.source,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "RadioStation":
        return cls(
            id=str(data.get("id") or uuid.uuid4()),
            name=str(data.get("name", "")).strip() or "Без названия",
            url=str(data.get("url", "")).strip(),
            genre=str(data.get("genre", "")),
            country=str(data.get("country", "")),
            bitrate=int(data.get("bitrate") or 0),
            codec=str(data.get("codec", "")),
            source=str(data.get("source", "user")),
        )

    def to_track(self) -> Track:
        return Track(
            path=Path(self.url),
            title=self.name,
            artist="📻 LIVE",
            album=self.genre or self.country or "Internet Radio",
            genre=self.genre,
            duration_seconds=0,
            duration_text="LIVE",
            stream_url=self.url,
            is_live=True,
        )
