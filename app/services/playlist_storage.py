import json
import os
from pathlib import Path

from PySide6.QtCore import QStandardPaths

from app.models.playlist import Playlist

class PlaylistStorage:

    SCHEMA_VERSION = 1
    FILENAME = "playlists.json"

    def __init__(self, override_path: Path | None = None):
        if override_path is not None:
            self._path = override_path
        else:
            base = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
            if not base:
                base = str(Path.home() / ".music_player")
            self._path = Path(base) / self.FILENAME

    @property
    def path(self) -> Path:
        return self._path

    def load(self) -> list[Playlist]:
        if not self._path.exists():
            return []

        try:
            raw = self._path.read_text(encoding="utf-8")
            data = json.loads(raw)
        except (OSError, json.JSONDecodeError):
            return []

        items = data.get("playlists") if isinstance(data, dict) else None
        if not isinstance(items, list):
            return []

        result: list[Playlist] = []
        for item in items:
            if isinstance(item, dict):
                try:
                    result.append(Playlist.from_dict(item))
                except Exception:
                    continue
        return result

    def save(self, playlists: list[Playlist]):
        self._path.parent.mkdir(parents=True, exist_ok=True)

        payload = {
            "version": self.SCHEMA_VERSION,
            "playlists": [p.to_dict() for p in playlists],
        }

        tmp_path = self._path.with_suffix(self._path.suffix + ".tmp")
        tmp_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.replace(tmp_path, self._path)
