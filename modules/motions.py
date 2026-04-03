import os
import subprocess
import tempfile
import shutil
import math
import re
import json
from groq import Groq
from playwright.sync_api import sync_playwright
from config import WIDTH, HEIGHT, FPS, GROQ_API_KEY

client = Groq(api_key=GROQ_API_KEY)

os.makedirs("/tmp/reels_motions", exist_ok=True)

# ── HTML TEMPLATES ── (High-end GFX)
TEMPLATES = {
    "metric_pop": """
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@800&display=swap');
            body { 
                margin: 0; background: transparent; 
                width: 1080px; height: 1920px;
                display: flex; align-items: center; justify-content: center;
                font-family: 'Outfit', sans-serif;
                overflow: hidden;
            }
            .container {
                text-align: center;
                transform: scale(0);
                opacity: 0;
                animation: popIn 0.6s cubic-bezier(0.175, 0.885, 0.32, 1.275) forwards;
            }
            @keyframes popIn {
                to { transform: scale(1); opacity: 1; }
            }
            .value {
                font-size: 180px;
                background: linear-gradient(135deg, #00FFFF, #0088FF);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                text-shadow: 0 10px 40px rgba(0, 255, 255, 0.5);
                margin: 0;
                letter-spacing: -5px;
            }
            .label {
                font-size: 60px;
                color: white;
                text-transform: uppercase;
                letter-spacing: 12px;
                margin-top: -20px;
                opacity: 0.9;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="value">{{VALUE}}</div>
            <div class="label">{{LABEL}}</div>
        </div>
    </body>
    </html>
    """,
    "tech_reveal": """
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@700&display=swap');
            body { 
                margin: 0; background: transparent; 
                width: 1080px; height: 1920px;
                display: flex; align-items: center; justify-content: center;
                font-family: 'Space Grotesk', sans-serif;
                overflow: hidden;
            }
            .card {
                background: rgba(10, 10, 15, 0.95);
                border: 3px solid #00FFFF;
                padding: 70px 100px;
                border-radius: 50px;
                box-shadow: 0 0 70px rgba(0, 255, 255, 0.4);
                animation: techIn 0.8s cubic-bezier(0.23, 1, 0.32, 1) forwards;
            }
            @keyframes techIn {
                from { transform: perspective(1000px) rotateX(20deg) translateY(200px); opacity: 0; }
                to { transform: perspective(1000px) rotateX(5deg) translateY(0); opacity: 1; }
            }
            .text { font-size: 95px; color: white; line-height: 1.1; max-width: 800px; text-shadow: 0 0 20px rgba(255,255,255,0.3); }
            .glow-bar { position: absolute; bottom: 0; left: 0; height: 8px; background: #00FFFF; animation: grow 1.5s linear infinite; }
            @keyframes grow { from { width: 0; } to { width: 100%; } }
        </style>
    </head>
    <body>
        <div class="card">
            <div class="text">{{TEXT}}</div>
            <div class="glow-bar"></div>
        </div>
    </body>
    </html>
    """,
    "app_window": """
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body { 
                margin: 0; background: transparent; 
                width: 1080px; height: 1920px;
                display: flex; align-items: center; justify-content: center;
                font-family: -apple-system, system-ui, sans-serif;
                overflow: hidden;
            }
            .window {
                width: 950px; height: 650px;
                background: #0D0D12;
                border-radius: 30px;
                box-shadow: 0 60px 150px rgba(0, 0, 0, 0.8);
                border: 2px solid #333;
                overflow: hidden;
                animation: appIn 0.8s cubic-bezier(0.19, 1, 0.22, 1) forwards;
            }
            @keyframes appIn {
                from { transform: scale(0.7) rotate(-2deg) translateY(100px); opacity: 0; }
                to { transform: scale(1) rotate(0) translateY(0); opacity: 1; }
            }
            .bar { background: #1A1A22; height: 50px; display: flex; align-items: center; padding-left: 25px; }
            .d { width: 15px; height: 15px; border-radius: 50%; margin-right: 12px; }
            .r { background: #ff5f57; } .y { background: #ffbd2e; } .g { background: #28c840; }
            .body { padding: 50px; color: #FFF; font-family: 'JetBrains Mono', monospace; font-size: 38px; }
            .blue { color: #00FFFF; } .gray { color: #666; }
        </style>
    </head>
    <body>
        <div class="window">
            <div class="bar"><div class="d r"></div><div class="d y"></div><div class="d g"></div></div>
            <div class="body">
                <span class="blue">></span> initializing system...<br><br>
                <span class="blue">></span> loading <span style="color:#FFD60A">{{TITLE}}</span>...<br><br>
                <span class="gray">// status: fully operational</span>
            </div>
        </div>
    </body>
    </html>
    """,
    "ios_notification": """
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body { 
                margin: 0; background: transparent; 
                width: 1080px; height: 1920px;
                display: flex; align-items: center; justify-content: center;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            }
            .notif {
                width: 900px;
                background: rgba(255, 255, 255, 0.15);
                backdrop-filter: blur(40px);
                border-radius: 45px;
                padding: 40px;
                display: flex; align-items: center;
                border: 0.5px solid rgba(255, 255, 255, 0.2);
                box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                animation: notifPop 0.8s cubic-bezier(0.16, 1, 0.3, 1) forwards;
            }
            @keyframes notifPop {
                from { transform: scale(0.8) translateY(-100px); opacity: 0; }
                to { transform: scale(1) translateY(0); opacity: 1; }
            }
            .app-icon {
                width: 120px; height: 120px;
                background: linear-gradient(135deg, #00FFFF, #0088FF);
                border-radius: 28px;
                margin-right: 35px;
                display: flex; align-items: center; justify-content: center;
                font-size: 60px; color: white; font-weight: bold;
            }
            .content { flex: 1; }
            .header { display: flex; justify-content: space-between; margin-bottom: 8px; }
            .app-name { color: #00FFFF; font-weight: 600; font-size: 28px; text-transform: uppercase; letter-spacing: 2px; }
            .time { color: rgba(255,255,255,0.5); font-size: 24px; }
            .title { color: white; font-weight: 700; font-size: 38px; margin-bottom: 6px; }
            .msg { color: rgba(255,255,255,0.8); font-size: 32px; line-height: 1.3; }
        </style>
    </head>
    <body>
        <div class="notif">
            <div class="app-icon">A</div>
            <div class="content">
                <div class="header">
                    <div class="app-name">{{APP}}</div>
                    <div class="time">just now</div>
                </div>
                <div class="title">{{TITLE}}</div>
                <div class="msg">{{MESSAGE}}</div>
            </div>
        </div>
    </body>
    </html>
    """,
    "website_reveal": """
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body { 
                margin: 0; background: transparent; 
                width: 1080px; height: 1920px;
                display: flex; align-items: flex-end; justify-content: center;
                padding-bottom: 100px;
            }
            .browser {
                width: 1000px; height: 1200px;
                background: #F8F9FA;
                border-radius: 40px 40px 0 0;
                box-shadow: 0 -30px 100px rgba(0,0,0,0.4);
                overflow: hidden;
                animation: webReveal 1.2s cubic-bezier(0.16, 1, 0.3, 1) forwards;
            }
            @keyframes webReveal {
                from { transform: translateY(100%) scale(0.9); filter: blur(20px); opacity: 0; }
                to { transform: translateY(0) scale(1); filter: blur(0); opacity: 1; }
            }
            .nav { background: #E9ECEF; height: 80px; display: flex; align-items: center; padding: 0 30px; }
            .url-bar { background: white; flex: 1; height: 44px; border-radius: 22px; margin: 0 30px; display: flex; align-items: center; padding-left: 20px; color: #666; font-size: 24px; }
            .hero { padding: 80px 60px; font-family: 'Outfit', sans-serif; }
            .hero h1 { font-size: 80px; margin: 0; color: #111; }
            .hero p { font-size: 40px; color: #666; margin-top: 30px; }
            .btn { display: inline-block; background: #000; color: white; padding: 25px 60px; border-radius: 50px; font-size: 32px; margin-top: 50px; }
        </style>
    </head>
    <body>
        <div class="browser">
            <div class="nav">
                <div style="display:flex"><div style="width:12px;height:12px;border-radius:50%;background:#ff5f57;margin-right:8px"></div><div style="width:12px;height:12px;border-radius:50%;background:#ffbd2e;margin-right:8px"></div><div style="width:12px;height:12px;border-radius:50%;background:#28c840"></div></div>
                <div class="url-bar">{{URL}}</div>
            </div>
            <div class="hero">
                <h1>{{TITLE}}</h1>
                <p>{{SUBTITLE}}</p>
                <div class="btn">Get Started</div>
            </div>
        </div>
    </body>
    </html>
    """,
    "kinetic_hook": """
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@900&display=swap');
            body { 
                margin: 0; background: #0A0A0F;
                width: 1080px; height: 1920px;
                display: flex; flex-direction: column; align-items: center; justify-content: center;
                font-family: 'Outfit', sans-serif;
                overflow: hidden; color: white;
            }
            .glow {
                position: absolute; width: 800px; height: 800px;
                background: radial-gradient(circle, rgba(0,255,255,0.2) 0%, transparent 70%);
                filter: blur(100px);
            }
            .card {
                z-index: 10;
                text-align: center;
                animation: popIn 0.6s cubic-bezier(0.34, 1.56, 0.64, 1) forwards;
            }
            @keyframes popIn {
                from { transform: scale(0.5); opacity: 0; }
                to { transform: scale(1.1); opacity: 1; }
            }
            h1 {
                font-size: 160px; margin: 0; 
                line-height: 0.9; text-transform: uppercase;
                background: linear-gradient(to bottom, #00FFFF, #0088FF);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                letter-spacing: -5px; text-shadow: 0 40px 60px rgba(0,0,0,0.5);
            }
            .sub {
                font-size: 60px; margin-top: 40px; opacity: 0.8;
                letter-spacing: 2px;
            }
        </style>
    </head>
    <body>
        <div class="glow"></div>
        <div class="card">
            <h1>{{TITLE}}</h1>
            <div class="sub">{{SUB}}</div>
        </div>
    </body>
    </html>
    """,
    "circular_countdown": """
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@800&display=swap');
            body { 
                margin: 0; background: transparent; 
                width: 1080px; height: 1920px;
                display: flex; align-items: center; justify-content: center;
                font-family: 'Outfit', sans-serif;
            }
            .circle-container {
                position: relative;
                width: 600px; height: 600px;
                display: flex; align-items: center; justify-content: center;
            }
            svg { transform: rotate(-90deg); }
            circle {
                fill: none;
                stroke-width: 30;
                stroke-linecap: round;
            }
            .bg { stroke: rgba(255,255,255,0.1); }
            .progress {
                stroke: #00FFFF;
                stroke-dasharray: 1760;
                stroke-dashoffset: 1760;
                animation: circleAnim {{DUR}}s linear forwards;
            }
            @keyframes circleAnim { to { stroke-dashoffset: 0; } }
            .number {
                position: absolute;
                font-size: 200px;
                color: white;
                text-shadow: 0 0 30px rgba(0,255,255,0.5);
                animation: pulse 1s ease-in-out infinite;
            }
            @keyframes pulse { 0%, 100% { transform: scale(1); } 50% { transform: scale(1.05); } }
        </style>
    </head>
    <body>
        <div class="circle-container">
            <svg width="600" height="600">
                <circle class="bg" cx="300" cy="300" r="280"></circle>
                <circle class="progress" cx="300" cy="300" r="280"></circle>
            </svg>
            <div class="number">{{VAL}}</div>
        </div>
    </body>
    </html>
    """,
    "split_header": """
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@900&family=Space+Grotesk:wght@700&display=swap');
            body { 
                margin: 0; background: #0A0A0F;
                width: 1080px; height: 960px;
                display: flex; flex-direction: column; align-items: center; justify-content: center;
                font-family: 'Outfit', sans-serif;
                overflow: hidden;
            }
            .gradient-bg {
                position: absolute; width: 100%; height: 100%;
                background: radial-gradient(circle at 50% 50%, rgba(0, 255, 255, 0.1) 0%, transparent 70%);
                z-index: 1;
            }
            .card {
                z-index: 2;
                background: rgba(255, 255, 255, 0.05);
                backdrop-filter: blur(20px);
                border: 2px solid rgba(0, 255, 255, 0.3);
                padding: 60px; border-radius: 40px;
                box-shadow: 0 30px 60px rgba(0,0,0,0.5);
                animation: cardSlide 0.8s cubic-bezier(0.16, 1, 0.3, 1) forwards;
                text-align: center;
                max-width: 800px;
            }
            @keyframes cardSlide {
                from { transform: translateY(50px) scale(0.9); opacity: 0; }
                to { transform: translateY(0) scale(1); opacity: 1; }
            }
            h1 {
                font-size: 110px; margin: 0; color: #00FFFF;
                text-transform: uppercase; letter-spacing: -2px;
                line-height: 0.9;
            }
            p {
                font-size: 45px; color: white; opacity: 0.8;
                margin-top: 30px; font-family: 'Space Grotesk', sans-serif;
            }
            .sparkle {
                position: absolute; width: 10px; height: 10px;
                background: #00FFFF; border-radius: 50%;
                animation: twinkle 2s infinite;
            }
            @keyframes twinkle { 0%, 100% { opacity: 0; transform: scale(0.5); } 50% { opacity: 1; transform: scale(1.2); } }
        </style>
    </head>
    <body>
        <div class="gradient-bg"></div>
        <div class="card">
            <h1>{{TITLE}}</h1>
            <p>{{BODY}}</p>
        </div>
    </body>
    </html>
    """,
}

def render_motion_graphic(template_name: str, data: dict, output_path: str, duration: float = 3.0) -> bool:
    """Render high-end HTML motion graphics to transparent video."""
    template = TEMPLATES.get(template_name)
    if not template: return False
    
    html_content = template
    for key, val in data.items():
        html_content = html_content.replace(f"{{{{{key}}}}}", str(val))
    
    temp_dir = tempfile.mkdtemp(prefix="motions_")
    fps = 25
    frames = int(duration * fps)
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1080, "height": 1920})
            page.set_content(html_content)
            page.wait_for_timeout(500) # fonts
            
            for i in range(frames):
                frame_path = f"{temp_dir}/f_{i:04d}.png"
                page.screenshot(path=frame_path, omit_background=True)
                # We move the animation forward inside the page if needed, but CSS animations are auto-running
                page.wait_for_timeout(1000 / fps)
                
            browser.close()
            
            # Encode frames
            cmd = [
                "ffmpeg", "-framerate", str(fps), "-i", f"{temp_dir}/f_%04d.png",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-y", output_path
            ]
            subprocess.run(cmd, capture_output=True)
            return os.path.exists(output_path)
            
    except Exception as e:
        print(f"    Motion Error: {e}")
        return False
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

def get_motion_for_context(keyword: str, text: str, duration: float, output: str) -> bool:
    """Uses Groq to choose the best Swishy-style template and data."""
    system_prompt = f"""You are a professional motion designer.
    Choose the best template for this video segment: '{text}'
    
    TEMPLATES:
    - kinetic_hook: Use ONLY for the very beginning (Hook).
      Requires: {{"TITLE": "BOLD WORD", "SUB": "shorter subtext"}}
    - website_reveal: Use for domains (.ai, .com), links, "check out this site", etc.
      Requires: {{"URL": "...", "TITLE": "...", "SUBTITLE": "..."}}
    - ios_notification: Use for alerts, messages, "received", "notify", "update".
      Requires: {{"APP": "...", "TITLE": "...", "MESSAGE": "..."}}
    - metric_pop: Use for money ($), growth (%), users, big numbers.
      Requires: {{"VALUE": "...", "LABEL": "..."}}
    - split_header: Use for HIGH-END explanations, summaries, or split-screen top parts.
      Requires: {{"TITLE": "...", "BODY": "..."}}
    - app_window: Use for general tech, AI models, platforms, code.
      Requires: {{"TITLE": "..."}}
    - tech_reveal: Use for overall concepts, key takeaway text.
      Requires: {{"TEXT": "..."}}
    - circular_countdown: Use ONLY if time/waiting is mentioned.
      Requires: {{"VAL": "...", "DUR": {duration}}}
    
    Respond ONLY with JSON:
    {{"template": "name", "data": {{...}}}}"""
    
    try:
        r = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "system", "content": system_prompt},
                      {"role": "user", "content": f"Text: {text} | Keyword: {keyword}"}],
            response_format={"type": "json_object"}
        )
        res = json.loads(r.choices[0].message.content)
        return render_motion_graphic(res["template"], res["data"], output, duration)
    except Exception as e:
        print(f"    Motion AI error: {e}")
        # Simplistic fallback
        return render_motion_graphic("tech_reveal", {"TEXT": text[:80]}, output, duration)
