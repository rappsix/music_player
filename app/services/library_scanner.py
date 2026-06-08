from pathlib import Path

class LibraryScanner:
    SUPPORTED_EXTENSIONS = {
        ".mp3", ".wav", ".flac", ".aac",
        ".ogg", ".m4a", ".wma", ".opus",
        ".aiff", ".aif", ".ape", ".alac",
    }

    def scan_folder(self, folder_path: str) -> list[Path]:
        folder = Path(folder_path)
        if not folder.exists() or not folder.is_dir():
            return []

        tracks = []
        for file_path in folder.rglob("*"):
            if file_path.is_file() and file_path.suffix.lower() in self.SUPPORTED_EXTENSIONS:
                tracks.append(file_path)

        return sorted(tracks)
