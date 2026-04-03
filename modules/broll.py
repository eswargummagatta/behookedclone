import os
import requests
import subprocess
import random
import json

LIBRARY_DIR  = os.path.expanduser(
    "~/Desktop/reels_editor/broll_library"
)
LIBRARY_INDEX = None

STOPWORDS = {
    "the","a","an","is","are","was","were","and","or","but",
    "in","on","at","to","for","of","with","this","that","it",
    "you","we","they","will","can","have","has","just","very",
    "so","do","be","my","your","our","about","what","how","when",
    "if","want","need","its","from","into","than","then","there",
    "here","now","get","got","let","all","no","not","i"
}

KEYWORD_TO_CATEGORY = {
    "code": "coding", "coding": "coding",
    "script": "coding", "repo": "coding",
    "github": "coding", "python": "coding",
    "developer": "coding", "programming": "coding",
    "terminal": "coding", "deploy": "coding",
    "install": "coding", "build": "coding",
    "ai": "ai_robots", "agents": "ai_robots",
    "model": "ai_robots", "gpt": "ai_robots",
    "llm": "ai_robots", "automation": "ai_robots",
    "robot": "ai_robots", "autopilot": "ai_robots",
    "money": "business_money", "million": "business_money",
    "billion": "business_money", "startup": "business_money",
    "founder": "business_money", "business": "business_money",
    "city": "city_urban", "network": "city_urban",
    "internet": "city_urban", "global": "city_urban",
    "scale": "success_growth", "growth": "success_growth",
    "success": "success_growth", "launch": "success_growth",
    "boom": "success_growth", "fast": "success_growth",
    "work": "people_working", "working": "people_working",
    "struggle": "people_working", "focus": "people_working",
    "copy": "people_working", "plug": "people_working",
    "download": "people_working", "zero": "people_working",
}

def load_library() -> dict:
    global LIBRARY_INDEX
    if LIBRARY_INDEX is not None:
        return LIBRARY_INDEX
    index_path = f"{LIBRARY_DIR}/index.json"
    if os.path.exists(index_path):
        with open(index_path) as f:
            LIBRARY_INDEX = json.load(f)
        total = sum(len(v) for v in LIBRARY_INDEX.values())
        print(f"    Library loaded: {total} clips")
    else:
        LIBRARY_INDEX = {}
    return LIBRARY_INDEX

def get_from_library(text: str, duration: float,
                     output_path: str) -> bool:
    library = load_library()
    if not library:
        return False

    words = [
        w.lower().strip(".,!?'\"")
        for w in text.split()
    ]

    # Find best category
    category = None
    for word in words:
        if word in KEYWORD_TO_CATEGORY:
            category = KEYWORD_TO_CATEGORY[word]
            break

    # Fallback to people_working
    if not category:
        category = "people_working"

    clips = library.get(category, [])
    if not clips:
        # Try any category
        for cat, cat_clips in library.items():
            if cat_clips:
                clips = cat_clips
                category = cat
                break

    if not clips:
        return False

    # Pick random clip from category
    clip = random.choice(clips)
    if not os.path.exists(clip):
        return False

    print(f"    Library clip: {category} → {os.path.basename(clip)}")

    # Trim to needed duration
    cmd = [
        "ffmpeg", "-i", clip,
        "-t", str(duration),
        "-c:v", "libx264",
        "-an", "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0

PEXELS_API_KEY  = os.getenv("PEXELS_API_KEY", "")
PIXABAY_API_KEY = os.getenv("PIXABAY_API_KEY", "")

KEYWORD_MAP = {
    "download":   "high speed internet fiber optic",
    "plug":       "technology connection network server",
    "boom":       "explosion energy powerful motion",
    "autopilot":  "futuristic ai robot automation",
    "coding":     "programmer dark room multiple screens",
    "code":       "software developer typing keyboard",
    "building":   "developer focused working laptop",
    "struggle":   "person thinking problem solving",
    "copy":       "technology data transfer fast",
    "scale":      "business growth skyscraper city",
    "repo":       "developer github open source",
    "agents":     "artificial intelligence robot",
    "ai":         "artificial intelligence neural network",
    "tool":       "powerful technology software",
    "deploy":     "server data center cloud computing",
    "install":    "technology setup computer server",
    "launch":     "rocket launch startup energy",
    "system":     "computer network server room",
    "network":    "network connection global internet",
    "run":        "fast execution speed technology",
    "automate":   "robot automation manufacturing",
    "script":     "code terminal dark screen",
    "api":        "data connection server request",
    "model":      "artificial intelligence brain",
    "zero":       "starting fresh clean minimal",
    "money":      "money finance success business",
    "million":    "success wealth business growth",
    "startup":    "startup office team collaboration",
    "founder":    "entrepreneur business meeting",
    "growth":     "business chart success upward",
    "fast":       "speed motion blur dynamic",
    "free":       "open freedom technology access",
    "link":       "connection chain network",
    "comment":    "social media engagement community",
    "want":       "motivation ambition success",
    "need":       "solution technology modern",
}

def extract_keyword(text: str) -> str:
    words = [
        w.lower().strip(".,!?'\"")
        for w in text.split()
        if w.lower().strip(".,!?'\"") not in STOPWORDS
        and len(w) > 3
    ]
    for word in words:
        if word in KEYWORD_MAP:
            return KEYWORD_MAP[word]

    top = words[:3]
    if not top:
        return "technology innovation cinematic"

    tech_words   = {"code","build","deploy","run","create","develop"}
    action_words = {"fast","boom","launch","scale","grow","start"}

    word_set = set(words)
    if word_set & tech_words:
        return f"programmer {' '.join(top[:2])} cinematic"
    elif word_set & action_words:
        return f"{' '.join(top[:2])} dynamic motion"
    else:
        return f"technology {' '.join(top[:2])} cinematic"

# ── Pexels video search ───────────────────────────────────────
def search_pexels(keyword: str, w: int, h: int) -> str | None:
    is_portrait = h > w
    headers = {"Authorization": PEXELS_API_KEY}
    params  = {
        "query":       keyword,
        "per_page":    10,
        "orientation": "portrait" if is_portrait else "landscape",
        "size":        "medium"
    }
    try:
        r    = requests.get(
            "https://api.pexels.com/videos/search",
            headers=headers, params=params, timeout=10
        )
        data = r.json()
        if not data.get("videos"):
            return None

        # Pick random from top 5 for variety
        videos = data["videos"][:5]
        video  = random.choice(videos)

        for f in video["video_files"]:
            if f.get("quality") == "hd":
                return f["link"]
        return video["video_files"][0]["link"]
    except Exception as e:
        print(f"    Pexels error: {e}")
    return None

# ── Pixabay video search ──────────────────────────────────────
def search_pixabay(keyword: str, w: int, h: int) -> str | None:
    is_portrait = h > w
    params = {
        "key":          PIXABAY_API_KEY,
        "q":            keyword,
        "video_type":   "film",
        "per_page":     10,
        "safesearch":   "true",
    }
    try:
        r    = requests.get(
            "https://pixabay.com/api/videos/",
            params=params, timeout=10
        )
        data = r.json()
        if not data.get("hits"):
            return None

        hits = data["hits"][:5]
        hit  = random.choice(hits)
        vids = hit.get("videos", {})

        # Try large first, then medium, then small
        for quality in ["large", "medium", "small"]:
            v = vids.get(quality, {})
            if v.get("url"):
                return v["url"]
    except Exception as e:
        print(f"    Pixabay error: {e}")
    return None

# ── Score a video URL by resolution ──────────────────────────
def score_url(url: str) -> int:
    if not url:
        return 0
    url_lower = url.lower()
    if "3840" in url_lower or "4k" in url_lower:
        return 4
    if "1920" in url_lower or "hd" in url_lower:
        return 3
    if "1280" in url_lower:
        return 2
    if "pixabay" in url_lower:
        return 2  # Pixabay tends to have better quality
    return 1

# ── Search both and pick best ─────────────────────────────────
def search_best(keyword: str, w: int, h: int) -> str | None:
    print(f"    Searching Pexels...")
    pexels_url  = search_pexels(keyword, w, h)

    print(f"    Searching Pixabay...")
    pixabay_url = search_pixabay(keyword, w, h)

    if pexels_url and pixabay_url:
        # Pick pixabay if it scores better (usually better quality)
        ps = score_url(pexels_url)
        px = score_url(pixabay_url)
        best = pixabay_url if px >= ps else pexels_url
        source = "Pixabay" if px >= ps else "Pexels"
        print(f"    Best source: {source}")
        return best
    elif pixabay_url:
        print(f"    Using Pixabay")
        return pixabay_url
    elif pexels_url:
        print(f"    Using Pexels")
        return pexels_url

def _search_pinterest_video(keyword: str, w: int, h: int) -> str | None:
    """Find trending cinematic videos on Pinterest via web search."""
    from modules.web import search_web
    query = f"site:pinterest.com video {keyword} cinematic portrait 9:16"
    results = search_web(query)
    
    # Simple extraction: Look for video links in metadata or results
    # (In real production, this requires a specialized scraper or API)
    for res in results:
        # Check if result looks like a direct video link or a high quality pin
        if "video" in res.get("snippet", "").lower() or "mp4" in res.get("url", "").lower():
            return res.get("url")
    return None

def _is_premium_niche(text: str) -> bool:
    """Check if content needs trending Pinterest-style visuals."""
    niches = {"luxury", "minimal", "tech", "aesthetic", "future", "money", "mindset", "success"}
    t_lower = text.lower()
    return any(n in t_lower for n in niches)

# ── Download file ─────────────────────────────────────────────
def download_file(url: str, path: str) -> bool:
    try:
        r = requests.get(url, stream=True, timeout=60)
        with open(path, "wb") as f:
            for chunk in r.iter_content(8192):
                f.write(chunk)
        return os.path.getsize(path) > 10000
    except Exception as e:
        print(f"    Download error: {e}")
        return False

# ── Trim and scale video ──────────────────────────────────────
def trim_video(input_path: str, output_path: str,
               duration: float, w: int, h: int) -> bool:
    cmd = [
        "ffmpeg", "-i", input_path,
        "-t", str(duration),
        "-vf",
        f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,"
        f"crop={w*2}:{h*2},"
        f"scale={w}:{h}",
        "-c:v", "libx264",
        "-r", "25",
        "-an",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0

# ── Image to video with Ken Burns ────────────────────────────
def image_to_video(image_path: str, output_path: str,
                   duration: float, w: int, h: int) -> bool:
    """
    Convert image to video with dynamic Ken Burns effect.
    Uses zoom + pan for cinematic motion.
    """
    import random

    # Randomize direction for variety
    directions = ["zoom_in", "zoom_out", "pan_left", "pan_right", "diagonal"]
    direction = random.choice(directions)

    fps = 25
    zoom_rate = 0.0008  # Slow, cinematic zoom

    if direction == "zoom_in":
        # Slow zoom in
        cmd = [
            "ffmpeg",
            "-loop", "1",
            "-i", image_path,
            "-t", str(duration),
            "-vf",
            f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,"
            f"crop={w*2}:{h*2},"
            f"zoompan=z='min(zoom+{zoom_rate},{1.2})':"
            f"d={fps}:"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='ih/2-(ih/zoom/2)':"
            f"s={w}x{h}:fps={fps}",
            "-c:v", "libx264",
            "-preset", "fast",
            "-r", str(fps),
            "-an",
            "-y", output_path
        ]
    elif direction == "zoom_out":
        # Zoom out effect
        cmd = [
            "ffmpeg",
            "-loop", "1",
            "-i", image_path,
            "-t", str(duration),
            "-vf",
            f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,"
            f"crop={w*2}:{h*2},"
            f"zoompan=z='max(zoom-{zoom_rate},1.0)':"
            f"d={fps}:"
            f"x='iw/2-(iw/zoom/2)':"
            f"y='ih/2-(ih/zoom/2)':"
            f"s={w}x{h}:fps={fps}",
            "-c:v", "libx264",
            "-preset", "fast",
            "-r", str(fps),
            "-an",
            "-y", output_path
        ]
    elif direction == "pan_left":
        cmd = [
            "ffmpeg",
            "-loop", "1",
            "-i", image_path,
            "-t", str(duration),
            "-vf",
            f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,"
            f"crop={w*2}:{h*2},"
            f"zoompan=z=1.1:d={fps}:"
            f"x='iw/2-(iw/zoom/2)-({w*0.1}*t/{duration})':"
            f"y='ih/2-(ih/zoom/2)':"
            f"s={w}x{h}:fps={fps}",
            "-c:v", "libx264",
            "-preset", "fast",
            "-r", str(fps),
            "-an",
            "-y", output_path
        ]
    elif direction == "pan_right":
        cmd = [
            "ffmpeg",
            "-loop", "1",
            "-i", image_path,
            "-t", str(duration),
            "-vf",
            f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,"
            f"crop={w*2}:{h*2},"
            f"zoompan=z=1.1:d={fps}:"
            f"x='iw/2-(iw/zoom/2)+({w*0.1}*t/{duration})':"
            f"y='ih/2-(ih/zoom/2)':"
            f"s={w}x{h}:fps={fps}",
            "-c:v", "libx264",
            "-preset", "fast",
            "-r", str(fps),
            "-an",
            "-y", output_path
        ]
    else:  # diagonal
        cmd = [
            "ffmpeg",
            "-loop", "1",
            "-i", image_path,
            "-t", str(duration),
            "-vf",
            f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,"
            f"crop={w*2}:{h*2},"
            f"zoompan=z='min(zoom+{zoom_rate},{1.15})':"
            f"d={fps}:"
            f"x='iw/2-(iw/zoom/2)+({w*0.08}*t/{duration})':"
            f"y='ih/2-(ih/zoom/2)-({h*0.05}*t/{duration})':"
            f"s={w}x{h}:fps={fps}",
            "-c:v", "libx264",
            "-preset", "fast",
            "-r", str(fps),
            "-an",
            "-y", output_path
        ]

    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        print(f"    Ken Burns failed, trying simple version...")
        # Simpler fallback
        cmd = [
            "ffmpeg",
            "-loop", "1",
            "-i", image_path,
            "-t", str(duration),
            "-vf", f"scale={w}:{h}",
            "-c:v", "libx264",
            "-r", "25",
            "-an",
            "-y", output_path
        ]
        r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0

# ── Search Pixabay images as fallback ────────────────────────
def search_pixabay_image(keyword: str) -> str | None:
    params = {
        "key":        PIXABAY_API_KEY,
        "q":          keyword,
        "image_type": "photo",
        "per_page":   10,
        "safesearch": "true",
        "order":      "popular"
    }
    try:
        r    = requests.get(
            "https://pixabay.com/api/",
            params=params, timeout=10
        )
        data = r.json()
        if data.get("hits"):
            hits = data["hits"][:5]
            hit  = random.choice(hits)
            return hit.get("largeImageURL")
    except Exception as e:
        print(f"    Pixabay image error: {e}")
    return None

# ── Main get_broll function ───────────────────────────────────
def get_broll(text: str, duration: float,
              output_path: str, index: int = 0,
              width: int = 1080,
              height: int = 1920) -> bool:
    """
    Get HIGH-QUALITY B-roll video for given text.
    STRICTLY VIDEO ONLY. No static images allowed.
    """
    # ── Priority 1: AI Tool Record (Dynamic scroll) ─────────────
    if _is_ai_related_keyword(text):
        from modules.screenshot import get_screenshot_visual
        print(f"    AI tool detected, capturing dynamic screen record...")
        if get_screenshot_visual(text, duration, output_path, width, height):
            return True

    # ── Priority 1: Pinterest (Trending/Viral Visuals) ──────────
    if _is_premium_niche(text):
        print(f"    Searching Pinterest for trending visual: '{keyword}'...")
        pin_v = _search_pinterest_video(keyword, width, height)
        if pin_v:
            if download_file(pin_v, tmp_raw):
                if trim_video(tmp_raw, output_path, duration, width, height):
                    print(f"    ✓ Pinterest B-roll ready")
                    try: os.remove(tmp_raw)
                    except: pass
                    return True

    # ── Priority 2: Professional Stock Video (Pexels/Pixabay) ───
    keyword = extract_keyword(text)
    
    # Try multiple keyword variants for 'Viral' impact to ensure VIDEO hits
    variants = [
        f"cinematic {keyword}",
        f"high tech {keyword}",
        f"professional {keyword}",
        f"abstract {keyword}",
        keyword
    ]
    
    tmp_raw = f"/tmp/broll_raw_{index}.mp4"
    
    for kw in variants:
        print(f"    Searching video for: '{kw}'...")
        video_url = search_best(kw, width, height)
        if video_url:
            if download_file(video_url, tmp_raw):
                if trim_video(tmp_raw, output_path, duration, width, height):
                    print(f"    ✓ Video B-roll ready ('{kw}')")
                    try: os.remove(tmp_raw)
                    except: pass
                    return True

    # ── Priority 3: Ultimate Fallback (High Quality Tech Loop) ──
    fallback_v = "https://player.vimeo.com/external/494254075.hd.mp4?s=25fb524b07fb31c7128532454641e7371f496735&profile_id=175"
    print(f"    Using high-quality fallback loop...")
    if download_file(fallback_v, tmp_raw):
        if trim_video(tmp_raw, output_path, duration, width, height):
            try: os.remove(tmp_raw)
            except: pass
            return True

    print(f"    ✗ No b-roll found")
    return False

    """Check if keyword is AI/LLM related for screenshot prioritization."""
    ai_terms = {
        "llm", "gpt", "claude", "chatgpt", "openai", "gemini", "llama",
        "mistral", "anthropic", "perplexity", "cursor", "copilot", "replicate",
        "huggingface", "hugging", "groq", "agent", "autonomous", "ai", "agentic",
        "rag", "embedding", "vector", "fine-tun", "model", "chatbot", "conversational",
        "generative", "stable", "diffusion", "midjourney", "dall", "sora", "suno",
        "neural", "machine", "learning", "deep", "automation"
    }
    kw_lower = keyword.lower()
    return any(term in kw_lower for term in ai_terms)