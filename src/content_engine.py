"""Content intelligence engine modeled after top 50 dark-motivation archetypes."""

from __future__ import annotations

import hashlib
import json
import random
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from src.config import ARCHETYPES_PATH, AppConfig, HISTORY_PATH, QUOTE_VAULT_PATH


@dataclass(frozen=True)
class SlideContent:
    """One visual card inside a single-image or carousel post."""

    quote: str
    accent: str
    badge: str = ""
    visual_theme: str = "dark_lion"
    image_prompt: str = ""


@dataclass(frozen=True)
class PostPlan:
    """Complete generated post payload ready for rendering and publishing."""

    slot: int
    archetype_id: int
    archetype_name: str
    post_type: str  # "single" or "carousel"
    caption: str
    slides: list[SlideContent] = field(default_factory=list)
    content_hash: str = ""
    source: str = "vault"


SLOT_PREFERENCES: dict[int, dict[str, Any]] = {
    1: {
        "post_type": "single",
        "tones": {"life_lessons", "self_respect", "comeback", "ambition"},
    },
    2: {
        "post_type": "carousel",
        "tones": {"rules_series", "life_lessons", "stoicism"},
    },
    3: {
        "post_type": "single",
        "tones": {"silent_power", "loyalty", "growth", "discipline"},
    },
    4: {
        "post_type": "single",
        "tones": {"savage_attitude", "cold_truth", "antihero_noir", "solitude", "resilience"},
    },
    5: {
        "post_type": "carousel",
        "tones": {"life_lessons", "rules_series", "growth", "self_respect"},
    },
}


def compute_hash(text: str) -> str:
    """Return a stable short SHA-256 fingerprint for deduplication."""
    normalized = " ".join(text.upper().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]


def load_json(path: Path, default: Any) -> Any:
    """Load JSON safely from disk, returning default if missing."""
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def ist_date_key(utc_now: datetime | None = None) -> str:
    """Return calendar date YYYY-MM-DD in IST (UTC+05:30)."""
    now = utc_now or datetime.now(timezone.utc)
    return (now + timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d")


def is_slot_published_today(
    slot: int,
    history_path: Path = HISTORY_PATH,
    utc_now: datetime | None = None,
) -> bool:
    """Return True when the given slot already recorded a successful publish on this IST date."""
    history = load_history(history_path)
    key = f"{ist_date_key(utc_now)}:s{slot}"
    return key in (history.get("slot_days") or [])


def load_history(history_path: Path = HISTORY_PATH) -> dict[str, Any]:
    """Load posted history tracking file."""
    return load_json(history_path, {"hashes": [], "posts": [], "slot_days": []})


def save_history(
    plan: PostPlan,
    post_result: dict[str, Any] | None = None,
    history_path: Path = HISTORY_PATH,
    max_items: int = 4000,
    utc_now: datetime | None = None,
) -> None:
    """Persist a newly published post hash, slot-day key, and summary to state history."""
    history_path.parent.mkdir(parents=True, exist_ok=True)
    history = load_history(history_path)
    hashes: list[str] = list(history.get("hashes", []))
    posts: list[dict[str, Any]] = list(history.get("posts", []))
    slot_days: list[str] = list(history.get("slot_days", []))

    if plan.content_hash and plan.content_hash not in hashes:
        hashes.append(plan.content_hash)

    slot_day_key = f"{ist_date_key(utc_now)}:s{plan.slot}"
    if slot_day_key not in slot_days:
        slot_days.append(slot_day_key)

    posts.append(
        {
            "timestamp_utc": (utc_now or datetime.now(timezone.utc)).isoformat(),
            "slot": plan.slot,
            "archetype_id": plan.archetype_id,
            "archetype_name": plan.archetype_name,
            "post_type": plan.post_type,
            "source": plan.source,
            "content_hash": plan.content_hash,
            "headline": plan.slides[0].quote[:100] if plan.slides else "",
            "remote_result": post_result or {},
        }
    )

    history["hashes"] = hashes[-max_items:]
    history["posts"] = posts[-max_items:]
    history["slot_days"] = slot_days[-max_items:]
    with history_path.open("w", encoding="utf-8") as fh:
        json.dump(history, fh, indent=2, ensure_ascii=False)


def _pick_archetype(archetypes: list[dict[str, Any]], slot: int, rng: random.Random) -> dict[str, Any]:
    """Select an archetype aligned with the daily slot."""
    preferred_tones = SLOT_PREFERENCES.get(slot, {}).get("tones", set())
    candidates = [item for item in archetypes if item.get("tone") in preferred_tones]
    pool = candidates or archetypes
    return rng.choice(pool)


def _format_caption(
    vault: dict[str, Any],
    archetype: dict[str, Any],
    brand_name: str,
    raw_caption: str,
    lead: str,
    rng: random.Random,
) -> str:
    """Assemble an attitudeproblem7-style caption with spacer dots and hashtags."""
    style = archetype.get("caption_style", "savage_oneliner")
    templates = vault.get("cta_templates", {}).get(style) or ["{caption}\n. . . . . .\n{hashtags}"]
    template = rng.choice(templates)
    hashtags = " ".join(archetype.get("hashtags", ["#mindset", "#motivation", "#attitude"]))
    return template.format(
        brand=brand_name,
        caption=raw_caption.strip(),
        lead=lead.strip(),
        hashtags=hashtags,
    )


def _post_json(url: str, payload: dict[str, Any], headers: dict[str, str], timeout: int = 20) -> dict[str, Any]:
    """Perform a minimal JSON HTTP POST using stdlib urllib."""
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


_STYLE_HINTS: dict[str, str] = {
    "paper_sketch": "graphite pencil and black fineliner sketchbook illustration on pure stark #FFFFFF white background, completely blank empty white space across upper 35%, subject drawn cleanly in lower two-thirds with optional single crimson-red accent detail, zero text, zero borders",
    "saffron_editorial": "vintage black fountain pen crosshatch ink etching illustration on pure stark #FFFFFF white paper background, completely blank empty white space across upper 35%, detailed storytelling drawing in lower two-thirds, zero text, zero borders",
    "cartoon_metaphor": "expressive sepia-black pen-and-ink ironic fable illustration on pure stark #FFFFFF white paper background, completely blank empty white space across upper 35%, visual storytelling subject in lower half, zero text, zero frame",
    "sunrise_metaphor": "moody sepia-brown anime pen-and-ink story illustration with clean uncluttered pale cream parchment sky across upper 35% and emotional lone figure facing warm distant sunrise horizon below, zero text, zero borders",
    "pastel_viral": "serene authentic vertical 9:16 twilight mountain/landscape vista with calm open uncluttered sky filling upper half above quiet distant lone silhouette overlooking hills, zero text",
    "vibrant_magazine": "bold black ink etching on pure stark #FFFFFF white background, completely blank empty white space across upper 35%, dramatic storytelling metaphor below, zero text",
    "gold_spotlight": "warm sepia-brown ink story illustration with clean uncluttered upper sky for dark serif headline and expressive figure below, zero text",
    "monochrome_alpha": "clean charcoal graphite drawing on pure stark #FFFFFF white background with empty upper 35% for headline and lone expressive scene below, zero text",
}


def _infer_metaphor_prompt(quote: str) -> str:
    """Create a literal quote-relevant sketchbook ink visual metaphor on clean white paper."""
    q = quote.upper()
    if any(w in q for w in ("FAKE", "LOYAL", "BETRAY", "TRUST", "CONDITION", "DOG", "PROMISE")):
        return "Detailed graphite pencil and ink sketch on pure stark white background, upper 35 percent completely blank empty white space, lower half showing a loyal shepherd dog with red collar placing its paw calmly into an open human palm, heartfelt realism, zero text"
    if any(w in q for w in ("TIME", "CLOCK", "WAIT", "PATIENCE", "SLOW", "SEASON", "ROW", "FOG")):
        return "Clean pencil and ink sketchbook drawing on pure flat white background, upper 35 percent completely blank white space, lower half showing a calm youth resting beside a giant antique wooden hourglass gazing at a warm sunrise over hills, zero text"
    if any(w in q for w in ("DIG", "ACTION", "QUIT", "SUCCESS", "DIAMOND", "WORK", "BUILD", "CLIMB")):
        return "Vintage black fountain pen crosshatch illustration on pure stark white paper, upper 35 percent completely blank white space, lower half showing an earthen cliff cross-section where a determined miner digs deep right above a sparkling huge buried diamond, zero text"
    if any(w in q for w in ("FIGHT", "GIVE UP", "STRONG", "RESILIEN", "ENEM", "CRITIC", "CROWN")):
        return "Expressive black ink sketchbook drawing on pure flat white background, upper 35 percent completely blank white space, lower half showing a small brave frog hanging mid-air gripping a giant heron beak above pond ripples, dramatic resilience fable, zero text"
    if any(w in q for w in ("ALONE", "SOLITUDE", "NOISE", "SILENCE", "CROWD", "WALK AWAY", "LET GO")):
        return "Vintage black fountain pen crosshatch sketch on pure flat white paper background, upper 35 percent completely blank white space, lower two-thirds showing a solitary hooded traveler with backpack walking forward along a quiet village lane past trees and streetlamp, zero text"
    if any(w in q for w in ("PAST", "PRISON", "LESSON", "CHAIN", "MISTAKE", "HEAVY", "WEIGHT")):
        return "Moody sepia-brown anime pen-and-ink illustration, clean pale parchment sky across upper 35 percent, lower half showing a thoughtful young man sitting calmly atop broken chains overlooking distant sunrise buildings and calm hills, zero text"
    if any(w in q for w in ("WATER", "SEED", "GROW", "ROOT", "KIND", "USEFUL", "SOCIETY")):
        return "Delicate black ink sketch on pure crisp white paper background, upper 35 percent completely blank white space, lower half showing a lonely gardener pouring water onto a small vibrant crimson-blossomed sapling beside barren stone, zero text"
    return "Clean charcoal and black fineliner sketchbook drawing on pure crisp white paper background, upper 35 percent completely blank white space, lower half showing a lone traveler walking peacefully along wet beach shoreline beside a bright crimson-red setting sun, zero text"


def _generate_via_llm(
    config: AppConfig,
    archetype: dict[str, Any],
    post_type: str,
    used_hashes: set[str],
    visual_themes: dict[str, Any] | None = None,
    rng: random.Random | None = None,
) -> dict[str, Any] | None:
    """Attempt fresh high-CTR quote and visual prompt generation using Gemini or OpenAI."""
    slide_count = 4 if post_type == "carousel" else 1
    theme_map = visual_themes or {}
    preferred_pool = [
        k for k in (
            "vibrant_sunrise_pop",
            "bright_pastel_path",
            "dark_lion",
            "dark_knight",
            "lone_wolf",
            "noir_suit",
            "dark_eagle",
            "dark_anime_moody",
            "dark_anime_rain",
            "dark_anime_warm",
            "shadow_boxer",
            "obsidian_statue",
            "masked_samurai",
            "scarred_bear",
            "sunny_sky_growth",
        )
        if not theme_map or k in theme_map
    ]
    suggested_theme = (rng or random).choice(preferred_pool)
    theme_guide = "; ".join(
        f"{k} ({_STYLE_HINTS.get(str(theme_map[k].get('layout_style', '')), str(theme_map[k].get('label', '')))})"
        for k in preferred_pool[:8]
    ) if theme_map else ", ".join(preferred_pool)

    prompt = (
        f"Create a deeply relatable, high-save, high-share Facebook Reels visual-storytelling {post_type} post.\n"
        f"Topic: {archetype['name']} (tone: {archetype['tone']}).\n"
        f"STYLE REFERENCE: Classic viral sketchbook quote reels (pen-and-ink / graphite drawing on paper, fable irony, quiet human emotion, crisp top headline).\n"
        f"STRICT RULES:\n"
        f"- Output strict JSON only, no markdown fences.\n"
        f"- Return object with keys: caption (1 warm relatable human line that makes people save/share), lead (short natural phrase), "
        f"slides (array of {slide_count} objects with keys: quote, accent, badge, visual_theme, visual_metaphor, image_prompt).\n"
        f"- 'quote': Write a SHORT, punchy, emotionally hitting 4-to-13 word quote in NATURAL Sentence Case (NOT all caps! Good examples: 'Sometimes you have to walk alone.', 'Kindness with conditions.', 'Everyone has a different clock. Wait for your time.', 'More action means more success.', 'Society loves you when useful, and forgets when not.'). Simple everyday words anyone feels instantly.\n"
        f"- 'accent': Exact substring of 'quote' (1 to 3 key impactful words to highlight in crimson red or underline).\n"
        f"- 'visual_metaphor': 1 crisp sentence describing a literal visual fable, irony, or emotional contrast drawing that completes the quote without words (examples: smiling boy feeding birds while hiding a birdcage behind his back; hare napping under oak while tortoise passes; digger right above huge diamond; frog gripping heron neck mid-air; giant hand unscrewing human lightbulb; hooded traveler on village road; boy watching crimson sun on beach).\n"
        f"- 'visual_theme': Prefer '{suggested_theme}' (or choose from: {', '.join(preferred_pool)}).\n"
        f"- 'image_prompt': MUST produce clean open pen-and-ink art ready to multiply-blend onto paper! For white-paper ink styles, start with 'Traditional black pen-and-ink and graphite sketch illustration on pure flat stark #FFFFFF white background, upper 35 percent completely blank empty white space, lower two-thirds depicting ...' (optional ONE small crimson red watercolor accent detail like setting sun, collar, or heart). NEVER put glowing auras, dark halos, black shadows, or smoky patches behind the subject — use clean fine linework on open white paper. Keep under 42 words, pure ASCII, zero words/letters/text inside the image.\n"
        f"  Theme styles: {theme_guide}.\n"
        f"- For carousel slides, set badge to '01 / 04', '02 / 04', etc. For single post, badge MUST be empty string ''.\n"
    )

    raw_text = ""
    try:
        if config.gemini_api_key:
            for model in ("gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-flash-latest"):
                url = (
                    "https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{model}:generateContent?key={config.gemini_api_key}"
                )
                try:
                    resp = _post_json(
                        url,
                        {
                            "contents": [{"parts": [{"text": prompt}]}],
                            "generationConfig": {"responseMimeType": "application/json", "temperature": 1.0},
                        },
                        {"Content-Type": "application/json"},
                    )
                    raw_text = resp["candidates"][0]["content"]["parts"][0]["text"]
                    if raw_text:
                        break
                except (urllib.error.URLError, KeyError, IndexError, TimeoutError):
                    continue
        elif config.openai_api_key:
            resp = _post_json(
                "https://api.openai.com/v1/chat/completions",
                {
                    "model": "gpt-4o-mini",
                    "messages": [{"role": "user", "content": prompt}],
                    "response_format": {"type": "json_object"},
                    "temperature": 1.0,
                },
                {
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {config.openai_api_key}",
                },
            )
            raw_text = resp["choices"][0]["message"]["content"]
        else:
            return None

        if not raw_text:
            return None
        parsed = json.loads(raw_text)
        slides = parsed.get("slides", [])
        if not slides:
            return None
        fingerprint = compute_hash(" | ".join(s["quote"] for s in slides))
        if fingerprint in used_hashes:
            return None
        parsed["hash"] = fingerprint
        return parsed
    except (urllib.error.URLError, KeyError, IndexError, ValueError, TimeoutError):
        return None


def _pick_from_vault(
    vault: dict[str, Any],
    archetype: dict[str, Any],
    post_type: str,
    used_hashes: set[str],
    brand_name: str,
    rng: random.Random,
) -> tuple[list[SlideContent], str, str, str, str] | None:
    """Pick an unused handcrafted single quote or carousel series from the vault."""
    theme = archetype.get("visual_theme", "dark_lion")

    if post_type == "carousel":
        carousels = list(vault.get("carousel_series", []))
        rng.shuffle(carousels)
        for item in carousels:
            combined = " | ".join(s["quote"] for s in item["slides"])
            h = compute_hash(combined)
            if h not in used_hashes:
                slides = [
                    SlideContent(
                        quote=s["quote"],
                        accent=s.get("accent", ""),
                        badge=s.get("badge", ""),
                        visual_theme=s.get("visual_theme") or item.get("visual_theme", theme),
                        image_prompt=str(s.get("image_prompt", "")).strip() or _infer_metaphor_prompt(s["quote"]),
                    )
                    for s in item["slides"]
                ]
                lead = item.get("series_title", "mindset rules every man should live by").lower()
                caption = item.get("caption_lead", "Follow {brand} for rules to live by.").format(brand=brand_name)
                return slides, caption, lead, h, "vault_carousel"
        return None

    singles = list(vault.get("single_quotes", []))
    tone_matches = [q for q in singles if q.get("tone") == archetype.get("tone")]
    ordered = tone_matches + [q for q in singles if q not in tone_matches]
    for item in ordered:
        h = compute_hash(item["quote"])
        if h not in used_hashes:
            slide = SlideContent(
                quote=item["quote"],
                accent=item.get("accent", ""),
                badge="",
                visual_theme=item.get("preferred_theme", theme),
                image_prompt=str(item.get("image_prompt", "")).strip() or _infer_metaphor_prompt(item["quote"]),
            )
            return [slide], item.get("caption", ""), item.get("caption", ""), h, "vault_single"
    return None


def _synthesize_combinatorial(
    vault: dict[str, Any],
    archetype: dict[str, Any],
    post_type: str,
    used_hashes: set[str],
    rng: random.Random,
) -> tuple[list[SlideContent], str, str, str, str]:
    """Generate a guaranteed-unique quote or 4-card series from modular components."""
    parts = vault["combinatorial_parts"]
    openers: list[str] = parts["openers"]
    pivots: list[str] = parts["pivots"]
    closers: list[str] = parts["closers"]
    theme = archetype.get("visual_theme", "dark_lion")

    def make_one() -> tuple[str, str]:
        opener = rng.choice(openers)
        pivot = rng.choice(pivots)
        closer = rng.choice(closers)
        full = f"{opener} {pivot} {closer}"
        return full, closer

    if post_type == "carousel":
        for _ in range(50):
            slides: list[SlideContent] = []
            seen_local: set[str] = set()
            for idx in range(1, 5):
                q, accent = make_one()
                while q in seen_local:
                    q, accent = make_one()
                seen_local.add(q)
                slides.append(
                    SlideContent(
                        quote=q,
                        accent=accent,
                        badge=f"RULE #{idx:02d}",
                        visual_theme=theme,
                        image_prompt=_infer_metaphor_prompt(q),
                    )
                )
            h = compute_hash(" | ".join(s.quote for s in slides))
            if h not in used_hashes:
                return (
                    slides,
                    f"{archetype['name']} — save these rules.",
                    "timeless discipline & self-respect rules.",
                    h,
                    "combinatorial_carousel",
                )

    for _ in range(200):
        q, accent = make_one()
        h = compute_hash(q)
        if h not in used_hashes:
            return (
                [SlideContent(quote=q, accent=accent, badge="", visual_theme=theme, image_prompt=_infer_metaphor_prompt(q))],
                "Keep your standards high and your circle honest.",
                "daily attitude & mindset fuel.",
                h,
                "combinatorial_single",
            )

    # Final safety net if all combinations were somehow exhausted after years
    q, accent = make_one()
    salt = datetime.now(timezone.utc).strftime("%Y%m%d%H%M")
    return (
        [SlideContent(quote=q, accent=accent, badge="", visual_theme=theme, image_prompt=_infer_metaphor_prompt(q))],
        "Stay relentless.",
        "daily mindset reminders.",
        compute_hash(f"{q}:{salt}"),
        "combinatorial_fallback",
    )


def build_post_plan(
    config: AppConfig,
    slot: int,
    seed: int | None = None,
    history_path: Path = HISTORY_PATH,
    extra_used_hashes: set[str] | None = None,
    brand_override: str | None = None,
) -> PostPlan:
    """Create a complete, non-repeating post plan for the requested daily slot (1..5)."""
    if slot not in SLOT_PREFERENCES:
        raise ValueError(f"Slot must be between 1 and 5, got {slot}")

    rng = random.Random(seed)
    archetypes_data = load_json(ARCHETYPES_PATH, {"archetypes": []})
    archetypes: list[dict[str, Any]] = archetypes_data["archetypes"]
    vault = load_json(QUOTE_VAULT_PATH, {})
    history = load_history(history_path)
    used_hashes: set[str] = set(history.get("hashes", []))
    if extra_used_hashes:
        used_hashes.update(extra_used_hashes)

    effective_brand = brand_override or config.brand_name
    archetype = _pick_archetype(archetypes, slot, rng)
    post_type = SLOT_PREFERENCES[slot]["post_type"]

    visual_themes = vault.get("visual_themes") or {}
    valid_themes = list(visual_themes.keys())
    llm_data = _generate_via_llm(config, archetype, post_type, used_hashes, visual_themes=visual_themes, rng=rng)
    if llm_data:
        theme = archetype.get("visual_theme", "dark_lion")
        slides = [
            SlideContent(
                quote=str(s["quote"]).strip(),
                accent=str(s.get("accent", "")).strip(),
                badge=str(s.get("badge", "")).upper().strip(),
                visual_theme=s.get("visual_theme") if s.get("visual_theme") in valid_themes else theme,
                image_prompt=str(s.get("image_prompt", "")).strip() or _infer_metaphor_prompt(str(s["quote"])),
            )
            for s in llm_data["slides"]
        ]
        raw_caption = str(llm_data.get("caption", "")).strip()
        lead = str(llm_data.get("lead", "daily mindset rules.")).strip()
        content_hash = llm_data["hash"]
        source = "llm_live"
    else:
        picked = _pick_from_vault(vault, archetype, post_type, used_hashes, effective_brand, rng)
        if picked:
            slides, raw_caption, lead, content_hash, source = picked
        else:
            slides, raw_caption, lead, content_hash, source = _synthesize_combinatorial(
                vault, archetype, post_type, used_hashes, rng
            )

    formatted_caption = _format_caption(vault, archetype, effective_brand, raw_caption, lead, rng)

    return PostPlan(
        slot=slot,
        archetype_id=int(archetype["id"]),
        archetype_name=str(archetype["name"]),
        post_type=post_type,
        caption=formatted_caption,
        slides=slides,
        content_hash=content_hash,
        source=source,
    )
