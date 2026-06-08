import json
import os
from pathlib import Path

from PySide6.QtCore import QStandardPaths

from app.models.radio_station import RadioStation

class RadioStationsStorage:

    SCHEMA_VERSION = 1
    FILENAME = "radio_stations.json"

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

    def load(self) -> list[RadioStation]:
        if not self._path.exists():
            return []
        try:
            data = json.loads(self._path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []

        items = data.get("stations") if isinstance(data, dict) else None
        if not isinstance(items, list):
            return []

        result: list[RadioStation] = []
        for item in items:
            if isinstance(item, dict):
                try:
                    station = RadioStation.from_dict(item)
                    if station.url:
                        result.append(station)
                except (TypeError, ValueError):
                    continue
        return result

    def save(self, stations: list[RadioStation]):
        self._path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": self.SCHEMA_VERSION,
            "stations": [s.to_dict() for s in stations],
        }
        tmp_path = self._path.with_suffix(self._path.suffix + ".tmp")
        tmp_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        os.replace(tmp_path, self._path)
