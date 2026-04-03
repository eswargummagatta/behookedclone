# 🎞️ ReelsEditor Pro — Production Manual

This project has been upgraded to a high-end **"Cock/Ali Abdaal" style** production pipeline, utilizing **AI-driven scene direction**, **Remotion** for professional motion graphics, and **Multi-source B-roll** acquisition.

## 🚀 Quick Start
Run the full automated edit with the "BeHooked" premium theme:
```bash
./venv/bin/python3 edit.py input.mp4 -t behooked
```

---

## 🎨 Visual Style Guide
The editor is currently configured for the "Cock Style" aesthetic:
*   **Framing**: All content is placed inside a **Rounded Card** (Floating Rectangle) with 1080x1920 (9:16) aspect ratio.
*   **Captions**: Large bold **Capsule Captions** (White text on rounded Black background) centered at the bottom of the content card.
*   **Background**: Deep black canvas with subtle cinematic VFX (film grain, light leaks).

---

## 🏗️ Technical Architecture
### 1. AI Director (`modules/director.py`)
Uses **Groq (Llama-3.1-8b)** to semantically analyze your transcript and decide:
*   Which **Remotion Scenes** to trigger.
*   When to use **Split-Screen** vs. **Full Face**.
*   The best **Pinterest/Pexels** keywords for trending B-roll.

### 2. Motion Engine (`remotion/`)
A professional React-based animation project.
*   **Scene1Hook**: High-impact animated opening typography.
*   **Scene2-6**: Multi-step technical explanation layouts.
*   **Scene7CTA**: Professional social media call-to-action.

### 3. Sourcing Engine (`modules/broll.py`)
Prioritizes high-end visual discovery:
*   **Pinterest**: Trending, viral cinematic loops.
*   **Pexels/Pixabay**: High-definition (4K) portrait stock video.
*   **Storyblocks**: (Ready for API integration).

---

## 🛠️ Customization
### Changing the Spacing/Framing
Update the `build_split` and `build_full_face` functions in `modules/composer.py`.
Current Ratios:
*   **Card Width**: 1020px (30px side padding)
*   **Card Corner Radius**: 60px

### Training the Style
To train the AI on a new style:
1. Put a reference video in the root as `inspiration.mp4`.
2. Ask the assistant: *"Analyze inspiration.mp4 and update the framing settings."*

---

## 📝 Efficient Editing (Token Saving)
*   **Test Small**: Use a 10s video for style testing before running a 60s reel.
*   **Static Prompts**: The AI Director uses a highly optimized system prompt to avoid redundant token usage.
*   **Cache Assets**: The B-roll engine caches downloaded clips in `/tmp/reels_build` to avoid re-downloading across runs.
