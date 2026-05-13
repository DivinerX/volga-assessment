from audio_processing import AudioPreprocessor
from config import UPLOAD_DIR, ensure_storage_dirs
from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from functools import lru_cache
from storage import load_transcriptions, save_transcription, save_upload_file
from transcription import TimestampedTranscriptionService
from web_views import render_dashboard


ensure_storage_dirs()

app = FastAPI(title="Audio Transcription Service")
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

PREPROCESSOR = AudioPreprocessor()


@lru_cache(maxsize=4)
def get_transcription_service(
    model_size: str,
    chunk_minutes: float,
    overlap_seconds: float,
) -> TimestampedTranscriptionService:
    return TimestampedTranscriptionService(
        model_size=model_size,
        chunk_minutes=chunk_minutes,
        overlap_seconds=overlap_seconds,
    )


async def transcribe_saved_file(
    file_path: Path,
    original_filename: str | None,
    model: str,
    chunk_minutes: float,
    overlap_seconds: float,
) -> dict:
    service = get_transcription_service(model, chunk_minutes, overlap_seconds)
    result = await run_in_threadpool(service.transcribe_with_timestamps, str(file_path))
    result["model"] = model
    result["chunk_minutes"] = chunk_minutes
    result["overlap_seconds"] = overlap_seconds
    return save_transcription(file_path, result, original_filename)


@app.get("/", response_class=HTMLResponse)
async def dashboard():
    return render_dashboard(load_transcriptions())


@app.post("/audio")
async def upload_audio(file: UploadFile = File(...)):
    try:
        file_path = save_upload_file(file)
        normalized_path = PREPROCESSOR.convert_to_wav(file_path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return {
        "message": "Audio file uploaded successfully",
        "file_id": file_path.name,
        "file_path": str(file_path),
        "normalized_file_path": str(normalized_path),
    }


@app.post("/upload-and-transcribe")
async def upload_and_transcribe_from_form(
    file: UploadFile = File(...),
    model: str = Form("base"),
    chunk_minutes: float = Form(5),
    overlap_seconds: float = Form(5),
):
    original_filename = file.filename

    try:
        file_path = save_upload_file(file)
        await transcribe_saved_file(
            file_path,
            original_filename,
            model,
            chunk_minutes,
            overlap_seconds,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (FileNotFoundError, RuntimeError) as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return RedirectResponse("/", status_code=303)


@app.post("/transcribe")
async def transcribe_audio(
    file: UploadFile = File(...),
    model: str = Query("base", description="Whisper model size"),
    chunk_minutes: float = Query(5, gt=0, description="Length of each chunk in minutes"),
    overlap_seconds: float = Query(5, ge=0, description="Overlap between chunks in seconds"),
):
    original_filename = file.filename

    try:
        file_path = save_upload_file(file)
        result = await transcribe_saved_file(
            file_path,
            original_filename,
            model,
            chunk_minutes,
            overlap_seconds,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (FileNotFoundError, RuntimeError) as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return result
