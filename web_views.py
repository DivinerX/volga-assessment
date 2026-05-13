from html import escape


def render_dashboard(transcriptions: list[dict]) -> str:
    cards = []

    for item in transcriptions:
        segments = "".join(
            f"""
            <tr>
                <td>{segment["start_time"]}</td>
                <td>{segment["end_time"]}</td>
                <td>{escape(segment["text"])}</td>
            </tr>
            """
            for segment in item.get("segments", [])
        )

        cards.append(
            f"""
            <section class="card">
                <h2>{escape(item.get("original_filename", item.get("audio_file", "Audio")))}</h2>
                <audio controls src="{escape(item.get("audio_url", ""))}"></audio>
                <p>
                    Language: <strong>{escape(str(item.get("detected_language", "unknown")))}</strong>
                    | Duration: <strong>{item.get("duration_seconds", 0)}s</strong>
                    | Chunks: <strong>{item.get("chunk_count", 0)}</strong>
                </p>
                <h3>Transcript</h3>
                <p class="transcript">{escape(item.get("full_text", ""))}</p>
                <details>
                    <summary>View timestamped segments</summary>
                    <table>
                        <thead>
                            <tr>
                                <th>Start</th>
                                <th>End</th>
                                <th>Text</th>
                            </tr>
                        </thead>
                        <tbody>{segments}</tbody>
                    </table>
                </details>
            </section>
            """
        )

    cards_html = "\n".join(cards) or "<p>No uploaded audio yet.</p>"

    return f"""
    <!doctype html>
    <html lang="en">
    <head>
        <meta charset="utf-8">
        <title>Audio Transcription Service</title>
        <style>
            body {{
                background: #f6f7f9;
                color: #1f2937;
                font-family: Arial, sans-serif;
                margin: 0;
                padding: 32px;
            }}
            main {{
                margin: 0 auto;
                max-width: 960px;
            }}
            .card, form {{
                background: white;
                border: 1px solid #e5e7eb;
                border-radius: 12px;
                margin-bottom: 24px;
                padding: 24px;
            }}
            label {{
                display: block;
                font-weight: 600;
                margin-top: 12px;
            }}
            input, button {{
                margin-top: 6px;
                padding: 10px;
            }}
            button {{
                background: #2563eb;
                border: 0;
                border-radius: 8px;
                color: white;
                cursor: pointer;
                font-weight: 700;
            }}
            audio {{
                width: 100%;
            }}
            table {{
                border-collapse: collapse;
                margin-top: 12px;
                width: 100%;
            }}
            th, td {{
                border-bottom: 1px solid #e5e7eb;
                padding: 8px;
                text-align: left;
                vertical-align: top;
            }}
            .transcript {{
                line-height: 1.6;
                white-space: pre-wrap;
            }}
        </style>
    </head>
    <body>
        <main>
            <h1>Audio Transcription Service</h1>
            <form action="/upload-and-transcribe" method="post" enctype="multipart/form-data">
                <h2>Upload Audio</h2>
                <label>
                    Audio file
                    <input name="file" type="file" accept=".wav,.mp3,.m4a,.flac,audio/*" required>
                </label>
                <label>
                    Whisper model
                    <input name="model" value="base">
                </label>
                <label>
                    Chunk minutes
                    <input name="chunk_minutes" type="number" min="0.1" step="0.1" value="5">
                </label>
                <label>
                    Overlap seconds
                    <input name="overlap_seconds" type="number" min="0" step="1" value="5">
                </label>
                <button type="submit">Upload and Transcribe</button>
            </form>

            <h2>Uploaded Audio and Transcriptions</h2>
            {cards_html}
        </main>
    </body>
    </html>
    """
