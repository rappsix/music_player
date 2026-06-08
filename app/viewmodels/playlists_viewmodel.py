from PySide6.QtCore import QObject, Signal

from app.models.playlist import Playlist
from app.models.track import Track
from app.services.playlist_storage import PlaylistStorage
from app.viewmodels.library_viewmodel import LibraryViewModel

class PlaylistsViewModel(QObject):
    playlists_changed = Signal()
    selected_playlist_changed = Signal(object)
    playlist_tracks_changed = Signal(str)

    def __init__(self, library_vm: LibraryViewModel, storage: PlaylistStorage | None = None, parent=None):
        super().__init__(parent)
        self._library_vm = library_vm
        self._storage = storage or PlaylistStorage()
        self._playlists: list[Playlist] = self._storage.load()
        self._selected_id: str | None = (
            self._playlists[0].id if self._playlists else None
        )

    @property
    def playlists(self) -> list[Playlist]:
        return list(self._playlists)

    @property
    def selected_playlist(self) -> Playlist | None:
        return self._find(self._selected_id)

    def _find(self, playlist_id: str | None) -> Playlist | None:
        if playlist_id is None:
            return None
        for p in self._playlists:
            if p.id == playlist_id:
                return p
        return None

    def _save(self):
        try:
            self._storage.save(self._playlists)
        except OSError as exc:
            print(f"[PlaylistsViewModel] Не удалось сохранить плейлисты: {exc}")

    def create_playlist(self, name: str = "Новый плейлист") -> Playlist:
        playlist = Playlist(name=name.strip() or "Новый плейлист")
        self._playlists.append(playlist)
        self._selected_id = playlist.id
        self._save()
        self.playlists_changed.emit()
        self.selected_playlist_changed.emit(playlist)
        return playlist

    def delete_playlist(self, playlist_id: str) -> bool:
        playlist = self._find(playlist_id)
        if playlist is None:
            return False
        self._playlists.remove(playlist)
        if self._selected_id == playlist_id:
            self._selected_id = self._playlists[0].id if self._playlists else None
        self._save()
        self.playlists_changed.emit()
        self.selected_playlist_changed.emit(self.selected_playlist)
        return True

    def rename_playlist(self, playlist_id: str, new_name: str) -> bool:
        playlist = self._find(playlist_id)
        if playlist is None:
            return False
        new_name = new_name.strip()
        if not new_name:
            return False
        playlist.name = new_name
        playlist.touch()
        self._save()
        self.playlists_changed.emit()
        return True

    def select_playlist(self, playlist_id: str | None):
        if playlist_id == self._selected_id:
            return
        self._selected_id = playlist_id
        self.selected_playlist_changed.emit(self.selected_playlist)

    def add_tracks_to_playlist(self, playlist_id: str, track_paths: list[str]) -> int:
        playlist = self._find(playlist_id)
        if playlist is None or not track_paths:
            return 0
        added = 0
        existing = set(playlist.track_paths)
        for path in track_paths:
            if path not in existing:
                playlist.track_paths.append(path)
                existing.add(path)
                added += 1
        if added:
            playlist.touch()
            self._save()
            self.playlist_tracks_changed.emit(playlist_id)
            if playlist_id == self._selected_id:
                self.selected_playlist_changed.emit(playlist)
        return added

    def remove_track(self, playlist_id: str, index: int) -> bool:
        playlist = self._find(playlist_id)
        if playlist is None or not (0 <= index < len(playlist.track_paths)):
            return False
        del playlist.track_paths[index]
        playlist.touch()
        self._save()
        self.playlist_tracks_changed.emit(playlist_id)
        if playlist_id == self._selected_id:
            self.selected_playlist_changed.emit(playlist)
        return True

    def reorder(self, playlist_id: str, from_index: int, to_index: int) -> bool:
        playlist = self._find(playlist_id)
        if playlist is None:
            return False
        paths = playlist.track_paths
        if not (0 <= from_index < len(paths)):
            return False
        to_index = max(0, min(to_index, len(paths) - 1))
        if from_index == to_index:
            return False
        path = paths.pop(from_index)
        paths.insert(to_index, path)
        playlist.touch()
        self._save()
        self.playlist_tracks_changed.emit(playlist_id)
        if playlist_id == self._selected_id:
            self.selected_playlist_changed.emit(playlist)
        return True

    def resolve_tracks(self, playlist: Playlist) -> list[tuple[Track | None, str]]:
        by_path = {str(t.path): t for t in self._library_vm.tracks}
        return [(by_path.get(p), p) for p in playlist.track_paths]

    def resolve_existing_tracks(self, playlist: Playlist) -> list[Track]:
        return [t for t, _ in self.resolve_tracks(playlist) if t is not None]
