import json
import re
from groq import Groq
from config import GROQ_API_KEY

client = Groq(api_key=GROQ_API_KEY)

SYSTEM_PROMPT = """You are a professional video editor AI.
Given a sentence from a video script, decide the best scene type.

SCENE TYPES:
- full_face: hook (first sentence), CTA (last sentence),
  personal I/me/my/we statements, emotional moments,
  direct address to viewer, exciting announcements
- split: explanations with context, here is how it works,
  teaching moments, comparisons, the reason is,
  ANY sentence that benefits from showing BOTH face AND visuals
- full_broll: pure action descriptions, just download,
  plug it in, step descriptions, general statements
- stat_card: ANY numbers, percentages, money amounts,
  user counts, growth metrics, rankings
- motion_graphic: Use this for HIGH IMPACT visuals.
  - USE THIS FOR WEBSITES (website_reveal)
  - USE THIS FOR METRICS (metric_pop)
  - USE THIS FOR SYSTEM/TECH (app_window)
  - Use this for middle segments to avoid boring B-roll
- tweet: direct quotes X said, according to,
  announcements, viral statements
- rapid_cuts: fast-paced energy, punchy statements,
  words like 'every', 'all', 'nobody', intense emotions
- slow_motion: dramatic moments, impactful statements,
  words like 'imagine', 'what if', '那一刻'
- glitch_effect: tech-heavy content, digital concepts,
  words like 'bug', 'crash', 'error', 'AI', 'code'
- motion_graphic: Use this for HIGH IMPACT visuals.
  - Numbers, growth, revenue (metric_pop)
  - System status, code, platforms (app_window)
  - Key concepts, tech reveals (tech_reveal)
  - Use this for middle segments to avoid boring B-roll
- film_burn: emotional peaks, nostalgic content,
  words like 'memory', 'remember', 'back in the day'
- light_leak: transitioning between topics, soft moments
- zoom_blur: action shots, motion descriptions
- match_cut: parallel ideas, comparing two things

RULES:
- First sentence always full_face (hook)
- Last sentence always full_face (CTA)
- Numbers/stats always stat_card
- Quotes always tweet
- Use split for at least 30 percent of middle sentences
- rapid_cuts for energetic punchy content
- slow_motion for dramatic/imaginative content
- Match cut for parallel comparisons

For split, full_broll, and zoom_blur always suggest a broll_keyword
that describes a cinematic visual for that sentence.
Make keywords descriptive and visual like:
programmer typing dark room multiple screens
businessman walking city street cinematic
robot arm factory automation

For motion_graphic:
{"scene":"motion_graphic","overlay":"none","broll_keyword":"growth","reason":"impactful numbers mentioned"}

Respond ONLY with valid JSON no markdown no explanation:
{"scene":"split","overlay":"none","broll_keyword":"programmer laptop dark room","reason":"explanation needs context"}

For stat_card:
{"scene":"stat_card","overlay":"stat","stat_value":"134M","stat_label":"AI users worldwide","broll_keyword":"technology growth city","reason":"number mentioned"}

For tweet:
{"scene":"tweet","overlay":"tweet","tweet_author":"Sam Altman","tweet_handle":"sama","tweet_text":"AI will change everything","broll_keyword":"artificial intelligence futuristic","reason":"quote detected"}

For rapid_cuts:
{"scene":"rapid_cuts","overlay":"none","broll_keyword":"dynamic motion energy","reason":"fast paced punchy content"}

For slow_motion:
{"scene":"slow_motion","overlay":"none","broll_keyword":"dramatic cinematic moment","reason":"dramatic imaginative content"}"""


def analyze_emotion(text: str) -> str:
    """
    Analyze emotional tone of text.
    Returns: excited, calm, urgent, dramatic, informative, humorous
    """
    text_lower = text.lower()

    # Excited indicators
    excited_words = {"wow", "amazing", "incredible", "unbelievable", "insane", "crazy", "literally", "obsessed", "epic", "fire", "slaps", "goes hard"}
    if any(w in text_lower for w in excited_words):
        return "excited"

    # Urgent indicators
    urgent_words = {"urgent", "immediately", "right now", "dont wait", "limited", "deadline", "hurry"}
    if any(w in text_lower for w in urgent_words):
        return "urgent"

    # Dramatic indicators
    dramatic_words = {"imagine", "what if", "那一刻", "picture this", "vision", "dream", "destiny", "fate", "moment of truth"}
    if any(w in text_lower for w in dramatic_words):
        return "dramatic"

    # Humorous indicators
    humor_words = {"lol", "lmao", "joke", "funny", "hilarious", "rofl", "cant stop"}
    if any(w in text_lower for w in humor_words):
        return "humorous"

    # Calm/informative (default)
    return "informative"


def analyze_pacing(text: str, duration: float) -> str:
    """
    Analyze speaking pace from text and duration.
    Returns: slow, normal, fast
    """
    words = len(text.split())
    if duration <= 0:
        return "normal"

    wpm = words / duration * 60  # Convert to per-minute rate

    if wpm < 100:
        return "slow"
    elif wpm > 180:
        return "fast"
    else:
        return "normal"


def decide(text: str, index: int, total: int,
           emotion: str = "informative",
           pacing: str = "normal") -> dict:
    """
    Enhanced decision with emotion and pacing awareness.
    """
    text_lower = text.lower()
    numbers = re.findall(r'\d+[MBK%]?', text)

    # Check for websites/links
    # Hard rules — Kinetic Hook Opening
    if index == 0:
        return {
            "scene":         "motion_graphic",
            "overlay":       "none",
            "broll_keyword": "hook highlight",
            "reason":        "high-energy kinetic hook",
            "emotion":       emotion,
            "pacing":        pacing,
        }
    if index == total - 1:
        return {
            "scene":         "full_face",
            "overlay":       "none",
            "broll_keyword": "",
            "reason":        "cta always full face",
            "emotion":       emotion,
            "pacing":        pacing,
        }

    # Check for websites/links
    if any(w in text_lower for w in ["website", "site", "link", "url", "portal", "platform", "check out"]):
        return {
            "scene":         "motion_graphic",
            "overlay":       "none",
            "broll_keyword": "website",
            "reason":        "website mention needs highlight",
            "emotion":       emotion,
            "pacing":        pacing,
        }

    # Check for numbers
    if numbers and any(
        w in text_lower
        for w in ["million","billion","percent","%",
                  "users","raised","funding","revenue","growth","scale"]
    ):
        return {
            "scene":         "motion_graphic",
            "overlay":       "none",
            "broll_keyword": "growth",
            "reason":        "stat needs high-end motion graphic",
            "emotion":       emotion,
            "pacing":        pacing,
        }

    # Check for quotes
    if any(w in text.lower()
           for w in ["said","says","according","quoted",
                     "tweeted","posted","announced"]):
        return {
            "scene":         "tweet",
            "overlay":       "tweet",
            "tweet_author":  "Tech News",
            "tweet_handle":  "technews",
            "tweet_text":    text,
            "broll_keyword": "technology innovation",
            "reason":        "quote detected",
            "emotion":       emotion,
            "pacing":        pacing,
        }

    # Emotion-based scene selection
    text_lower = text.lower()

    # Excited → rapid cuts
    if emotion == "excited" or pacing == "fast":
        # Check if it's not already matched by other rules
        if " " not in text or len(text.split()) < 15:
            return {
                "scene":         "rapid_cuts",
                "overlay":       "none",
                "broll_keyword": _extract_broll_keyword(text),
                "reason":        f"energetic content: {emotion}/{pacing}",
                "emotion":       emotion,
                "pacing":        pacing,
            }

    # Technical / Feature mention -> SPLIT (Face + Visual)
    feature_words = {"include", "features", "models", "versions", "list", "available", "access", "tools"}
    if any(w in text_lower for w in feature_words):
        return {
            "scene":         "split",
            "overlay":       "none",
            "broll_keyword": _extract_broll_keyword(text),
            "reason":        "feature explanation in split",
            "emotion":       emotion,
            "pacing":        pacing,
        }

    # Urgent → glitch or rapid cuts
    if emotion == "urgent":
        return {
            "scene":         "glitch_effect",
            "overlay":       "none",
            "broll_keyword": _extract_broll_keyword(text),
            "reason":        f"urgent tech content: {emotion}",
            "emotion":       emotion,
            "pacing":        pacing,
        }

    # Tech-heavy → glitch effect
    tech_words = {"bug", "crash", "error", "code", "ai", "api", "pixel", "digital", "cyber", "hack"}
    if any(w in text_lower for w in tech_words):
        return {
            "scene":         "glitch_effect",
            "overlay":       "none",
            "broll_keyword": _extract_broll_keyword(text),
            "reason":        "tech heavy content",
            "emotion":       emotion,
            "pacing":        pacing,
        }

    # Ask Groq for smart decision
    try:
        # Enhance prompt with emotion/pacing context
        enhanced_prompt = SYSTEM_PROMPT + f"\n\nContext: emotion={emotion}, pacing={pacing}"
        r = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": enhanced_prompt},
                {"role": "user",
                 "content": f"Video sentence {index+1} of {total}: {text}"}
            ],
            max_tokens=200,
            temperature=0.3
        )
        raw = r.choices[0].message.content.strip()
        raw = raw.replace("```json","").replace("```","").strip()
        result = json.loads(raw)

        # Ensure broll_keyword exists
        if "broll_keyword" not in result:
            result["broll_keyword"] = _extract_broll_keyword(text)

        result["emotion"] = emotion
        result["pacing"] = pacing

        return result

    except Exception as e:
        print(f"    Groq error: {e}")

        # Smart fallback based on keywords
        words = set(text_lower.split())

        personal    = {"i","me","my","we","our","you","your"}
        technical   = {"code","coding","download","install",
                       "deploy","run","build","create","use",
                       "plug","copy","scale","launch"}
        explanation = {"because","reason","how","why","what",
                       "works","means","actually","basically"}

        if words & personal:
            scene = "full_face"
        elif words & explanation:
            scene = "split"
        elif words & technical:
            scene = "full_broll"
        else:
            scene = "split" if index % 2 == 0 else "full_broll"

        return {
            "scene":         scene,
            "overlay":       "none",
            "broll_keyword": _extract_broll_keyword(text),
            "reason":        "fallback rule",
            "emotion":       emotion,
            "pacing":        pacing,
        }


def _extract_broll_keyword(text: str) -> str:
    """
    Extract a descriptive, search-ready B-roll keyword from text.
    Maps to ACTUAL search terms for Pexels/Pixabay that will return viral videos.

    Returns a keyword phrase that matches stock video search behavior.
    """
    text_lower = text.lower()

    # ── Step 1: Check for specific AI tools (these get screenshot) ──
    ai_tools = {
        "claude": "claude ai",
        "chatgpt": "chatgpt openai",
        "gpt": "ai chatbot",
        "openai": "openai office",
        "gemini": "google gemini ai",
        "llama": "meta ai",
        "mistral": "ai startup",
        "perplexity": "perplexity ai",
        "cursor": "cursor code editor",
        "copilot": "github copilot",
        "replicate": "ai model",
        "huggingface": "huggingface",
        "groq": "groq console",
        "langchain": "ai development",
        "autogen": "ai agent",
        "crewai": "ai team",
        "dify": "ai workflow",
    }

    for tool, search_term in ai_tools.items():
        if tool in text_lower:
            return search_term

    # ── Step 2: Semantic mapping to VIRAL search terms ──
    # These map to searches that return engaging, viral videos
    semantic_map = {
        # Tech/Coding - use SEARCH-FRIENDLY terms
        "code": "programmer typing code",
        "coding": "developer coding dark",
        "programming": "software developer work",
        "developer": "developer working laptop",
        "software": "software engineer",
        "python": "python code screen",
        "javascript": "code editor dark",
        "github": "github code repository",
        "terminal": "terminal command line",
        "deploy": "server deployment cloud",
        "server": "data center server",
        "cloud": "cloud computing",
        "api": "technology api",
        "website": "website development",
        "app": "mobile app development",

        # AI/ML - viral visual terms
        "ai": "artificial intelligence",
        "llm": "neural network ai",
        "machine learning": "machine learning data",
        "neural": "neural network visualization",
        "deep learning": "deep learning artificial intelligence",
        "robot": "robot ai technology",
        "automation": "automation robot",
        "chatbot": "ai chatbot interface",
        "gpt": "openai chatgpt",
        "model": "ai model brain",
        "data": "data science analytics",
        "training": "computer training",
        "gpu": "computer hardware technology",

        # Business - engaging visuals
        "money": "money business success",
        "million": "wealth success business",
        "billion": "business growth money",
        "startup": "startup team office",
        "founder": "entrepreneur business",
        "revenue": "business growth chart",
        "profit": "business success money",
        "growth": "business growth success",
        "sales": "sales business meeting",
        "ceo": "business leader office",
        "investor": "business investment meeting",

        # Action/Energy - dynamic visuals
        "build": "creative process building",
        "create": "creative design process",
        "launch": "rocket launch energy",
        "start": "startup journey beginning",
        "learn": "learning education student",
        "earn": "money success achievement",
        "win": "winner success celebration",
        "scale": "business scaling growth",
        "download": "download technology",
        "install": "technology setup",
        "fast": "speed motion fast",
        "free": "freedom open space",

        # Lifestyle/Work - relatable
        "work": "person working laptop",
        "coffee": "coffee work desk",
        "laptop": "laptop workspace",
        "office": "modern office work",
        "team": "team collaboration office",
        "remote": "remote work home",

        # Tech concepts - visual
        "cybersecurity": "cybersecurity technology",
        "blockchain": "blockchain technology",
        "crypto": "digital money technology",
        "5g": "technology network",
        "iot": "smart technology future",
        "ar": "augmented reality future",
        "vr": "virtual reality technology",
        "metaverse": "future technology sci-fi",

        # Abstract/Impact - cinematic
        "future": "future technology cinematic",
        "success": "success achievement",
        "idea": "creative idea lightbulb",
        "innovation": "innovation technology",
        "breakthrough": "breakthrough discovery",
        "power": "power energy technology",
        "smart": "smart technology future",
    }

    # Find matching semantic terms
    words = re.findall(r'\b\w+\b', text_lower)
    matched_terms = []

    for word in words:
        word_clean = word.strip(".,!?\"'")
        if word_clean in semantic_map:
            matched_terms.append(semantic_map[word_clean])

    # Return first meaningful match
    if matched_terms:
        # Prefer tech/ai terms over generic
        for term in matched_terms:
            if any(t in term for t in ["ai", "robot", "code", "developer", "data", "tech"]):
                return term
        return matched_terms[0]

    # ── Step 3: Fallback - extract key content words ──
    stopwords = {
        "the","a","an","is","are","was","were","be","been","being",
        "have","has","had","do","does","did","will","would","could",
        "should","may","might","must","shall","can","need","dare",
        "to","of","in","for","on","with","at","by","from","as",
        "into","through","during","before","after","above","below",
        "between","under","again","further","then","once","here",
        "there","when","where","why","how","all","each","few",
        "more","most","other","some","such","no","nor","not","only",
        "own","same","so","than","too","very","just","and","but",
        "if","or","because","until","while","about","against",
        "this","that","these","those","it","its","they","them",
        "their","what","which","who","whom","you","your","i","me",
        "my","we","our","us","im","youre","dont","cant","wont",
        "ive","weve","theyve","thats","whats","heres","theres",
        "like","really","actually","basically","simply","just",
        "now","get","got","make","made","want","know","think",
        "see","look","use","using","used","here","there","im",
        "its","were","theyre","thats","whats","hes","shes",
    }

    content_words = [
        w for w in words
        if len(w) > 3 and w not in stopwords
    ]

    if content_words:
        # Build a search-friendly phrase
        phrase = " ".join(content_words[:3])
        return phrase + " viral"  # Add "viral" for better stock results

    return "technology innovation"


def direct(segments: list, template: dict = None,
           beats: list = None) -> list:
    """
    Enhanced director with emotion and pacing analysis.
    """
    total     = len(segments)
    decisions = []

    print("\n  AI Director (Groq) decisions:")
    for i, seg in enumerate(segments):
        text = seg["text"]
        duration = seg.get("duration", 2.0)

        # Analyze emotion and pacing
        emotion = analyze_emotion(text)
        pacing = analyze_pacing(text, duration)

        print(f"\n  [{i+1}/{total}] '{text[:45]}'")
        print(f"    emotion={emotion}, pacing={pacing}")

        decision            = decide(text, i, total, emotion, pacing)
        decision["segment"] = seg
        decisions.append(decision)
        print(f"    → {decision['scene']} | {decision.get('reason','')}")
        if decision.get("broll_keyword"):
            print(f"    keyword: {decision['broll_keyword']}")

    return decisions
