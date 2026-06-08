from app.services.cover_art_service import CoverArtService
from app.services.library_scanner import LibraryScanner
from app.services.metadata_reader import MetadataReader

class LibraryViewModel:
    def __init__(self):
        self.scanner = LibraryScanner()
        self.metadata_reader = MetadataReader()
        self.cover_art_service = CoverArtService()

        self.tracks = []
        self.filtered_tracks = []

    def load_folder(self, folder_path: str):
        file_paths = self.scanner.scan_folder(folder_path)

        self.tracks = []
        for path in file_paths:
            try:
                track = self.metadata_reader.read_track(path)

                if track.cover_data is None:
                    track.cover_path = self.cover_art_service.find_cover_for_track(path)

                self.tracks.append(track)
            except Exception:
                continue

        self.filtered_tracks = list(self.tracks)
        return self.filtered_tracks

    def filter_tracks(self, query: str):
        query = query.strip().lower()

        if not query:
            self.filtered_tracks = list(self.tracks)
            return self.filtered_tracks

        self.filtered_tracks = [
            track
            for track in self.tracks
            if query in track.title.lower() or query in track.artist.lower()
        ]
        return self.filtered_tracks
