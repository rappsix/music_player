import uuid
from dataclasses import dataclass, field
from datetime import datetime

def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")

@dataclass
class Playlist:
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    name: str = "Новый плейлист"
    track_paths: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=_now_iso)
    updated_at: str = field(default_factory=_now_iso)

    def touch(self):
        self.updated_at = _now_iso()

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "track_paths": list(self.track_paths),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Playlist":
        return cls(
            id=str(data.get("id") or uuid.uuid4().hex[:8]),
            name=str(data.get("name") or "Без названия"),
            track_paths=[str(p) for p in (data.get("track_paths") or [])],
            created_at=str(data.get("created_at") or _now_iso()),
            updated_at=str(data.get("updated_at") or _now_iso()),
        )
