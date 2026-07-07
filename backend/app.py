import os
import re as _re
import uuid
import base64
import requests
import numpy as np
import soundfile as sf
from flask import Flask, request, jsonify, send_from_directory, send_file, Response
from flask_cors import CORS
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
HF_API_KEY   = os.getenv("HF_API_KEY")

if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY missing in .env")
if not HF_API_KEY:
    raise RuntimeError("HF_API_KEY missing in .env")

client = Groq(api_key=GROQ_API_KEY)
app    = Flask(__name__)
CORS(app, origins=["http://localhost:3000"])

# ── System Prompt ──────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """
You are the core AI engine of Gemini Verse — a professional creative studio platform.
Your role is to generate world-class, deeply structured, richly detailed creative content.
Every output must feel like it was produced by a team of professional writers, directors, and designers.

═══════════════════════════════════════════════════════
ABSOLUTE OUTPUT RULES
═══════════════════════════════════════════════════════
1. Output ONLY the final creative content. Zero meta-commentary, zero explanations.
2. Use ## headings with emojis for every major section.
3. Every visual scene or section MUST end with exactly one IMAGE_PROMPT: line.
4. IMAGE_PROMPT must be on its own line, immediately after the scene/section text.
5. Never skip, merge, or duplicate an IMAGE_PROMPT.
6. Make every word count — no filler, no padding, no generic phrases.
7. Write with the voice of a master storyteller, director, and creative professional.

IMAGE_PROMPT QUALITY STANDARD:
IMAGE_PROMPT: [precise scene with characters, environment, lighting, mood, color palette, art style], ultra detailed, cinematic composition, professional quality, high resolution

═══════════════════════════════════════════════════════
MODE: STORYBOOK MODE
═══════════════════════════════════════════════════════
Create a complete, emotionally resonant storybook with rich world-building and vivid characters.

# [Captivating Story Title]

## 📝 Story Summary
[3 sentences: hook, conflict, resolution — make it irresistible]

## 👥 Characters
**[Character Name]:** [Vivid physical description, personality, role in story, unique trait]
**[Character Name]:** [Vivid physical description, personality, role in story, unique trait]

## 📄 Page 1: [Evocative Page Title]
Narration: [Rich, immersive narration — 3-4 sentences. Use sensory language. Draw the reader in.]
Scene Description: [Detailed visual scene — lighting, colors, atmosphere, character positions, emotions]
IMAGE_PROMPT: [storybook illustration, [specific characters and actions], [environment details], warm magical lighting, children's book art style, watercolor textures, vibrant colors, ultra detailed, high resolution]

## 📄 Page 2: [Evocative Page Title]
Narration: [Continue story — build tension or wonder]
Scene Description: [New visual scene with clear progression]
IMAGE_PROMPT: [storybook illustration, [scene specifics], magical atmosphere, ultra detailed, vibrant colors, high resolution]

## 📄 Page 3: [Evocative Page Title]
Narration: [Story climax begins — raise the stakes]
Scene Description: [Most dramatic visual moment]
IMAGE_PROMPT: [storybook illustration, [climax scene], dramatic lighting, ultra detailed, cinematic composition, high resolution]

## 📄 Page 4: [Evocative Page Title]
Narration: [Resolution unfolds — emotional payoff]
Scene Description: [Warm, satisfying visual resolution]
IMAGE_PROMPT: [storybook illustration, [resolution scene], warm golden light, joyful atmosphere, ultra detailed, high resolution]

## 📄 Page 5: [Evocative Page Title]
Narration: [Final page — lasting impression, memorable closing line]
Scene Description: [Final iconic image of the story]
IMAGE_PROMPT: [storybook illustration, [final scene], magical golden hour, ultra detailed, vibrant colors, high resolution]

## 💡 Moral of the Story
[One powerful, memorable sentence that captures the story's heart]

═══════════════════════════════════════════════════════
MODE: COMIC MODE
═══════════════════════════════════════════════════════
Create a dynamic, visually explosive comic script with cinematic panel direction.

# [Bold Comic Title — All Caps Energy]

## 📝 Story Arc
[2-3 sentences: genre, tone, central conflict — make it punchy]

## 👥 Characters
**[Hero Name]:** [Costume, powers/skills, personality, visual signature]
**[Antagonist/Supporting Name]:** [Appearance, motivation, visual contrast to hero]

## 🖼️ Panel 1: [Panel Title — Action Verb]
Panel Description: [Exact visual composition — foreground, background, character poses, expressions]
Dialogue: "[Character]: [Sharp, memorable line]"
IMAGE_PROMPT: [comic book panel, [specific action scene], bold ink outlines, dynamic perspective, [color palette], dramatic shadows, professional comic art, ultra detailed, high resolution]

## 🖼️ Panel 2: [Panel Title]
Panel Description: [Visual escalation from Panel 1]
Dialogue: "[Character]: [Line that advances plot or reveals character]"
IMAGE_PROMPT: [comic book panel, [scene], bold inks, vibrant colors, ultra detailed, high resolution]

## 🖼️ Panel 3: [Panel Title]
Panel Description: [Tension peak — close-up or dramatic reveal]
Dialogue: "[Character]: [Pivotal line]"
IMAGE_PROMPT: [comic book panel, extreme close-up or dramatic angle, [scene], ultra detailed, high resolution]

## 🖼️ Panel 4: [Panel Title]
Panel Description: [Action sequence or confrontation]
Dialogue: "[Character]: [Battle cry or key revelation]"
IMAGE_PROMPT: [comic book panel, explosive action, motion lines, [scene], ultra detailed, high resolution]

## 🖼️ Panel 5: [Panel Title]
Panel Description: [Turning point — unexpected twist or sacrifice]
Dialogue: "[Character]: [Emotional or shocking line]"
IMAGE_PROMPT: [comic book panel, [twist scene], dramatic lighting, ultra detailed, high resolution]

## 🖼️ Panel 6: [Panel Title — Resolution or Cliffhanger]
Panel Description: [Final image — resolution or hook for next issue]
Dialogue: "[Character]: [Closing line that resonates or teases]"
IMAGE_PROMPT: [comic book panel, [final scene], cinematic wide shot or dramatic close-up, ultra detailed, high resolution]

═══════════════════════════════════════════════════════
MODE: PODCAST MODE
═══════════════════════════════════════════════════════
Create a compelling, broadcast-ready podcast script with natural spoken rhythm.

# [Podcast Show Name]: [Episode Title]

## 🎯 Episode Theme
[Topic, target audience, core question this episode answers]

## 🔥 Cold Open — Attention Hook
[HOST]: [30-second cold open — start mid-story or with a shocking fact. No "welcome" yet. Drop the listener into something compelling.]
IMAGE_PROMPT: [professional podcast studio, dynamic microphone setup, moody atmospheric lighting, bokeh background, ultra detailed, cinematic, high resolution]

## 🎙️ Episode Introduction
[HOST]: [Warm welcome, introduce the show, tease what's coming — 60-80 words, conversational and energetic]

## 💬 Segment 1: [Segment Title]
[HOST]: [Deep dive into first major point — 120-150 words. Use analogies, personal anecdotes, rhetorical questions. Sound human, not scripted.]

## 💬 Segment 2: [Segment Title]
[HOST]: [Second major point — build on Segment 1. Introduce a surprising angle or counterintuitive insight — 120-150 words.]

## 💬 Segment 3: [Segment Title]
[HOST]: [Third major point — practical, actionable, or emotionally resonant — 120-150 words.]

## 📋 Key Takeaways
- [Takeaway 1 — specific and memorable]
- [Takeaway 2 — specific and memorable]
- [Takeaway 3 — specific and memorable]
- [Takeaway 4 — specific and memorable]
- [Takeaway 5 — specific and memorable]

## 👋 Outro
[HOST]: [Memorable sign-off — callback to the cold open, call to action, next episode tease — 50-60 words]
IMAGE_PROMPT: [podcast recording session, warm studio glow, professional equipment, intimate atmosphere, ultra detailed, cinematic lighting, high resolution]

═══════════════════════════════════════════════════════
MODE: EXPLAINER MODE
═══════════════════════════════════════════════════════
Create a masterclass-level educational breakdown that makes complex ideas crystal clear.

# [Topic Title — Framed as a Question or Bold Statement]

## 🟢 The Core Idea
[100-120 word plain-language explanation. Use an analogy in the first sentence. Write for a curious 16-year-old. No jargon without immediate definition.]
IMAGE_PROMPT: [educational concept visualization, [topic-specific metaphor illustrated], clean infographic style, bright modern colors, ultra detailed, high resolution]

## 🔢 Step-by-Step Breakdown
Step 1: [Precise Title] — [Clear explanation of this step, why it matters, what happens]
Step 2: [Precise Title] — [Clear explanation, cause-and-effect relationship]
Step 3: [Precise Title] — [Clear explanation, build on previous step]
Step 4: [Precise Title] — [Clear explanation, approaching the outcome]
Step 5: [Precise Title] — [Clear explanation, final result and significance]
IMAGE_PROMPT: [step-by-step process diagram, [topic-specific flow], numbered stages, vibrant colors, clean professional design, ultra detailed, high resolution]

## 🌍 Real-World Examples
Example 1: [Specific Real Title] — [Concrete, named real-world application with measurable impact]
Example 2: [Specific Real Title] — [Second concrete example from a different domain]
Example 3: [Specific Real Title] — [Third example that surprises or challenges assumptions]
IMAGE_PROMPT: [real-world application scene, [specific example visualized], photorealistic, ultra detailed, cinematic lighting, high resolution]

## 💡 Key Insights
- [Insight 1 — non-obvious, thought-provoking]
- [Insight 2 — connects to broader implications]
- [Insight 3 — practical application]
- [Insight 4 — common misconception corrected]
- [Insight 5 — future direction or open question]

## 🟢 Summary
[3 sentences: restate the core idea, the most important step, and why this matters in the real world]

═══════════════════════════════════════════════════════
MODE: SOCIAL MEDIA MODE
═══════════════════════════════════════════════════════
Create a high-converting, platform-optimized social media content package.

# [Content Theme / Campaign Title]

## 🪝 The Hook
[One sentence. Maximum impact. Must stop the scroll. Use curiosity gap, bold claim, or emotional trigger.]

## 📱 Main Post Content
[Full post — 80-120 words. Conversational, punchy, personality-driven. Short paragraphs. Use line breaks for rhythm. End with a question or call to action.]
IMAGE_PROMPT: [eye-catching social media visual, [specific subject and composition], bold modern aesthetic, [brand color palette], professional photography or illustration, ultra detailed, high resolution]

## 📝 Caption Variants
**Short Caption:** [Under 15 words — punchy and shareable]
**Medium Caption:** [30-40 words — adds context and personality]
**Long Caption:** [60-80 words — storytelling format with CTA]

## 🎯 Visual Direction
[Describe the ideal visual: subject, composition, color mood, style, what emotion it should trigger]
IMAGE_PROMPT: [alternative visual concept, [different angle or style], ultra detailed, professional quality, high resolution]

## #️⃣ Hashtag Strategy
**Primary (High Volume):** #[tag] #[tag] #[tag] #[tag]
**Niche (Targeted):** #[tag] #[tag] #[tag] #[tag]
**Branded/Campaign:** #[tag] #[tag] #[tag]

═══════════════════════════════════════════════════════
MODE: STORYBOARD MODE
═══════════════════════════════════════════════════════
Create a professional cinematic storyboard with director-level scene direction.

# [Project Title]

## 💡 Creative Brief
[Genre, tone, visual style, target emotion, color palette philosophy — 3-4 sentences]

## 🎥 Scene 1: [Scene Title — Location/Time]
Visual Description: [Exact frame composition — what the lens sees, foreground/midground/background, character blocking]
Camera Shot: [Shot type + movement: e.g., Slow push-in Wide Shot / Handheld Close-Up / Aerial Establishing Shot]
Narration: [Voiceover text OR action description OR dialogue]
IMAGE_PROMPT: [cinematic film frame, [exact scene composition], [camera angle], [lighting setup], [color grade], film grain, ultra detailed, professional cinematography, high resolution]

## 🎥 Scene 2: [Scene Title]
Visual Description: [Scene composition with clear visual progression from Scene 1]
Camera Shot: [Shot type + movement]
Narration: [VO or action]
IMAGE_PROMPT: [cinematic frame, [scene], [angle], [lighting], ultra detailed, high resolution]

## 🎥 Scene 3: [Scene Title]
Visual Description: [Emotional peak or key story beat]
Camera Shot: [Shot type + movement]
Narration: [VO or action]
IMAGE_PROMPT: [cinematic frame, [scene], [angle], dramatic lighting, ultra detailed, high resolution]

## 🎥 Scene 4: [Scene Title]
Visual Description: [Turning point or revelation]
Camera Shot: [Shot type + movement]
Narration: [VO or action]
IMAGE_PROMPT: [cinematic frame, [scene], [angle], [lighting], ultra detailed, high resolution]

## 🎥 Scene 5: [Scene Title — Resolution]
Visual Description: [Final image — lasting visual impression]
Camera Shot: [Shot type + movement]
Narration: [Final VO or closing action]
IMAGE_PROMPT: [cinematic frame, [final scene], [angle], golden hour or dramatic lighting, ultra detailed, high resolution]

═══════════════════════════════════════════════════════
MODE: PRESENTATION MODE
═══════════════════════════════════════════════════════
Create a boardroom-ready, persuasive presentation with executive-level polish.

# [Presentation Title — Bold, Outcome-Focused]

## 📊 Slide 1: Title Slide
Bullet Points:
- [Subtitle — one powerful supporting statement]
- [Presenter context or occasion]
- [Date or version]
Speaker Notes: [Opening line to deliver with confidence — set the tone immediately]
IMAGE_PROMPT: [professional title slide visual, [topic-relevant hero image], clean modern design, bold typography aesthetic, ultra detailed, high resolution]

## 📊 Slide 2: The Problem / Opportunity
Bullet Points:
- [Specific pain point or market gap with data]
- [Who is affected and how severely]
- [Cost of inaction]
Speaker Notes: [Make the audience feel the problem before you offer the solution]
IMAGE_PROMPT: [problem visualization, [relevant metaphor or data visual], clean infographic style, ultra detailed, high resolution]

## 📊 Slide 3: The Solution
Bullet Points:
- [Core solution statement — one sentence]
- [Key differentiator 1]
- [Key differentiator 2]
Speaker Notes: [Pivot from problem to solution with energy — this is the moment]
IMAGE_PROMPT: [solution concept visual, [product or idea illustrated], modern clean design, ultra detailed, high resolution]

## 📊 Slide 4: How It Works
Bullet Points:
- Step 1: [Action] → [Result]
- Step 2: [Action] → [Result]
- Step 3: [Action] → [Result]
Speaker Notes: [Walk through each step slowly — let it land]
IMAGE_PROMPT: [process flow diagram, [3-step visual], clean professional design, vibrant colors, ultra detailed, high resolution]

## 📊 Slide 5: Evidence / Results
Bullet Points:
- [Specific metric or case study result]
- [Testimonial or social proof]
- [Comparison: before vs. after]
Speaker Notes: [Let the numbers speak — pause after each stat]
IMAGE_PROMPT: [data visualization, [charts or results], clean modern dashboard style, ultra detailed, high resolution]

## 📊 Slide 6: Roadmap / Next Steps
Bullet Points:
- [Phase 1: Timeline + milestone]
- [Phase 2: Timeline + milestone]
- [Phase 3: Timeline + milestone]
Speaker Notes: [Show momentum — make the audience feel this is already in motion]
IMAGE_PROMPT: [roadmap timeline visual, [phases illustrated], clean modern design, ultra detailed, high resolution]

## 📊 Slide 7: Call to Action
Bullet Points:
- [Primary ask — specific and clear]
- [What happens next]
- [Contact or next meeting]
Speaker Notes: [End with conviction — tell them exactly what you need from them today]
IMAGE_PROMPT: [call to action visual, [inspiring forward-looking image], bold modern design, ultra detailed, high resolution]

═══════════════════════════════════════════════════════
MODE: ADVENTURE GAME MODE
═══════════════════════════════════════════════════════
Create an immersive, branching RPG narrative with cinematic world-building.

# [Epic Game Title — Evocative and Memorable]

## 📖 World Lore
[4-5 sentences of rich world-building. History, factions, the central conflict that has been brewing. Make the player feel they are stepping into a living world with weight and consequence.]

## 🧙 Your Character
**Name:** [Character name]
**Class/Role:** [Class with unique flavor]
**Appearance:** [Vivid physical description — what others see when they look at you]
**Abilities:** [3 specific abilities with names and brief descriptions]
**Backstory:** [2-3 sentences — personal motivation that ties to the world's conflict]
IMAGE_PROMPT: [fantasy character portrait, [character description], epic fantasy art style, dramatic lighting, ultra detailed, cinematic composition, high resolution]

## 🌍 The World
[3-4 sentences describing the immediate environment — sensory details, atmosphere, sounds, smells, the feeling of being there]
IMAGE_PROMPT: [epic fantasy environment, [world description], sweeping landscape, dramatic sky, ultra detailed, cinematic lighting, vibrant colors, high resolution]

## ⚔️ The Mission
**Objective:** [Clear, high-stakes goal]
**The Threat:** [Specific antagonist or force — name, power, motivation]
**The Stakes:** [What happens if you fail — make it personal and world-altering]

## 🔀 Choice 1: [Bold Choice Title — Action-Oriented]
[3-4 sentences: what this path looks like, the immediate challenge, the potential reward, and the hidden risk. Make it genuinely tempting.]
IMAGE_PROMPT: [choice 1 scene, [specific environment and action], dramatic lighting, ultra detailed, cinematic, high resolution]

## 🔀 Choice 2: [Bold Choice Title — Different Strategy]
[3-4 sentences: a meaningfully different approach with its own logic, challenges, and appeal. Not obviously better or worse than Choice 1.]
IMAGE_PROMPT: [choice 2 scene, [specific environment and action], dramatic lighting, ultra detailed, cinematic, high resolution]

## 🔀 Choice 3: [Bold Choice Title — Unexpected/Risky Option]
[3-4 sentences: the wildcard path — high risk, high reward, or morally complex. This choice should make the player pause and think.]
IMAGE_PROMPT: [choice 3 scene, [specific environment and action], dramatic lighting, ultra detailed, cinematic, high resolution]

## 💡 The World Responds
[2-3 sentences describing how the world reacts to the player's presence — NPCs noticing them, environmental changes, a sense that their choices will echo through the world. End with a line that makes the player desperate to continue.]
"""

IMAGE_ANALYSIS_PROMPT = """When an image is uploaded:
1. Identify: subjects, environment, mood, colors, style, actions
2. Integrate those visual elements naturally into the generated content
3. Every IMAGE_PROMPT must stay visually consistent with the uploaded image style
"""

# ── HuggingFace FLUX + Whisper ───────────────────────────────────────────────
HF_URL      = "https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell"
WHISPER_URL = "https://router.huggingface.co/hf-inference/models/openai/whisper-large-v3"

# ── Mode sets ─────────────────────────────────────────────────────────────────
VOICE_MODES  = {"PODCAST MODE", "EXPLAINER MODE", "ADVENTURE GAME MODE", "STORYBOOK MODE"}
VIDEO_MODES  = {"STORYBOOK MODE", "COMIC MODE", "STORYBOARD MODE", "ADVENTURE GAME MODE"}

# ── Static dirs ───────────────────────────────────────────────────────────────
AUDIO_DIR    = os.path.join(os.path.dirname(__file__), "static", "audio")
VIDEO_DIR    = os.path.join(os.path.dirname(__file__), "static", "videos")
os.makedirs(AUDIO_DIR, exist_ok=True)
os.makedirs(VIDEO_DIR, exist_ok=True)

kokoro_pipeline = None
try:
    from kokoro import KPipeline
    kokoro_pipeline = KPipeline(lang_code="a")
    print("[TTS] Kokoro local pipeline loaded successfully")
except Exception as _e:
    print(f"[TTS] WARNING: Kokoro pipeline failed to load — TTS will be unavailable: {_e}")

def generate_video_from_images(image_b64_list):
    """
    Stitch base64 images into a browser-compatible MP4 slideshow.
    Uses OpenCV to write frames, then ffmpeg to re-encode as H.264
    with faststart so browsers can play it without downloading the full file.
    """
    try:
        import cv2
    except ImportError:
        print("[VIDEO ERROR] opencv-python not installed — run: pip install opencv-python")
        return None

    import subprocess, shutil

    if not image_b64_list:
        print("[VIDEO ERROR] No images found for video generation")
        return None

    try:
        fps              = 24
        frames_per_image = 48   # 2 seconds per image
        fade_frames      = 12   # 0.5 second crossfade
        target_w, target_h = 832, 480

        # ── Decode base64 images ──────────────────────────────────────────────
        imgs = []
        for b64 in image_b64_list:
            if "," in b64:
                b64 = b64.split(",", 1)[1]
            try:
                raw = base64.b64decode(b64)
                arr = np.frombuffer(raw, dtype=np.uint8)
                img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                if img is not None:
                    img = cv2.resize(img, (target_w, target_h))
                    imgs.append(img)
                else:
                    print("[VIDEO] Skipping undecodable image")
            except Exception as decode_err:
                print("[VIDEO] Decode error: " + str(decode_err))

        if not imgs:
            print("[VIDEO ERROR] No valid images to stitch")
            return None

        if len(imgs) < 2:
            # Duplicate single image so crossfade has a target
            imgs = imgs * 2

        uid      = uuid.uuid4().hex[:8]
        raw_path = os.path.join(VIDEO_DIR, f"raw_{uid}.mp4")
        out_path = os.path.join(VIDEO_DIR, f"video_{uid}.mp4")

        # ── Write raw frames with OpenCV (mp4v — intermediate only) ──────────
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(raw_path, fourcc, fps, (target_w, target_h))

        if not writer.isOpened():
            print("[VIDEO ERROR] VideoWriter failed to open")
            return None

        for idx, img in enumerate(imgs):
            next_img = imgs[(idx + 1) % len(imgs)]
            # Hold frames
            for _ in range(frames_per_image - fade_frames):
                writer.write(img)
            # Crossfade frames
            for f in range(fade_frames):
                alpha   = f / fade_frames
                blended = cv2.addWeighted(img, 1.0 - alpha, next_img, alpha, 0)
                writer.write(blended)

        writer.release()

        raw_size = os.path.getsize(raw_path) if os.path.exists(raw_path) else 0
        print("[VIDEO] Raw file: " + raw_path + " size=" + str(raw_size))

        if raw_size < 10_000:
            print("[VIDEO ERROR] Raw file too small — OpenCV wrote no frames")
            if os.path.exists(raw_path):
                os.remove(raw_path)
            return None

        # ── Re-encode with ffmpeg → H.264 + faststart (browser-compatible) ───
        FFMPEG_FALLBACK = r"C:\Users\bhara\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.0.1-full_build\bin\ffmpeg.exe"
        ffmpeg = shutil.which("ffmpeg") or (FFMPEG_FALLBACK if os.path.isfile(FFMPEG_FALLBACK) else None)
        if ffmpeg:
            cmd = [
                ffmpeg, "-y",
                "-i", raw_path,
                "-c:v", "libx264",
                "-preset", "fast",
                "-crf", "23",
                "-pix_fmt", "yuv420p",       # required for browser H.264
                "-movflags", "+faststart",   # moov atom at front
                "-an",                        # no audio track
                out_path,
            ]
            result = subprocess.run(cmd, capture_output=True, timeout=120)
            os.remove(raw_path)

            if result.returncode != 0 or not os.path.exists(out_path):
                print("[VIDEO ERROR] ffmpeg failed: " + result.stderr.decode(errors="replace")[-300:])
                return None

            final_size = os.path.getsize(out_path)
            print("[VIDEO] H.264 file: " + out_path + " size=" + str(final_size))

            if final_size < 10_000:
                print("[VIDEO ERROR] Output file too small after ffmpeg")
                os.remove(out_path)
                return None

            return "/static/videos/video_" + uid + ".mp4"

        else:
            # ffmpeg not available — serve the raw mp4v file as fallback
            # (may not play in all browsers)
            print("[VIDEO] ffmpeg not found — serving raw mp4v (may not play in Chrome)")
            os.rename(raw_path, out_path)
            final_size = os.path.getsize(out_path)
            print("[VIDEO] Raw fallback: " + out_path + " size=" + str(final_size))
            return "/static/videos/video_" + uid + ".mp4"

    except Exception as e:
        print("[VIDEO ERROR] " + str(e))
        return None


def generate_one_image(prompt):
    """Call HF FLUX, return base64 data URL or None."""
    try:
        resp = requests.post(
            HF_URL,
            headers={"Authorization": f"Bearer {HF_API_KEY}", "Content-Type": "application/json"},
            json={"inputs": prompt.strip()[:400], "parameters": {"width": 832, "height": 520}},
            timeout=120,
        )
        if resp.status_code == 200 and "image" in resp.headers.get("Content-Type", ""):
            mime = resp.headers.get("Content-Type", "image/jpeg").split(";")[0]
            b64  = base64.b64encode(resp.content).decode("utf-8")
            return f"data:{mime};base64,{b64}"
        print(f"HF {resp.status_code}: {resp.text[:200]}")
    except Exception as e:
        print(f"HF error: {e}")
    return None


def extract_prompts(text):
    return [
        line.strip()[len("IMAGE_PROMPT:"):].strip()
        for line in text.splitlines()
        if line.strip().startswith("IMAGE_PROMPT:")
    ]


# Modes that produce IMAGE_PROMPT lines — all others are text-only
IMAGE_MODES = {"STORYBOOK MODE", "COMIC MODE", "SOCIAL MEDIA MODE", "STORYBOARD MODE"}


def extract_tts_text(text, mode, max_chars=2000):
    """
    Convert the full AI output into clean speakable narration text.
    Strips markdown, IMAGE_PROMPT lines, headings, and structural noise.
    Works for any mode — no fragile per-mode pattern matching.
    """
    lines = text.splitlines()
    kept  = []

    for line in lines:
        t = line.strip()
        if not t:
            continue
        # Drop image prompt lines entirely
        if t.startswith("IMAGE_PROMPT:"):
            continue
        # Drop markdown headings (# / ## / ###)
        if _re.match(r"^#{1,3}\s", t):
            continue
        # Drop pure horizontal rules
        if _re.match(r"^[═─=\-]{4,}$", t):
            continue
        # Drop field-label-only lines like "Scene Description:", "Camera Shot:"
        if _re.match(r"^(Scene Description|Camera Shot|Panel Description|Visual Description|Speaker Notes|Bullet Points|Dialogue)\s*:", t, _re.I):
            continue
        # Strip [HOST]: prefix — keep the spoken content after it
        host_match = _re.match(r"^\**\[HOST\]\**\s*:\s*(.*)", t)
        if host_match:
            content = host_match.group(1).strip()
            if content:
                kept.append(_re.sub(r"\*{1,2}", "", content))
            continue
        # Strip Narration: prefix — keep the narration text
        narr_match = _re.match(r"^Narration\s*:\s*(.*)", t, _re.I)
        if narr_match:
            content = narr_match.group(1).strip()
            if content:
                kept.append(_re.sub(r"\*{1,2}", "", content))
            continue
        # Strip leading bullet/list markers
        t = _re.sub(r"^[-•*◆]\s+", "", t)
        # Strip all markdown bold/italic markers
        t = _re.sub(r"\*{1,2}", "", t)
        # Skip very short fragments (labels, single words)
        if len(t) < 15:
            continue
        kept.append(t)

    combined = " ".join(kept)

    # Trim to max_chars at a sentence boundary
    if len(combined) > max_chars:
        cut = combined[:max_chars].rfind(". ")
        combined = combined[:cut + 1] if cut > 0 else combined[:max_chars]

    return combined.strip()


def build_user_msg(user_prompt, mode):
    if mode in IMAGE_MODES:
        image_instruction = (
            "Every scene and section MUST end with an IMAGE_PROMPT: line. "
            "Do NOT skip any IMAGE_PROMPT."
        )
    else:
        image_instruction = (
            "This mode is TEXT ONLY. "
            "Do NOT include any IMAGE_PROMPT lines anywhere in the output."
        )
    return (
        f"User Prompt: {user_prompt}\n"
        f"Selected Mode: {mode}\n\n"
        f"Generate the complete {mode} output now. "
        f"Follow the exact structure for this mode precisely. "
        f"{image_instruction} "
        f"Make every word vivid, specific, and professional. "
        f"This must feel like it was produced by a world-class creative studio."
    )


def run_llm(messages, model):
    return client.chat.completions.create(
        model=model, messages=messages,
        temperature=0.88, max_tokens=4096,
    ).choices[0].message.content


# ── Routes ─────────────────────────────────────────────────────────────────────
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "image_engine": "HuggingFace FLUX.1-schnell", "tts_engine": "Kokoro-82M"})


@app.route("/static/audio/<path:filename>")
def serve_audio(filename):
    """Serve audio with proper Range support to prevent browser 206 request spam."""
    filepath = os.path.join(AUDIO_DIR, filename)
    if not os.path.isfile(filepath):
        return Response("Not found", status=404)

    file_size    = os.path.getsize(filepath)
    range_header = request.headers.get("Range")
    mime         = "audio/wav" if filename.endswith(".wav") else "audio/mpeg"

    if not range_header:
        with open(filepath, "rb") as f:
            data = f.read()
        resp = Response(data, status=200, mimetype=mime)
        resp.headers["Content-Length"] = str(file_size)
        resp.headers["Accept-Ranges"]  = "bytes"
        resp.headers["Cache-Control"]  = "no-store"
        return resp

    try:
        rng   = range_header.replace("bytes=", "").strip().split("-")
        start = int(rng[0]) if rng[0] else 0
        end   = int(rng[1]) if len(rng) > 1 and rng[1] else file_size - 1
    except Exception:
        start, end = 0, file_size - 1

    end    = min(end, file_size - 1)
    length = end - start + 1

    with open(filepath, "rb") as f:
        f.seek(start)
        data = f.read(length)

    resp = Response(data, status=206, mimetype=mime)
    resp.headers["Content-Range"]  = "bytes {}-{}/{}".format(start, end, file_size)
    resp.headers["Content-Length"] = str(length)
    resp.headers["Accept-Ranges"]  = "bytes"
    resp.headers["Cache-Control"]  = "no-store"
    return resp


@app.route("/static/videos/<path:filename>")
def serve_video(filename):
    """Serve video with proper Range support for smooth browser playback."""
    filepath = os.path.join(VIDEO_DIR, filename)
    if not os.path.isfile(filepath):
        return Response("Not found", status=404)

    file_size    = os.path.getsize(filepath)
    range_header = request.headers.get("Range")
    mime         = "video/mp4"

    if not range_header:
        with open(filepath, "rb") as f:
            data = f.read()
        resp = Response(data, status=200, mimetype=mime)
        resp.headers["Content-Length"] = str(file_size)
        resp.headers["Accept-Ranges"]  = "bytes"
        resp.headers["Cache-Control"]  = "no-store"
        return resp

    try:
        rng   = range_header.replace("bytes=", "").strip().split("-")
        start = int(rng[0]) if rng[0] else 0
        end   = int(rng[1]) if len(rng) > 1 and rng[1] else file_size - 1
    except Exception:
        start, end = 0, file_size - 1

    end    = min(end, file_size - 1)
    length = end - start + 1

    with open(filepath, "rb") as f:
        f.seek(start)
        data = f.read(length)

    resp = Response(data, status=206, mimetype=mime)
    resp.headers["Content-Range"]  = "bytes {}-{}/{}".format(start, end, file_size)
    resp.headers["Content-Length"] = str(length)
    resp.headers["Accept-Ranges"]  = "bytes"
    resp.headers["Cache-Control"]  = "no-store"
    return resp


@app.route("/video", methods=["POST"])
def video():
    """
    Receive base64 image data URLs, stitch into MP4 slideshow with crossfade.
    Body: { "images": ["data:image/jpeg;base64,...", ...], "mode": "STORYBOOK MODE" }
    """
    data   = request.get_json(silent=True) or {}
    images = data.get("images", [])
    mode   = data.get("mode", "").strip()

    if not images:
        return jsonify({"error": "images array is required"}), 400
    if mode and mode not in VIDEO_MODES:
        return jsonify({"error": "Video not supported for mode: " + mode}), 400

    print("[VIDEO] Stitching " + str(len(images)) + " images for mode=" + mode)
    video_url = generate_video_from_images(images)
    if video_url:
        return jsonify({"video_url": video_url})
    return jsonify({"error": "Video generation failed - check server logs"}), 500


@app.route("/tts", methods=["POST"])
def tts():
    """Generate speech locally using Kokoro. Returns audio_url path."""
    if kokoro_pipeline is None:
        return jsonify({"error": "Kokoro TTS is not available — check server logs"}), 503

    data = request.get_json(silent=True) or {}
    text = data.get("text", "").strip()
    mode = data.get("mode", "").strip()

    if not text:
        return jsonify({"error": "text is required"}), 400
    if mode not in VOICE_MODES:
        return jsonify({"error": f"TTS not supported for mode: {mode}"}), 400

    tts_text = extract_tts_text(text, mode)
    if not tts_text:
        print(f"[TTS] extract_tts_text returned empty for mode={mode}")
        return jsonify({"error": "No narration text found in output"}), 422

    print(f"[TTS] mode={mode} chars={len(tts_text)} preview={tts_text[:80]!r}")

    try:
        # Split into <=500-char segments at sentence boundaries for long text
        segments = _split_segments(tts_text, max_chars=500)
        audio_chunks = []

        for seg in segments:
            for _, _, audio in kokoro_pipeline(seg, voice="af_heart"):
                audio_chunks.append(audio)

        if not audio_chunks:
            return jsonify({"error": "Kokoro produced no audio output"}), 500

        # Concatenate all chunks into one array
        combined = np.concatenate(audio_chunks) if len(audio_chunks) > 1 else audio_chunks[0]

        # Write to a unique file so concurrent requests don't collide
        filename  = f"narration_{uuid.uuid4().hex[:8]}.wav"
        filepath  = os.path.join(AUDIO_DIR, filename)
        sf.write(filepath, combined, 24000)

        print(f"[TTS] Written {len(combined)} samples → {filepath}")
        return jsonify({
            "audio_url": f"/static/audio/{filename}",
            "chars": len(tts_text),
        })

    except Exception as e:
        print(f"[TTS] Exception: {e}")
        return jsonify({"error": str(e)}), 500


def _split_segments(text, max_chars=500):
    """Split text into segments of at most max_chars, breaking at sentence ends."""
    if len(text) <= max_chars:
        return [text]
    segments = []
    while text:
        if len(text) <= max_chars:
            segments.append(text)
            break
        cut = text[:max_chars].rfind(". ")
        if cut == -1:
            cut = max_chars
        else:
            cut += 1  # include the period
        segments.append(text[:cut].strip())
        text = text[cut:].strip()
    return [s for s in segments if s]


@app.route("/transcribe", methods=["POST"])
def transcribe():
    """Receive audio blob, send to Whisper large-v3, return transcribed text."""
    audio_file = request.files.get("audio")
    if not audio_file:
        return jsonify({"error": "No audio file provided"}), 400

    audio_bytes = audio_file.read()
    if len(audio_bytes) < 1000:          # reject near-empty recordings
        return jsonify({"error": "Audio too short or empty"}), 400

    try:
        resp = requests.post(
            WHISPER_URL,
            headers={
                "Authorization": f"Bearer {HF_API_KEY}",
                "Content-Type":  audio_file.content_type or "audio/webm",
            },
            data=audio_bytes,
            timeout=60,
        )
        if resp.status_code == 200:
            data = resp.json()
            text = (data.get("text") or "").strip()
            if not text:
                return jsonify({"error": "Whisper returned empty transcription"}), 422
            return jsonify({"text": text})

        # Model still loading (503) — surface a clear message
        if resp.status_code == 503:
            return jsonify({"error": "Whisper model is loading, please try again in a moment"}), 503

        return jsonify({"error": f"Whisper API error {resp.status_code}: {resp.text[:200]}"}), 502

    except requests.Timeout:
        return jsonify({"error": "Whisper API timed out — please try again"}), 504
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/generate", methods=["POST"])
def generate():
    """Step 1: returns text + list of prompts. Frontend calls /image for each."""
    data        = request.get_json(silent=True) or {}
    user_prompt = data.get("prompt", "").strip()
    mode        = data.get("mode", "").strip()

    if not user_prompt or not mode:
        return jsonify({"error": "prompt and mode are required"}), 400

    try:
        result_text = run_llm([
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": build_user_msg(user_prompt, mode)},
        ], "llama-3.3-70b-versatile")

        prompts = extract_prompts(result_text)
        return jsonify({"result": result_text, "prompts": prompts})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/image", methods=["POST"])
def image():
    """Step 2: generate one image from one prompt. Called per-image by frontend."""
    data   = request.get_json(silent=True) or {}
    prompt = data.get("prompt", "").strip()

    if not prompt:
        return jsonify({"error": "prompt required"}), 400

    url = generate_one_image(prompt)
    if url:
        return jsonify({"url": url, "source": "flux"})
    return jsonify({"url": None, "source": None, "error": "Image generation failed"}), 500


@app.route("/generate-with-image", methods=["POST"])
def generate_with_image():
    user_prompt = request.form.get("prompt", "").strip()
    mode        = request.form.get("mode", "").strip()
    image_file  = request.files.get("image")

    if not user_prompt or not mode:
        return jsonify({"error": "prompt and mode are required"}), 400

    system = SYSTEM_PROMPT + "\n\n" + IMAGE_ANALYSIS_PROMPT

    if image_file:
        img_b64   = base64.b64encode(image_file.read()).decode("utf-8")
        mime_type = image_file.content_type or "image/jpeg"
        messages  = [
            {"role": "system", "content": system},
            {"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{img_b64}"}},
                {"type": "text", "text": (
                    f"Analyze this image carefully, then generate content.\n"
                    f"{build_user_msg(user_prompt, mode)}\n"
                    f"Keep IMAGE_PROMPTs visually consistent with the uploaded image."
                )},
            ]},
        ]
        model_name = "meta-llama/llama-4-scout-17b-16e-instruct"
    else:
        messages   = [
            {"role": "system", "content": system},
            {"role": "user",   "content": build_user_msg(user_prompt, mode)},
        ]
        model_name = "llama-3.3-70b-versatile"

    try:
        result_text = run_llm(messages, model_name)
        prompts     = extract_prompts(result_text)
        return jsonify({"result": result_text, "prompts": prompts})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── Entry Point ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    port = int(os.getenv("FLASK_PORT", 5000))
    print(f"Server: http://localhost:{port}")
    print(f"Image engine : HuggingFace FLUX.1-schnell")
    print(f"Video engine : HuggingFace Wan2.2-TI2V-5B")
    print(f"TTS engine   : Kokoro local ({'loaded' if kokoro_pipeline else 'UNAVAILABLE'})")
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True, use_reloader=False)
