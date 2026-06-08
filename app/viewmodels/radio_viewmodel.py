from PySide6.QtCore import QObject, Signal

from app.models.radio_station import RadioStation
from app.services.playlist_importer import import_playlist_file
from app.services.radio_directory_service import RadioDirectoryService
from app.services.radio_stations_storage import RadioStationsStorage
from app.viewmodels.playback_viewmodel import PlaybackViewModel

class RadioViewModel(QObject):

    stations_changed = Signal()
    current_station_changed = Signal(object)
    status_message = Signal(str)

    def __init__(self, playback_vm: PlaybackViewModel, parent: QObject | None = None):
        super().__init__(parent)
        self._playback_vm = playback_vm
        self._storage = RadioStationsStorage()
        self._directory = RadioDirectoryService(self)
        self._directory.stations_loaded.connect(self._on_presets_loaded)

        self._playback_vm.playback_error.connect(self._on_playback_error)
        self._playback_vm.player_service.media_status_changed.connect(self._on_media_status)

        self._presets: list[RadioStation] = self._directory.load_fallback()
        self._user: list[RadioStation] = self._storage.load()
        self._search: str = ""
        self._current: RadioStation | None = None

    @property
    def current_station(self) -> RadioStation | None:
        return self._current

    @property
    def search_text(self) -> str:
        return self._search

    def stations(self) -> list[RadioStation]:
        combined = self._user + self._presets
        if not self._search:
            return combined
        q = self._search.casefold()
        return [
            s for s in combined
            if q in s.name.casefold()
            or q in s.genre.casefold()
            or q in s.country.casefold()
        ]

    def user_stations(self) -> list[RadioStation]:
        return list(self._user)

    def preset_stations(self) -> list[RadioStation]:
        return list(self._presets)

    def set_search(self, text: str):
        text = (text or "").strip()
        if text == self._search:
            return
        self._search = text
        self.stations_changed.emit()

    def add_station(self, name: str, url: str, genre: str = "") -> RadioStation | None:
        name = (name or "").strip()
        url = (url or "").strip()
        if not name or not url:
            self.status_message.emit("Название и URL обязательны.")
            return None
        if not (url.startswith("http://") or url.startswith("https://")):
            self.status_message.emit("URL должен начинаться с http:// или https://.")
            return None

        station = RadioStation(name=name, url=url, genre=genre.strip(), source="user")
        self._user.append(station)
        self._storage.save(self._user)
        self.stations_changed.emit()
        self.status_message.emit(f"Станция «{name}» добавлена.")
        return station

    def remove_station(self, station_id: str) -> bool:
        before = len(self._user)
        self._user = [s for s in self._user if s.id != station_id]
        if len(self._user) == before:
            return False
        self._storage.save(self._user)
        if self._current is not None and self._current.id == station_id:
            self._current = None
            self.current_station_changed.emit(None)
        self.stations_changed.emit()
        return True

    def import_from_file(self, path: str) -> int:
        imported = import_playlist_file(path)
        if not imported:
            self.status_message.emit("В файле не найдено валидных станций.")
            return 0

        known_urls = {s.url for s in self._user}
        added = 0
        for station in imported:
            if station.url in known_urls:
                continue
            self._user.append(station)
            known_urls.add(station.url)
            added += 1

        if added:
            self._storage.save(self._user)
            self.stations_changed.emit()
            self.status_message.emit(f"Импортировано станций: {added}.")
        else:
            self.status_message.emit("Все станции из файла уже есть в списке.")
        return added

    def refresh_presets(self):
        self.status_message.emit("Обновление списка из сети…")
        self._directory.refresh()

    def _on_presets_loaded(self, stations: list, message: str):
        if stations:
            self._presets = stations
        if message:
            self.status_message.emit(message)
        else:
            self.status_message.emit(f"Загружено станций: {len(stations)}.")
        self.stations_changed.emit()

    def play_station(self, station: RadioStation):
        self._current = station
        self.current_station_changed.emit(station)
        self.status_message.emit(f"Подключение к «{station.name}»…")
        self._playback_vm.play_stream(station.to_track())

    def stop(self):
        self._playback_vm.stop()

    def _on_playback_error(self, message: str):

        if self._playback_vm.state.is_stream:
            self.status_message.emit(message)

    def _on_media_status(self, message: str):

        if self._playback_vm.state.is_stream and self._current is not None:
            self.status_message.emit(f"«{self._current.name}» — {message}")
