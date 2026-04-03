import os
import requests
import subprocess
import random
import json
from dotenv import load_dotenv

load_dotenv()

PEXELS_API_KEY  = os.getenv("PEXELS_API_KEY", "")
PIXABAY_API_KEY = os.getenv("PIXABAY_API_KEY", "")

LIBRARY_DIR = os.path.expanduser("~/Desktop/reels_editor/broll_library")

# ── Best search terms per category ────────────────────────────
CATEGORIES = {
    "coding": [
        "programmer typing dark room",
        "software developer multiple screens",
        "coding terminal hacker",
        "developer laptop night",
        "programming code screen",
    ],
    "ai_robots": [
        "artificial intelligence robot futuristic",
        "neural network visualization",
        "machine learning data science",
        "robot automation factory",
        "ai chatbot technology",
    ],
    "business_money": [
        "business success money",
        "entrepreneur office meeting",
        "stock market trading",
        "dollar bills money finance",
        "business deal handshake",
    ],
    "city_urban": [
        "city timelapse night lights",
        "urban street cinematic",
        "skyscraper city aerial",
        "busy city street people",
        "downtown city drone shot",
    ],
    "success_growth": [
        "success achievement celebration",
        "growth chart upward arrow",
        "winner podium achievement",
        "startup success team",
        "motivation inspiration running",
    ],
    "people_working": [
        "person working laptop coffee",
        "team collaboration office",
        "focused person working",
        "remote work home office",
        "creative person thinking",
    ],
}

# ── Keyword to category mapping ────────────────────────────────
KEYWORD_TO_CATEGORY = {
    # Coding
    "code": "coding", "coding": "coding",
    "script": "coding", "repo": "coding",
    "github": "coding", "python": "coding",
    "developer": "coding", "programming": "coding",
    "terminal": "coding", "deploy": "coding",
    "install": "coding", "build": "coding",

    # AI
    "ai": "ai_robots", "agents": "ai_robots",
    "model": "ai_robots", "gpt": "ai_robots",
    "llm": "ai_robots", "automation": "ai_robots",
    "robot": "ai_robots", "autopilot": "ai_robots",
    "neural": "ai_robots", "machine": "ai_robots",

    # Business
    "money": "business_money", "million": "business_money",
    "billion": "business_money", "startup": "business_money",
    "founder": "business_money", "business": "business_money",
    "revenue": "business_money", "profit": "business_money",

    # City
    "city": "city_urban", "urban": "city_urban",
    "network": "city_urban", "internet": "city_urban",
    "global": "city_urban", "world": "city_urban",

    # Success
    "scale": "success_growth", "growth": "success_growth",
    "success": "success_growth", "win": "success_growth",
    "achieve": "success_growth", "launch": "success_growth",
    "boom": "success_growth", "fast": "success_growth",

    # People
    "work": "people_working", "working": "people_working",
    "struggle": "people_working", "focus": "people_working",
    "copy": "people_working", "plug": "people_working",
    "download": "people_working", "zero": "people_working",
}

def search_pexels_video(query: str) -> list:
    headers = {"Authorization": PEXELS_API_KEY}
    params  = {
        "query": query, "per_page": 5,
        "orientation": "portrait", "size": "large"
    }
    try:
        r    = requests.get(
            "https://api.pexels.com/videos/search",
            headers=headers, params=params, timeout=10
        )
        data = r.json()
        urls = []
        for video in data.get("videos", []):
            for f in video.get("video_files", []):
                if f.get("quality") == "hd":
                    urls.append(f["link"])
                    break
        return urls
    except:
        return []

def search_pixabay_video(query: str) -> list:
    params = {
        "key": PIXABAY_API_KEY, "q": query,
        "video_type": "film", "per_page": 5,
        "safesearch": "true"
    }
    try:
        r    = requests.get(
            "https://pixabay.com/api/videos/",
            params=params, timeout=10
        )
        data = r.json()
        urls = []
        for hit in data.get("hits", []):
            vids = hit.get("videos", {})
            for q in ["large", "medium"]:
                url = vids.get(q, {}).get("url")
                if url:
                    urls.append(url)
                    break
        return urls
    except:
        return []

def download_clip(url: str, path: str) -> bool:
    try:
        r = requests.get(url, stream=True, timeout=60)
        with open(path, "wb") as f:
            for chunk in r.iter_content(8192):
                f.write(chunk)
        size = os.path.getsize(path)
        return size > 500000  # at least 500KB
    except:
        return False

def process_clip(input_path: str, output_path: str) -> bool:
    cmd = [
        "ffmpeg", "-i", input_path,
        "-t", "8",  # max 8 seconds per clip
        "-vf",
        "scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920",
        "-c:v", "libx264",
        "-r", "25",
        "-an",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode == 0:
        os.remove(input_path)
        return True
    return False

def build_library():
    os.makedirs(LIBRARY_DIR, exist_ok=True)
    index = {}

    for category, queries in CATEGORIES.items():
        cat_dir = f"{LIBRARY_DIR}/{category}"
        os.makedirs(cat_dir, exist_ok=True)
        index[category] = []

        print(f"\n{'='*40}")
        print(f"Category: {category}")
        print(f"{'='*40}")

        clip_count = 0
        for query in queries:
            if clip_count >= 8:  # max 8 clips per category
                break

            print(f"\n  Query: '{query}'")

            # Search both sources
            urls = search_pexels_video(query)
            urls += search_pixabay_video(query)

            if not urls:
                print(f"  No results found")
                continue

            # Try each URL
            for i, url in enumerate(urls[:3]):
                clip_num  = clip_count + 1
                raw_path  = f"{cat_dir}/raw_{clip_num}.mp4"
                final_path = f"{cat_dir}/clip_{clip_num:02d}.mp4"

                if os.path.exists(final_path):
                    print(f"  Already exists: {final_path}")
                    index[category].append(final_path)
                    clip_count += 1
                    break

                print(f"  Downloading clip {clip_num}...")
                if download_clip(url, raw_path):
                    print(f"  Processing...")
                    if process_clip(raw_path, final_path):
                        size = os.path.getsize(final_path)
                        print(f"  ✓ Saved: {final_path} ({size//1024}KB)")
                        index[category].append(final_path)
                        clip_count += 1
                        break
                    else:
                        print(f"  ✗ Processing failed")
                        try: os.remove(raw_path)
                        except: pass
                else:
                    print(f"  ✗ Download failed")

        print(f"\n  Total clips for {category}: {clip_count}")

    # Save index
    index_path = f"{LIBRARY_DIR}/index.json"
    with open(index_path, "w") as f:
        json.dump(index, f, indent=2)

    print(f"\n{'='*40}")
    print(f"Library built! Index saved to {index_path}")
    total = sum(len(v) for v in index.values())
    print(f"Total clips: {total}")

    return index

if __name__ == "__main__":
    build_library()