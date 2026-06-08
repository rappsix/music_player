import json
from pathlib import Path

from PySide6.QtCore import QObject, QThread, Signal

from app.models.radio_station import RadioStation

_API_HOSTS = [
    "https://de1.api.radio-browser.info",
    "https://nl1.api.radio-browser.info",
    "https://at1.api.radio-browser.info",
]

_FETCH_LIMIT = 100

_FALLBACK_PATH = Path(__file__).resolve().parent.parent / "resources" / "preset_stations.json"

def _load_fallback() -> list[RadioStation]:
    if not _FALLBACK_PATH.exists():
        return []
    try:
        data = json.loads(_FALLBACK_PATH.read_text(encoding="utf-8"))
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

def _parse_radio_browser(items: list) -> list[RadioStation]:
    result: list[RadioStation] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        url = (item.get("url_resolved") or item.get("url") or "").strip()
        name = (item.get("name") or "").strip()
        if not url or not name:
            continue
        try:
            bitrate = int(item.get("bitrate") or 0)
        except (TypeError, ValueError):
            bitrate = 0
        result.append(RadioStation(
            name=name,
            url=url,
            genre=(item.get("tags") or "").split(",")[0].strip(),
            country=(item.get("country") or "").strip(),
            bitrate=bitrate,
            codec=(item.get("codec") or "").strip(),
            source="online",
            id=str(item.get("stationuuid") or ""),
        ))
    return result

class _FetchWorker(QObject):

    finished = Signal(list, str)

    def run(self):

        try:
            import requests
        except ImportError:
            self.finished.emit(_load_fallback(), "Библиотека requests не установлена — показан локальный список.")
            return

        last_error = ""
        for host in _API_HOSTS:
            url = f"{host}/json/stations/topvote/{_FETCH_LIMIT}"
            try:
                resp = requests.get(
                    url,
                    timeout=8,
                    headers={"User-Agent": "MusicPlayer/1.0 (educational)"},
                )
                if resp.status_code != 200:
                    last_error = f"HTTP {resp.status_code}"
                    continue
                data = resp.json()
                stations = _parse_radio_browser(data)
                if stations:
                    self.finished.emit(stations, "")
                    return
                last_error = "Пустой ответ"
            except Exception as e:
                last_error = str(e)
                continue

        msg = f"Не удалось получить список из сети ({last_error}). Показан локальный список."
        self.finished.emit(_load_fallback(), msg)

class RadioDirectoryService(QObject):

    stations_loaded = Signal(list, str)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._thread: QThread | None = None
        self._worker: _FetchWorker | None = None

    def load_fallback(self) -> list[RadioStation]:
        return _load_fallback()

    def refresh(self):

        if self._thread is not None and self._thread.isRunning():
            return

        self._thread = QThread(self)
        self._worker = _FetchWorker()
        self._worker.moveToThread(self._thread)

        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_finished)
        self._worker.finished.connect(self._thread.quit)
        self._thread.finished.connect(self._cleanup)

        self._thread.start()

    def _on_finished(self, stations: list, message: str):
        self.stations_loaded.emit(stations, message)

    def _cleanup(self):
        if self._worker is not None:
            self._worker.deleteLater()
            self._worker = None
        if self._thread is not None:
            self._thread.deleteLater()
            self._thread = None
