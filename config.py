from pathlib import Path


ALLOWED_AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".flac"}

UPLOAD_DIR = Path("uploads")
PROCESSED_AUDIO_DIR = Path("processed_audio")
TRANSCRIPT_DIR = Path("transcripts")


def ensure_storage_dirs() -> None:
    for directory in [UPLOAD_DIR, PROCESSED_AUDIO_DIR, TRANSCRIPT_DIR]:
        directory.mkdir(exist_ok=True)
