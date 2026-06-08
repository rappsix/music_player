from pathlib import Path

from mutagen import File as MutagenFile
from mutagen.flac import FLAC
from mutagen.id3 import APIC
from mutagen.mp4 import MP4, MP4Cover

from app.core.utils import format_duration
from app.models.track import Track

class MetadataReader:
    def read_track(self, file_path: Path) -> Track:
        try:
            audio_easy = MutagenFile(file_path, easy=True)
        except Exception:
            audio_easy = None

        try:
            audio_full = MutagenFile(file_path)
        except Exception:
            audio_full = None

        title = self._get_first(audio_easy, "title", file_path.stem)
        artist = self._get_first(audio_easy, "artist", "Unknown Artist")
        album = self._get_first(audio_easy, "album", "Unknown Album")
        genre = self._get_first(audio_easy, "genre", "Unknown Genre")

        duration_seconds = 0
        if audio_full is not None and getattr(audio_full, "info", None) is not None:
            if hasattr(audio_full.info, "length"):
                try:
                    duration_seconds = int(audio_full.info.length)
                except Exception:
                    duration_seconds = 0

        cover_data = self._extract_cover_data(audio_full)

        return Track(
            path=file_path,
            title=title,
            artist=artist,
            album=album,
            genre=genre,
            duration_seconds=duration_seconds,
            duration_text=format_duration(duration_seconds),
            cover_path=None,
            cover_data=cover_data,
        )

    def _get_first(self, audio, key: str, default: str) -> str:
        if audio is None:
            return default

        try:
            value = audio.get(key)
        except Exception:
            return default

        if not value:
            return default

        try:
            return str(value[0])
        except Exception:
            return default

    def _extract_cover_data(self, audio) -> bytes | None:
        if audio is None:
            return None

        try:
            if isinstance(audio, FLAC):
                if getattr(audio, "pictures", None):
                    if audio.pictures:
                        return audio.pictures[0].data

            if isinstance(audio, MP4):
                covers = audio.tags.get("covr") if audio.tags else None
                if covers:
                    first_cover = covers[0]
                    if isinstance(first_cover, MP4Cover):
                        return bytes(first_cover)
                    return first_cover

            if getattr(audio, "tags", None):
                for tag in audio.tags.values():
                    if isinstance(tag, APIC):
                        return tag.data
        except Exception:
            return None

        return None
