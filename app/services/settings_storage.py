import json
import os
from pathlib import Path

from PySide6.QtCore import QStandardPaths

class SettingsStorage:

    FILENAME = "settings.json"

    def __init__(self, override_path: Path | None = None):
        if override_path is not None:
            self._path = override_path
        else:
            base = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
            if not base:
                base = str(Path.home() / ".music_player")
            self._path = Path(base) / self.FILENAME

    def load(self) -> dict:
        if not self._path.exists():
            return {}
        try:
            return json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}

    def save(self, data: dict):
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(self._path.suffix + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self._path)

    def get(self, key: str, default=None):
        return self.load().get(key, default)

    def set(self, key: str, value):
        data = self.load()
        data[key] = value
        self.save(data)
