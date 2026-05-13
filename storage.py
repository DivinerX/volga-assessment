from config import ALLOWED_AUDIO_EXTENSIONS, TRANSCRIPT_DIR, UPLOAD_DIR
from fastapi import UploadFile
from pathlib import Path
import json
import shutil
import uuid


def save_upload_file(file: UploadFile) -> Path:
    file_ext = Path(file.filename or "").suffix.lower()

    if file_ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise ValueError("Unsupported file type. Please upload WAV, MP3, M4A, or FLAC.")

    safe_filename = f"{uuid.uuid4()}{file_ext}"
    file_path = UPLOAD_DIR / safe_filename

    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    return file_path


def save_transcription(file_path: Path, result: dict, original_filename: str | None) -> dict:
    transcription_id = file_path.stem
    saved_result = {
        "id": transcription_id,
        "original_filename": original_filename or file_path.name,
        "stored_audio_file": file_path.name,
        "audio_url": f"/uploads/{file_path.name}",
        **result,
    }

    transcript_path = TRANSCRIPT_DIR / f"{transcription_id}.json"
    with transcript_path.open("w", encoding="utf-8") as transcript_file:
        json.dump(saved_result, transcript_file, indent=2, ensure_ascii=False)

    return saved_result


def load_transcriptions() -> list[dict]:
    transcriptions = []

    for transcript_path in sorted(
        TRANSCRIPT_DIR.glob("*.json"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    ):
        with transcript_path.open("r", encoding="utf-8") as transcript_file:
            transcriptions.append(json.load(transcript_file))

    return transcriptions
