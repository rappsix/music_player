from __future__ import annotations

import threading
import time
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from app.core.utils import format_duration
from app.models.track import Track

_YM_PREFIX = "ym_"


def ym_id_from_track(track: Track) -> str | None:
    s = str(track.path)
    if s.startswith(_YM_PREFIX):
        return s[len(_YM_PREFIX):]
    return None


def _artists_str(artists) -> str:
    if not artists:
        return "Неизвестный исполнитель"
    return ", ".join(a.name for a in artists if a.name) or "Неизвестный исполнитель"


def _album_str(albums) -> str:
    if not albums:
        return ""
    return (albums[0].title or "").strip()


def _ym_to_track(ym_track) -> Track:
    duration_s = int((ym_track.duration_ms or 0) / 1000)
    return Track(
        path=Path(f"{_YM_PREFIX}{ym_track.id}"),
        title=(ym_track.title or "Без названия").strip(),
        artist=_artists_str(ym_track.artists),
        album=_album_str(ym_track.albums),
        genre="",
        duration_seconds=duration_s,
        duration_text=format_duration(duration_s),
        stream_url=None,
    )


class YandexMusicService(QObject):
    auth_result = Signal(bool, str)
    device_auth_code = Signal(str, str)
    tracks_loaded = Signal(list, str)
    playlists_loaded = Signal(list, str)
    stream_url_ready = Signal(str, str)
    _auth_done = Signal(bool, str, object)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._client = None
        self._auth_done.connect(self._on_auth)

    @property
    def is_authenticated(self) -> bool:
        return self._client is not None

    def authenticate(self, token: str):
        svc = self

        def worker():
            try:
                from yandex_music import Client
                client = Client(token).init()
                acc = client.me.account if client.me else None
                name = (acc.display_name if acc else None) or "Пользователь"
                svc._auth_done.emit(True, f"Авторизован как {name}", client)
            except Exception as e:
                svc._auth_done.emit(False, f"Ошибка авторизации: {e}", None)

        threading.Thread(target=worker, daemon=True).start()

    def start_device_auth(self):
        svc = self

        def worker():
            try:
                from yandex_music import Client
                client = Client()
                code = client.request_device_code()
                svc.device_auth_code.emit(code.verification_url, code.user_code)

                deadline = time.monotonic() + code.expires_in
                while time.monotonic() < deadline:
                    try:
                        token = client.poll_device_token(code.device_code)
                        if token is not None:
                            client.token = token.access_token
                            client._request.set_authorization(token.access_token)
                            client.init()
                            acc = client.me.account if client.me else None
                            name = (acc.display_name if acc else None) or "Пользователь"
                            svc._auth_done.emit(True, f"Авторизован как {name}", client)
                            return
                    except Exception:
                        pass
                    time.sleep(max(code.interval, 5))

                svc._auth_done.emit(False, "Время ожидания истекло. Попробуйте ещё раз.", None)
            except Exception as e:
                svc._auth_done.emit(False, f"Ошибка авторизации: {e}", None)

        threading.Thread(target=worker, daemon=True).start()

    def search(self, query: str):
        if not self._client:
            return
        client = self._client
        svc = self

        def worker():
            try:
                result = client.search(query, type_="track")
                if result is None or result.tracks is None:
                    svc.tracks_loaded.emit([], "Ничего не найдено.")
                    return
                tracks = [_ym_to_track(t) for t in (result.tracks.results or [])]
                svc.tracks_loaded.emit(tracks, "" if tracks else "Ничего не найдено.")
            except Exception as e:
                svc.tracks_loaded.emit([], f"Ошибка поиска: {e}")

        threading.Thread(target=worker, daemon=True).start()

    def get_liked_tracks(self):
        if not self._client:
            return
        client = self._client
        svc = self

        def worker():
            try:
                liked = client.users_likes_tracks()
                if not liked:
                    svc.tracks_loaded.emit([], "Список понравившихся пуст.")
                    return
                ids = [
                    f"{t.id}:{t.album_id}" if t.album_id else str(t.id)
                    for t in liked
                ]
                ym_tracks = client.tracks(ids[:200])
                tracks = [_ym_to_track(t) for t in ym_tracks if not t.error]
                svc.tracks_loaded.emit(tracks, "" if tracks else "Список понравившихся пуст.")
            except Exception as e:
                svc.tracks_loaded.emit([], f"Ошибка загрузки: {e}")

        threading.Thread(target=worker, daemon=True).start()

    def get_liked_albums(self):
        if not self._client:
            return
        client = self._client
        svc = self

        def worker():
            try:
                likes = client.users_likes_albums()
                items = []
                for like in (likes or []):
                    album = like.album
                    if album is None:
                        continue
                    artist = _artists_str(album.artists) if album.artists else ""
                    items.append((album.title or "Без названия", artist, album.id))
                svc.playlists_loaded.emit(items, "" if items else "Нет понравившихся альбомов.")
            except Exception as e:
                svc.playlists_loaded.emit([], f"Ошибка загрузки альбомов: {e}")

        threading.Thread(target=worker, daemon=True).start()

    def get_album_tracks(self, album_id: int):
        if not self._client:
            return
        client = self._client
        svc = self

        def worker():
            try:
                album = client.albums_with_tracks(album_id)
                if album is None or not album.volumes:
                    svc.tracks_loaded.emit([], "Альбом не найден или пуст.")
                    return
                tracks = []
                for volume in album.volumes:
                    for t in (volume or []):
                        if not t.error:
                            tracks.append(_ym_to_track(t))
                svc.tracks_loaded.emit(tracks, "" if tracks else "Альбом пуст.")
            except Exception as e:
                svc.tracks_loaded.emit([], f"Ошибка загрузки альбома: {e}")

        threading.Thread(target=worker, daemon=True).start()

    def get_chart(self):
        if not self._client:
            return
        client = self._client
        svc = self

        def worker():
            try:
                info = client.chart()
                if info is None or info.chart is None:
                    svc.tracks_loaded.emit([], "Чарт недоступен.")
                    return
                shorts = info.chart.fetch_tracks()
                ids = [
                    f"{t.id}:{t.album_id}" if t.album_id else str(t.id)
                    for t in shorts
                ]
                ym_tracks = client.tracks(ids[:50])
                tracks = [_ym_to_track(t) for t in ym_tracks if not t.error]
                svc.tracks_loaded.emit(tracks, "" if tracks else "Чарт пуст.")
            except Exception as e:
                svc.tracks_loaded.emit([], f"Ошибка загрузки чарта: {e}")

        threading.Thread(target=worker, daemon=True).start()

    def get_user_playlists(self):
        if not self._client:
            return
        client = self._client
        svc = self

        def worker():
            try:
                pls = client.users_playlists_list()
                items = [(pl.title or "Без названия", pl.kind, pl.uid) for pl in (pls or [])]
                svc.playlists_loaded.emit(items, "")
            except Exception as e:
                svc.playlists_loaded.emit([], f"Ошибка загрузки плейлистов: {e}")

        threading.Thread(target=worker, daemon=True).start()

    def get_playlist_tracks(self, kind: int, uid: int):
        if not self._client:
            return
        client = self._client
        svc = self

        def worker():
            try:
                pl = client.users_playlists(kind, user_id=uid)
                if pl is None:
                    svc.tracks_loaded.emit([], "Плейлист не найден.")
                    return
                shorts = pl.fetch_tracks()
                ids = [
                    f"{t.id}:{t.album_id}" if t.album_id else str(t.id)
                    for t in shorts
                ]
                ym_tracks = client.tracks(ids[:200])
                tracks = [_ym_to_track(t) for t in ym_tracks if not t.error]
                svc.tracks_loaded.emit(tracks, "" if tracks else "Плейлист пуст.")
            except Exception as e:
                svc.tracks_loaded.emit([], f"Ошибка загрузки плейлиста: {e}")

        threading.Thread(target=worker, daemon=True).start()

    def fetch_stream_url(self, track_id: str):
        if not self._client:
            return
        client = self._client
        svc = self

        def worker():
            try:
                infos = client.tracks_download_info(track_id, get_direct_links=True)
                if not infos:
                    svc.stream_url_ready.emit("", "Не удалось получить ссылку.")
                    return
                best = max(infos, key=lambda x: x.bitrate_in_kbps or 0)
                url = best.direct_link or best.get_direct_link()
                svc.stream_url_ready.emit(url or "", "" if url else "Пустая ссылка.")
            except Exception as e:
                svc.stream_url_ready.emit("", f"Ошибка получения ссылки: {e}")

        threading.Thread(target=worker, daemon=True).start()

    def _on_auth(self, ok: bool, msg: str, client):
        if ok:
            self._client = client
        self.auth_result.emit(ok, msg)
