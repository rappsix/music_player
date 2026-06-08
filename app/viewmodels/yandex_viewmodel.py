from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from app.models.track import Track
from app.services.settings_storage import SettingsStorage
from app.services.yandex_music_service import YandexMusicService, ym_id_from_track
from app.viewmodels.playback_viewmodel import PlaybackViewModel

_TOKEN_KEY = "yandex_music_token"


class YandexViewModel(QObject):
    auth_state_changed = Signal(bool)
    tracks_changed = Signal()
    playlists_changed = Signal(list)
    status_message = Signal(str)
    device_code_ready = Signal(str, str)
    current_track_changed = Signal(object)

    def __init__(self, playback_vm: PlaybackViewModel, parent: QObject | None = None):
        super().__init__(parent)
        self._playback_vm = playback_vm
        self._settings = SettingsStorage()
        self._service = YandexMusicService(self)

        self._service.auth_result.connect(self._on_auth_result)
        self._service.device_auth_code.connect(self.device_code_ready)
        self._service.tracks_loaded.connect(self._on_tracks_loaded)
        self._service.playlists_loaded.connect(self._on_playlists_loaded)
        self._service.stream_url_ready.connect(self._on_stream_url_ready)
        self._playback_vm.playback_error.connect(self._on_playback_error)
        self._playback_vm.track_changed.connect(self._on_playback_track_changed)

        self._tracks: list[Track] = []
        self._pending_track: Track | None = None
        self._pending_index: int | None = None
        self._search: str = ""
        self._tab: str = "search"

    @property
    def is_authenticated(self) -> bool:
        return self._service.is_authenticated

    @property
    def tracks(self) -> list[Track]:
        return self._tracks

    @property
    def tab(self) -> str:
        return self._tab

    def saved_token(self) -> str:
        return self._settings.get(_TOKEN_KEY, "") or ""

    def start_device_auth(self):
        self.status_message.emit("Запуск авторизации…")
        self._service.start_device_auth()

    def authenticate(self, token: str):
        token = (token or "").strip()
        if not token:
            self.status_message.emit("Введите токен.")
            return
        self.status_message.emit("Авторизация…")
        self._service.authenticate(token)

    def set_tab(self, tab: str):
        if tab == self._tab:
            return
        self._tab = tab
        self._tracks = []
        self.tracks_changed.emit()

    def search(self, query: str):
        query = (query or "").strip()
        if not query:
            return
        if not self._service.is_authenticated:
            self.status_message.emit("Сначала авторизуйтесь.")
            return
        self._search = query
        self.status_message.emit("Поиск…")
        self._service.search(query)

    def load_likes(self):
        if not self._service.is_authenticated:
            self.status_message.emit("Сначала авторизуйтесь.")
            return
        self.status_message.emit("Загрузка понравившихся треков…")
        self._service.get_liked_tracks()

    def load_chart(self):
        if not self._service.is_authenticated:
            self.status_message.emit("Сначала авторизуйтесь.")
            return
        self.status_message.emit("Загрузка чарта…")
        self._service.get_chart()

    def load_user_playlists(self):
        if not self._service.is_authenticated:
            self.status_message.emit("Сначала авторизуйтесь.")
            return
        self.status_message.emit("Загрузка плейлистов…")
        self._service.get_user_playlists()

    def load_playlist_tracks(self, kind: int, uid: int, title: str):
        self.status_message.emit(f"Загрузка «{title}»…")
        self._service.get_playlist_tracks(kind, uid)

    def load_liked_albums(self):
        if not self._service.is_authenticated:
            self.status_message.emit("Сначала авторизуйтесь.")
            return
        self.status_message.emit("Загрузка альбомов…")
        self._service.get_liked_albums()

    def load_album_tracks(self, album_id: int, title: str):
        self.status_message.emit(f"Загрузка «{title}»…")
        self._service.get_album_tracks(album_id)

    def play_track(self, track: Track):
        track_id = ym_id_from_track(track)
        if not track_id:
            return
        try:
            index = self._tracks.index(track)
        except ValueError:
            index = 0
        self._playback_vm.set_playlist(self._tracks, index)
        self._pending_track = track
        self._pending_index = index
        self.status_message.emit(f"Загрузка: {track.title}…")
        self._service.fetch_stream_url(track_id)

    def _on_auth_result(self, ok: bool, message: str):
        if ok:
            self._settings.set(_TOKEN_KEY, self._service._client.token if hasattr(self._service._client, 'token') else "")
        self.status_message.emit(message)
        self.auth_state_changed.emit(ok)

    def _on_tracks_loaded(self, tracks: list, error: str):
        self._tracks = tracks
        self.tracks_changed.emit()
        if error:
            self.status_message.emit(error)
        else:
            self.status_message.emit(f"Найдено треков: {len(tracks)}.")

    def _on_stream_url_ready(self, url: str, error: str):
        if error or not url:
            self.status_message.emit(error or "Не удалось получить ссылку.")
            self._pending_track = None
            self._pending_index = None
            return
        track = self._pending_track
        index = self._pending_index
        self._pending_track = None
        self._pending_index = None
        if track is None:
            return
        track.stream_url = url
        if index is not None:
            self._playback_vm.play_track_at_index(index)
        else:
            self._playback_vm.reload_current()
        self.current_track_changed.emit(track)
        self.status_message.emit(f"Воспроизведение: {track.title}")

    def _on_playback_track_changed(self, track: Track):
        if track is None or self._pending_track is not None:
            return
        track_id = ym_id_from_track(track)
        if not track_id:
            return
        self.current_track_changed.emit(track)
        if track.stream_url is not None:
            return
        self._pending_track = track
        self._pending_index = None
        self._playback_vm.player_service.stop()
        self.status_message.emit(f"Загрузка: {track.title}…")
        self._service.fetch_stream_url(track_id)

    def _on_playlists_loaded(self, items: list, error: str):
        if error:
            self.status_message.emit(error)
        else:
            self.status_message.emit(f"Плейлистов: {len(items)}.")
        self.playlists_changed.emit(items)

    def _on_playback_error(self, message: str):
        if self._playback_vm.state.is_stream:
            self.status_message.emit(message)
