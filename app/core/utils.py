TRACKS_MIME_TYPE = "application/x-musicplayer-tracks"
ROW_MIME_TYPE = "application/x-musicplayer-row"

def format_duration(seconds: int) -> str:
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    remaining_seconds = seconds % 60
    if hours > 0:
        return f"{hours}:{minutes:02d}:{remaining_seconds:02d}"
    return f"{minutes:02d}:{remaining_seconds:02d}"
