import os
import re
import subprocess
import hashlib
from playwright.sync_api import sync_playwright

os.makedirs("/tmp/screenshots", exist_ok=True)

# ── PRIORITY: AI Tool URLs for screenshot/screenrecord ──────────
# When these keywords appear, we capture the actual AI tool interface
AI_TOOL_URLS = {
    # AI Chatbots / Assistants
    "claude": ("Claude AI", "https://claude.ai"),
    "claude ai": ("Claude AI", "https://claude.ai"),
    "anthropic": ("Claude AI", "https://claude.ai"),
    "chatgpt": ("ChatGPT", "https://chat.openai.com"),
    "gpt": ("ChatGPT", "https://chat.openai.com"),
    "gpt-4": ("ChatGPT", "https://chat.openai.com"),
    "gpt4": ("ChatGPT", "https://chat.openai.com"),
    "openai": ("OpenAI", "https://openai.com"),
    "gemini": ("Google Gemini", "https://gemini.google.com"),
    "google ai": ("Google AI", "https://aistudio.google.com"),
    "perplexity": ("Perplexity AI", "https://perplexity.ai"),
    "llama": ("Meta Llama", "https://llama.meta.com"),
    "mistral": ("Mistral AI", "https://mistral.ai"),
    "grok": ("xAI Grok", "https://x.ai"),

    # AI Coding Tools
    "cursor": ("Cursor AI", "https://cursor.sh"),
    "cursor ai": ("Cursor AI", "https://cursor.sh"),
    "copilot": ("GitHub Copilot", "https://github.com/features/copilot"),
    "github copilot": ("GitHub Copilot", "https://github.com/features/copilot"),
    "replit": ("Replit", "https://replit.com"),
    "replit ai": ("Replit", "https://replit.com"),

    # AI Platforms
    "huggingface": ("Hugging Face", "https://huggingface.co/models"),
    "hugging face": ("Hugging Face", "https://huggingface.co/models"),
    "replicate": ("Replicate", "https://replicate.com"),
    "groq": ("Groq", "https://console.groq.com"),
    "groqcloud": ("Groq", "https://console.groq.com"),
    "together": ("Together AI", "https://together.ai"),
    "anyscale": ("Anyscale", "https://anyscale.com"),
    "openrouter": ("OpenRouter", "https://openrouter.ai"),

    # AI Agent Platforms
    "agent": ("AI Agent", "https://claude.ai"),  # Generic agent → Claude
    "autonomous": ("AI Agent", "https://claude.ai"),
    "browserbase": ("Browserbase", "https://www.browserbase.com"),
    "phrasee": ("Phrasee", "https://phrasee.ai"),

    # AI Development Tools
    "langchain": ("LangChain", "https://python.langchain.com"),
    "langsmith": ("LangSmith", "https://smith.langchain.com"),
    "dspy": ("DSPy", "https://dspy.ai"),
    "llamaindex": ("LlamaIndex", "https://www.llamaindex.ai"),
    "crewai": ("CrewAI", "https://crewai.com"),
    "autogen": ("AutoGen", "https://microsoft.github.io/autogen"),

    # Vector/Embedding
    "pinecone": ("Pinecone", "https://www.pinecone.io"),
    "chroma": ("ChromaDB", "https://www.trychroma.com"),
    "weaviate": ("Weaviate", "https://weaviate.io"),
    "qdrant": ("Qdrant", "https://qdrant.tech"),
    "milvus": ("Milvus", "https://milvus.io"),

    # Deployment / Infra
    "vercel": ("Vercel", "https://vercel.com"),
    "railway": ("Railway", "https://railway.app"),
    "render": ("Render", "https://render.com"),
    "supabase": ("Supabase", "https://supabase.com"),
    "neon": ("Neon", "https://neon.tech"),
    "planetscale": ("PlanetScale", "https://planetscale.com"),
    "aws": ("AWS", "https://aws.amazon.com"),
    "azure": ("Azure", "https://azure.microsoft.com"),
    "gcp": ("Google Cloud", "https://cloud.google.com"),

    # Media AI
    "midjourney": ("Midjourney", "https://www.midjourney.com"),
    "stable diffusion": ("Stable Diffusion", "https://stability.ai"),
    "dall-e": ("DALL-E", "https://openai.com/index/dall-e-3"),
    "sora": ("OpenAI Sora", "https://openai.com/sora"),
    "suno": ("Suno AI", "https://suno.ai"),
    "udio": ("Udio", "https://udio.com"),

    # Code Platforms
    "github": ("GitHub", "https://github.com"),
    "gitlab": ("GitLab", "https://gitlab.com"),
    "bitbucket": ("Bitbucket", "https://bitbucket.org"),
    "npm": ("NPM", "https://www.npmjs.com"),
    "pypi": ("PyPI", "https://pypi.org"),
    "docker": ("Docker", "https://docker.com"),
    "kubernetes": ("Kubernetes", "https://kubernetes.io"),

    # Productivity
    "notion": ("Notion", "https://notion.so"),
    "linear": ("Linear", "https://linear.app"),
    "figma": ("Figma", "https://figma.com"),
    "canva": ("Canva", "https://canva.com"),
    "slack": ("Slack", "https://slack.com"),
    "discord": ("Discord", "https://discord.com"),

    # News/Research
    "techcrunch": ("TechCrunch", "https://techcrunch.com"),
    "producthunt": ("Product Hunt", "https://producthunt.com"),
    "hackernews": ("Hacker News", "https://news.ycombinator.com"),
    "arxiv": ("arXiv", "https://arxiv.org"),

    # Finance
    "ycombinator": ("Y Combinator", "https://ycombinator.com"),
    "sequoia": ("Sequoia", "https://sequoiacap.com"),
    "a16z": ("a16z", "https://a16z.com"),
    "stripe": ("Stripe", "https://stripe.com"),
}

# ── Keyword to AI Tool Mapping ────────────────────────────────
def detect_url(text: str) -> tuple[str, str] | None:
    """
    Detect if text mentions an AI tool and return (name, url).
    Returns None if no AI tool detected.
    """
    text_lower = text.lower()

    # Try exact matches first (longer strings)
    for keyword, (name, url) in sorted(AI_TOOL_URLS.items(), key=lambda x: -len(x[0])):
        if keyword in text_lower:
            return name, url

    # Check for domain patterns
    domain_match = re.search(r'\b([a-z0-9]+)\.(com|io|ai|org|dev|tech|cloud|app|api)\b', text_lower)
    if domain_match:
        domain = domain_match.group(0)
        return domain, f"https://{domain}"

    return None

# ── Take screenshot of URL ────────────────────────────────────
def screenshot_url(url: str, output_path: str,
                   width: int = 1080,
                   height: int = 960,
                   wait_ms: int = 3000,
                   scroll_y: int = 0) -> bool:
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                args=["--no-sandbox", "--disable-dev-shm-usage"]
            )
            page = browser.new_page(
                viewport={"width": width, "height": height}
            )

            # Block heavy resources for faster loading
            page.route("**/*", lambda route: route.abort()
                if route.request.resource_type in ["image", "media", "font"]
                and "logo" not in route.request.url.lower()
                and "icon" not in route.request.url.lower()
                else route.continue_()
            )

            page.goto(url, wait_until="networkidle",
                      timeout=20000)
            page.wait_for_timeout(wait_ms)

            if scroll_y > 0:
                page.evaluate(f"window.scrollTo(0, {scroll_y})")
                page.wait_for_timeout(500)

            page.screenshot(
                path=output_path,
                clip={"x": 0, "y": 0,
                      "width": width, "height": height},
                full_page=False
            )
            browser.close()
            return os.path.getsize(output_path) > 5000
    except Exception as e:
        print(f"    Screenshot error: {e}")
        return False


# ── Capture short video clip from URL (for AI tool demos) ──────
def capture_url_video(url: str, output_path: str,
                      duration: float = 3.0,
                      width: int = 1080,
                      height: int = 1920) -> bool:
    """Capture a short video of a URL (e.g., AI tool interface) using Playwright."""
    import tempfile
    import shutil

    temp_dir = tempfile.mkdtemp(prefix="playwright_capture_")

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                args=["--no-sandbox", "--disable-dev-shm-usage"]
            )
            page = browser.new_page(
                viewport={"width": width, "height": height}
            )

            # Load the page and inject 'Smooth Scroll'
            page.goto(url, wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(2000)
            
            # Smooth scroll script for professional 'Swishy' look
            page.evaluate("""() => {
                let distance = 400;
                let delay = 50;
                let timer = setInterval(() => {
                    window.scrollBy(0, distance);
                    if(window.innerHeight + window.scrollY >= document.body.offsetHeight){
                        clearInterval(timer);
                    }
                }, delay);
            }""")

            # Capture frames at high FPS
            fps = 30
            num_frames = int(duration * fps)
            for i in range(num_frames):
                frame_path = f"{temp_dir}/frame_{i:04d}.png"
                page.screenshot(path=frame_path, clip={"x": 0, "y": 0, "width": width, "height": height})
                page.wait_for_timeout(1000 / fps)

            browser.close()

            # Encode high-quality video
            cmd = [
                "ffmpeg", "-framerate", str(fps), "-i", f"{temp_dir}/frame_%04d.png",
                "-vf", f"scale={width}:{height}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-preset", "ultrafast", "-y", output_path
            ]
            subprocess.run(cmd, capture_output=True)
            return os.path.exists(output_path)

    except Exception as e:
        print(f"    Video capture error: {e}")
        return False
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

# ── Screenshot to video ───────────────────────────────────────
def screenshot_to_video(image_path: str, output_path: str,
                        duration: float,
                        w: int = 1080,
                        h: int = 960) -> bool:
    # Ken Burns slow zoom on screenshot
    cmd = [
        "ffmpeg",
        "-loop", "1",
        "-i", image_path,
        "-t", str(duration),
        "-vf",
        f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,"
        f"crop={w*2}:{h*2},"
        f"zoompan=z='min(zoom+0.0008,1.05)':"
        f"d={int(duration*25)}:"
        f"x='iw/2-(iw/zoom/2)':"
        f"y='ih/2-(ih/zoom/2)':"
        f"s={w}x{h}:fps=25",
        "-c:v", "libx264",
        "-r", "25",
        "-an",
        "-y", output_path
    ]
    r = subprocess.run(cmd, capture_output=True)
    return r.returncode == 0

# ── Main function: get visual for text ────────────────────────
def get_screenshot_visual(text: str, duration: float,
                          output_path: str,
                          width: int = 1080,
                          height: int = 960) -> bool:
    result = detect_url(text)
    if not result:
        return False

    keyword, url = result
    print(f"    Sourcing dynamic video visual: {keyword} → {url}")

    img_path = f"/tmp/screenshots/{keyword}_{hash(text)}.png"

    # FORCE VIDEO CAPTURE for AI tools and websites
    if duration >= 1.5:
        video_path = f"/tmp/screenshots/{keyword}_{hash(text)}.mp4"
        print(f"    Capturing smooth-scroll screen record...")
        if capture_url_video(url, video_path, duration=duration, width=width, height=height):
            print(f"    ✓ Website screen record ready")
            # Copy to output
            subprocess.run(["cp", video_path, output_path])
            return True
        print(f"    Dynamic record failed, trying Ken Burns fallback...")

    # Fall back to screenshot
    if screenshot_url(url, img_path, width, height):
        if screenshot_to_video(img_path, output_path,
                               duration, width, height):
            print(f"    ✓ Screenshot visual ready")
            return True

    return False


def _is_ai_tool(keyword: str) -> bool:
    """Check if keyword refers to an AI/LLM tool that would benefit from video capture."""
    ai_keywords = {
        "llm", "claude", "chatgpt", "gpt", "openai", "gemini",
        "llama", "mistral", "anthropic", "perplexity", "cursor",
        "copilot", "replicate", "huggingface", "groq", "agent",
        "autonomous", "browserbase", "grok", "qwen", "yi ai"
    }
    return keyword.lower() in ai_keywords