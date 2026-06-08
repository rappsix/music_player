import configparser
from pathlib import Path

from app.models.radio_station import RadioStation

def _is_http_url(s: str) -> bool:
    s = s.strip().lower()
    return s.startswith("http://") or s.startswith("https://")

def _parse_m3u(text: str, default_name: str) -> list[RadioStation]:
    stations: list[RadioStation] = []
    pending_title: str | None = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#EXTINF"):

            _, _, rest = line.partition(",")
            pending_title = rest.strip() or None
            continue
        if line.startswith("#"):
            continue
        if not _is_http_url(line):
            continue

        name = pending_title or default_name
        stations.append(RadioStation(
            name=name,
            url=line,
            source="user",
        ))
        pending_title = None

    return stations

def _parse_pls(text: str, default_name: str) -> list[RadioStation]:
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        parser.read_string(text)
    except configparser.Error:
        return []

    section = None
    for candidate in ("playlist", "Playlist", "PLAYLIST"):
        if parser.has_section(candidate):
            section = candidate
            break
    if section is None:
        return []

    entries: dict[int, dict] = {}
    for key, value in parser.items(section):
        key_lower = key.lower()
        if key_lower.startswith("file"):
            try:
                idx = int(key_lower[4:])
            except ValueError:
                continue
            entries.setdefault(idx, {})["url"] = value.strip()
        elif key_lower.startswith("title"):
            try:
                idx = int(key_lower[5:])
            except ValueError:
                continue
            entries.setdefault(idx, {})["title"] = value.strip()

    stations: list[RadioStation] = []
    for idx in sorted(entries):
        entry = entries[idx]
        url = entry.get("url", "")
        if not _is_http_url(url):
            continue
        name = entry.get("title") or default_name
        stations.append(RadioStation(
            name=name,
            url=url,
            source="user",
        ))
    return stations

def import_playlist_file(path: str | Path) -> list[RadioStation]:
    p = Path(path)
    if not p.is_file():
        return []

    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []

    default_name = p.stem
    suffix = p.suffix.lower()

    if suffix in (".m3u", ".m3u8"):
        return _parse_m3u(text, default_name)
    if suffix == ".pls":
        return _parse_pls(text, default_name)

    m3u_result = _parse_m3u(text, default_name)
    if m3u_result:
        return m3u_result
    return _parse_pls(text, default_name)
