import whisper

def transcribe(video_path: str) -> list[dict]:
    print("  Loading Whisper model...")
    model = whisper.load_model("base")

    print("  Transcribing video...")
    result = model.transcribe(video_path, word_timestamps=True)

    segments = []
    for seg in result["segments"]:
        segments.append({
            "text":     seg["text"].strip(),
            "start":    round(seg["start"], 2),
            "end":      round(seg["end"], 2),
            "duration": round(seg["end"] - seg["start"], 2),
            "words":    seg.get("words", [])
        })

    print(f"  Found {len(segments)} segments")
    for s in segments:
        print(f"    [{s['start']:.1f}s → {s['end']:.1f}s] {s['text']}")

    return segments