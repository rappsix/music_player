from pathlib import Path

class CoverArtService:
    def find_cover_for_track(self, track_path: Path) -> Path | None:
        cover_path = track_path.parent / "cover.jpg"
        if cover_path.exists() and cover_path.is_file():
            return cover_path

        return None
