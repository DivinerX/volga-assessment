from audio_processing import AudioPreprocessor
from faster_whisper import WhisperModel
from pathlib import Path


class TimestampedTranscriptionService:
    def __init__(
        self,
        model_size: str = "base",
        chunk_minutes: float = 5,
        overlap_seconds: float = 5,
    ):
        self.model = WhisperModel(model_size, device="cpu", compute_type="int8")
        self.preprocessor = AudioPreprocessor()
        self.chunk_minutes = chunk_minutes
        self.overlap_seconds = overlap_seconds

    def transcribe_with_timestamps(self, audio_path: str) -> dict:
        audio_file = Path(audio_path)
        normalized_audio = self.preprocessor.convert_to_wav(audio_file)
        chunks = self.preprocessor.split_wav(
            normalized_audio,
            chunk_minutes=self.chunk_minutes,
            overlap_seconds=self.overlap_seconds,
        )

        timestamped_segments = []
        full_text_parts = []
        detected_language = None

        for chunk_path, chunk_start_time in chunks:
            segments, info = self.model.transcribe(str(chunk_path))
            detected_language = detected_language or info.language

            for segment in segments:
                text = segment.text.strip()
                start_time = round(segment.start + chunk_start_time, 2)
                end_time = round(segment.end + chunk_start_time, 2)

                if timestamped_segments and end_time <= timestamped_segments[-1]["end_time"]:
                    continue

                timestamped_segments.append(
                    {
                        "start_time": start_time,
                        "end_time": end_time,
                        "text": text,
                    }
                )

                full_text_parts.append(text)

        return {
            "audio_file": audio_file.name,
            "normalized_audio_file": str(normalized_audio),
            "detected_language": detected_language,
            "duration_seconds": round(self.preprocessor.get_wav_duration(normalized_audio), 2),
            "chunk_count": len(chunks),
            "segments": timestamped_segments,
            "full_text": " ".join(full_text_parts),
        }
