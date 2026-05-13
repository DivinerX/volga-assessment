from config import ALLOWED_AUDIO_EXTENSIONS, PROCESSED_AUDIO_DIR
from pathlib import Path
import subprocess
import uuid
import wave


class AudioPreprocessor:
    def __init__(self, output_dir: str | Path = PROCESSED_AUDIO_DIR):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

    def validate(self, audio_path: str | Path) -> Path:
        audio_file = Path(audio_path)

        if not audio_file.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_file}")

        if audio_file.suffix.lower() not in ALLOWED_AUDIO_EXTENSIONS:
            raise ValueError("Unsupported audio format. Please use WAV, MP3, M4A, or FLAC.")

        return audio_file

    def convert_to_wav(self, audio_path: str | Path) -> Path:
        audio_file = self.validate(audio_path)
        output_path = self.output_dir / f"{audio_file.stem}-{uuid.uuid4()}.wav"

        command = [
            "ffmpeg",
            "-y",
            "-i",
            str(audio_file),
            "-ac",
            "1",
            "-ar",
            "16000",
            str(output_path),
        ]

        self._run_ffmpeg(command)
        return output_path

    def split_wav(
        self,
        wav_path: str | Path,
        chunk_minutes: float = 5,
        overlap_seconds: float = 5,
    ) -> list[tuple[Path, float]]:
        wav_file = Path(wav_path)

        if not wav_file.exists():
            raise FileNotFoundError(f"Audio file not found: {wav_file}")

        chunk_seconds = chunk_minutes * 60

        if chunk_seconds <= 0:
            raise ValueError("chunk_minutes must be greater than zero.")

        if overlap_seconds < 0 or overlap_seconds >= chunk_seconds:
            raise ValueError("overlap_seconds must be zero or less than the chunk length.")

        duration_seconds = self.get_wav_duration(wav_file)

        if duration_seconds <= chunk_seconds:
            return [(wav_file, 0.0)]

        chunk_dir = self.output_dir / "chunks"
        chunk_dir.mkdir(exist_ok=True)

        chunks = []
        start_time = 0.0
        chunk_index = 1
        step_seconds = chunk_seconds - overlap_seconds

        while start_time < duration_seconds:
            output_path = chunk_dir / f"{wav_file.stem}-chunk-{chunk_index:04d}.wav"
            chunk_length = min(chunk_seconds, duration_seconds - start_time)
            command = [
                "ffmpeg",
                "-y",
                "-ss",
                str(start_time),
                "-i",
                str(wav_file),
                "-t",
                str(chunk_length),
                "-ac",
                "1",
                "-ar",
                "16000",
                str(output_path),
            ]

            self._run_ffmpeg(command)
            chunks.append((output_path, start_time))

            start_time += step_seconds
            chunk_index += 1

        return chunks

    def get_wav_duration(self, wav_path: str | Path) -> float:
        with wave.open(str(wav_path), "rb") as wav_file:
            frames = wav_file.getnframes()
            frame_rate = wav_file.getframerate()
            return frames / float(frame_rate)

    def _run_ffmpeg(self, command: list[str]) -> None:
        try:
            subprocess.run(command, check=True, capture_output=True, text=True)
        except FileNotFoundError as exc:
            raise RuntimeError("ffmpeg is required to preprocess audio files.") from exc
        except subprocess.CalledProcessError as exc:
            error_message = exc.stderr.strip() or "Unknown ffmpeg error"
            raise RuntimeError(f"Audio preprocessing failed: {error_message}") from exc
