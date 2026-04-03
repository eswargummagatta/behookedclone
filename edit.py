import sys
import os
import argparse
from modules.transcribe import transcribe
from modules.director import direct
from modules.composer import compose
from modules.templates import get_template
from modules.audio import extract_audio

def main():
    parser = argparse.ArgumentParser(description="reels_editor — AI-powered video editor")
    parser.add_argument("video_path", help="Input video file")
    parser.add_argument("-o", "--output", default="output.mp4", help="Output file (default: output.mp4)")
    parser.add_argument("-t", "--template", default="viral",
                       choices=["viral", "cinematic", "minimal", "energetic", "professional", "behooked"],
                       help="Edit template style (default: viral)")
    parser.add_argument("--no-beat-sync", dest="beat_sync", action="store_false", default=True,
                       help="Disable beat-synced editing")
    parser.add_argument("--preview", action="store_true",
                       help="Generate quick preview before full render")
    parser.add_argument("--music", dest="music_path",
                       help="Path to background music file")
    parser.add_argument("--caption-theme", dest="caption_theme",
                       choices=["bold", "neon", "retro", "minimal", "gradient"],
                       help="Override caption theme")
    parser.add_argument("--caption-animation", dest="caption_animation",
                       choices=["pop", "bounce", "karaoke", "typewriter", "slide_fade", "ripple"],
                       help="Override caption animation")
    parser.add_argument("--premiere", action="store_true",
                       help="Export to Premiere Pro (.jsx script) instead of rendering with FFmpeg")
    parser.add_argument("--mogrt", dest="mogrt_name", default="Premium Text 8.mogrt",
                       help="Name of MOGRT file to use for Premiere export (default: Premium Text 8.mogrt)")

    args = parser.parse_args()

    video_path = args.video_path
    output_path = args.output

    if not os.path.exists(video_path):
        print(f"Video not found: {video_path}")
        return

    # Load template
    template = get_template(args.template)
    print(f"\n  Template: {args.template}")
    print(f"  Theme: {template.get('caption', {}).get('theme', 'bold')}")
    print(f"  Transitions: {', '.join(template.get('transitions', ['cross_dissolve']))}")

    # Override caption settings from CLI args
    if args.caption_theme:
        template.setdefault("caption", {})["theme"] = args.caption_theme
    if args.caption_animation:
        template.setdefault("caption", {})["animation"] = args.caption_animation

    beats = None
    audio_path = None

    # Beat detection
    if args.beat_sync:
        try:
            from modules.beat_detection import detect_beats
            audio_path = "/tmp/reels_audio/extracted.wav"
            os.makedirs("/tmp/reels_audio", exist_ok=True)
            extract_audio(video_path, audio_path)
            beats = detect_beats(audio_path)
            print(f"  Beat sync: ON ({beats.get('tempo', 0):.1f} BPM, {len(beats.get('beats', []))} beats)")
        except ImportError:
            print("  Beat sync: librosa not available, disabling")
            args.beat_sync = False
        except Exception as e:
            print(f"  Beat sync: failed ({e}), disabling")
            args.beat_sync = False

    # Optional music path from CLI or env
    music_path = args.music_path or os.getenv("MUSIC_PATH")
    if music_path:
        os.environ["MUSIC_PATH"] = music_path

    print(f"\n{'='*50}")
    print(f"  ReelsEditor — Auto Edit")
    print(f"  Input:  {video_path}")
    print(f"  Output: {output_path}")
    print(f"{'='*50}")

    # Step 1: Transcribe
    print("\n[1/3] Transcribing...")
    segments = transcribe(video_path)

    # Step 2: Director decisions (with template + beats)
    print("\n[2/3] AI Director...")
    decisions = direct(segments, template=template, beats=beats)

    # Optional preview
    if args.preview:
        print("\n[Preview] Generating preview...")
        try:
            from modules.preview import generate_preview
            preview_path = output_path.replace(".mp4", "_preview.mp4")
            generate_preview(decisions, video_path, segments, preview_path)
        except Exception as e:
            print(f"  Preview failed: {e}")

    # Step 3: Compose (with template + beats) or Export to Premiere
    if args.premiere:
        print("\n[3/3] Generating Premiere Pro Script...")
        output_script_path = output_path.replace(".mp4", "_build.jsx")
        try:
            from modules.premiere_export import export_to_premiere
            export_to_premiere(decisions, video_path, output_script_path, mogrt_name=args.mogrt_name)
        except Exception as e:
            print(f"  [ERROR] Premiere export failed: {e}")
    else:
        print("\n[3/3] Composing with FFmpeg...")
        compose(
            decisions,
            video_path,
            segments,
            output_path,
            template=template,
            beats=beats,
            audio_path=audio_path
        )

if __name__ == "__main__":
    main()
