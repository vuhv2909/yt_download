from __future__ import annotations

import argparse
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

try:
    import yt_dlp
    from yt_dlp.utils import DownloadError
except ImportError:  # pragma: no cover - exercised when dependency is absent
    yt_dlp = None
    DownloadError = Exception


QUALITY_CHOICES = ("128", "192", "256", "320")
DEFAULT_HTTP_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9,vi;q=0.8",
}


def bundled_search_dirs() -> list[Path]:
    dirs = [Path.cwd()]
    if getattr(sys, "frozen", False):
        dirs.append(Path(sys.executable).resolve().parent)
    if hasattr(sys, "_MEIPASS"):
        dirs.append(Path(sys._MEIPASS))
    return dirs


def find_ffmpeg_dir() -> Path | None:
    for directory in bundled_search_dirs():
        ffmpeg = directory / "ffmpeg.exe"
        ffprobe = directory / "ffprobe.exe"
        if ffmpeg.exists() and ffprobe.exists():
            return directory

    ffmpeg_path = shutil.which("ffmpeg")
    ffprobe_path = shutil.which("ffprobe")
    if ffmpeg_path and ffprobe_path:
        return Path(ffmpeg_path).resolve().parent

    return None


@dataclass(frozen=True)
class DownloadConfig:
    url: str
    output: str = "downloads"
    quality: str = "320"
    limit: int | None = None
    no_archive: bool = False
    logger: object | None = None
    progress_hooks: list | None = None


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download YouTube video, playlist, or channel audio as MP3."
    )
    parser.add_argument(
        "url",
        help="YouTube video, playlist, channel, /videos, or /shorts URL.",
    )
    parser.add_argument(
        "--output",
        default="downloads",
        help="Directory to save MP3 files. Default: downloads",
    )
    parser.add_argument(
        "--quality",
        choices=QUALITY_CHOICES,
        default="320",
        help="MP3 bitrate in kbps. Default: 320",
    )
    parser.add_argument(
        "--limit",
        type=positive_int,
        help="Maximum number of videos to download from a playlist or channel.",
    )
    parser.add_argument(
        "--yes-playlist",
        action="store_true",
        help="Download playlists/channels. This is already the default.",
    )
    parser.add_argument(
        "--no-archive",
        action="store_true",
        help="Do not use download_archive.txt to skip already downloaded videos.",
    )
    return parser.parse_args(argv)


def positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a positive integer") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return parsed


def validate_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("URL must start with http:// or https://")

    host = parsed.netloc.lower()
    allowed_hosts = (
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "music.youtube.com",
        "youtu.be",
    )
    if host not in allowed_hosts and not host.endswith(".youtube.com"):
        raise ValueError("URL must be a YouTube URL")


def ensure_dependencies() -> None:
    if yt_dlp is None:
        raise RuntimeError(
            "Missing Python package yt-dlp. Install it with: py -3 -m pip install -r requirements.txt"
        )
    if find_ffmpeg_dir() is None:
        raise RuntimeError(
            "Missing ffmpeg/ffprobe. Install ffmpeg and add it to PATH, or put ffmpeg.exe "
            "and ffprobe.exe next to the app."
        )


def build_ydl_options(config: DownloadConfig | argparse.Namespace) -> dict:
    output_dir = Path(config.output).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    options = {
        "format": "bestaudio[ext=m4a]/bestaudio/best",
        "outtmpl": str(output_dir / "%(uploader)s - %(title)s [%(id)s].%(ext)s"),
        "ignoreerrors": True,
        "noplaylist": False,
        "restrictfilenames": False,
        "windowsfilenames": True,
        "source_address": "0.0.0.0",
        "socket_timeout": 30,
        "retries": 10,
        "fragment_retries": 10,
        "extractor_retries": 5,
        "http_chunk_size": 10 * 1024 * 1024,
        "http_headers": DEFAULT_HTTP_HEADERS,
        "ffmpeg_location": str(find_ffmpeg_dir()),
        "extractor_args": {
            "youtube": {
                "player_client": ["default", "ios", "android"],
            },
        },
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": config.quality,
            }
        ],
    }

    if config.limit:
        options["playlistend"] = config.limit

    if not config.no_archive:
        options["download_archive"] = str(output_dir / "download_archive.txt")

    logger = getattr(config, "logger", None)
    if logger is not None:
        options["logger"] = logger

    progress_hooks = getattr(config, "progress_hooks", None)
    if progress_hooks:
        options["progress_hooks"] = progress_hooks

    return options


def download_audio(config: DownloadConfig) -> int:
    validate_url(config.url)
    ensure_dependencies()

    ydl_options = build_ydl_options(config)
    with yt_dlp.YoutubeDL(ydl_options) as ydl:
        return ydl.download([config.url])


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    args = parse_args(argv)
    config = DownloadConfig(
        url=args.url,
        output=args.output,
        quality=args.quality,
        limit=args.limit,
        no_archive=args.no_archive,
    )

    try:
        error_count = download_audio(config)
    except ValueError as exc:
        print(f"Invalid URL: {exc}", file=sys.stderr)
        return 2
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except DownloadError as exc:
        print(f"Download failed: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Download cancelled.", file=sys.stderr)
        return 130

    if error_count:
        print(f"Finished with {error_count} error(s).", file=sys.stderr)
        return 1

    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
