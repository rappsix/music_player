# Music Player

Десктопный аудиоплеер на Python и PySide6. Локальная медиатека, интеграция с Яндекс.Музыкой и
интернет-радио в одном приложении.

**[Скачать для Windows](../../releases/latest)** · Python 3.12+ · Windows / macOS / Linux

---

## Возможности

**Локальная библиотека**
- Форматы MP3, WAV, FLAC, AAC
- Чтение тегов через mutagen: название, исполнитель, альбом, жанр, длительность
- Обложки альбомов — из тегов файла или из `cover.jpg` рядом с треком
- Поиск по названию и исполнителю по мере набора

**Яндекс.Музыка**
- Авторизация по OAuth (device code flow)
- Доступ к своим плейлистам и трекам

**Интернет-радио**
- Каталог станций с предустановленным набором
- Добавление собственных потоков

**Воспроизведение**
- Плейлисты и очередь воспроизведения
- Режимы повтора: трек или список
- Перемешивание, перемотка, регулировка громкости
- Светлая и тёмная темы

---

## Установка

### Windows

Скачать установщик со страницы [Releases](../../releases/latest) и запустить.

### Из исходников

```bash
git clone https://github.com/rappsix/music_player.git
cd music_player
pip install -r requirements.txt
python main.py
```

Затем нажать «Добавить папку» и выбрать каталог с аудиофайлами — приложение найдёт все треки
внутри рекурсивно.

---

## Архитектура

Приложение построено по паттерну **MVVM**, слои разделены и зависят только вниз:

```
views      →  интерфейс на PySide6, ничего не знает о файлах и аудио
viewmodels →  логика и состояние, связывает представления с сервисами
services   →  работа с файловой системой, тегами, аудиодвижком, API
models     →  структуры данных без логики
```

Поток управления при действии пользователя:

```
клик в views
  → метод viewmodel
    → вызов service
      → работа с файлом / аудио / сетью
    ← результат через сигналы Qt
  ← обновление интерфейса
```

### Структура

```
music_player/
├── main.py                    точка входа
├── requirements.txt
└── app/
    ├── core/
    │   ├── theme.py           палитры светлой и тёмной темы
    │   └── utils.py           вспомогательные функции
    ├── models/
    │   ├── track.py           трек
    │   ├── playlist.py        плейлист
    │   ├── queue.py           очередь воспроизведения
    │   ├── radio_station.py   радиостанция
    │   └── playback_state.py  состояние проигрывателя
    ├── services/
    │   ├── library_scanner.py       поиск аудиофайлов
    │   ├── metadata_reader.py       чтение тегов
    │   ├── cover_art_service.py     обложки
    │   ├── audio_player_service.py  воспроизведение
    │   ├── yandex_music_service.py  Яндекс.Музыка
    │   ├── radio_directory_service.py
    │   ├── playlist_storage.py
    │   └── settings_storage.py
    ├── viewmodels/
    │   ├── library_viewmodel.py
    │   ├── playback_viewmodel.py
    │   ├── playlists_viewmodel.py
    │   ├── radio_viewmodel.py
    │   └── yandex_viewmodel.py
    └── views/
        ├── main_window.py     главное окно
        ├── library_view.py    таблица треков
        ├── playback_bar.py    панель управления
        ├── queue_view.py
        ├── playlists_view.py
        ├── radio_view.py
        └── yandex_view.py
```

---

## Сборка установщика

Сборка автоматизирована через GitHub Actions: PyInstaller собирает бандл, Inno Setup
упаковывает его в установщик для Windows.

```bash
# локально
pip install pyinstaller
python -m PyInstaller MusicPlayer.spec
```

Готовый установщик появляется в артефактах workflow и публикуется в Releases.

---

## Стек

Python 3.12 · PySide6 (Qt 6) · mutagen · yandex-music · requests · PyInstaller · Inno Setup ·
GitHub Actions
