"""Viral Facebook Reels sketchbook, parchment, yellow ink, and anime story HTML/Playwright renderer."""

from __future__ import annotations

import html
from pathlib import Path
from typing import Any

from src.art_engine import resolve_artwork_data_uri
from src.config import AppConfig
from src.content_engine import SlideContent


_PAPER_NOISE_URI = (
    "data:image/svg+xml;utf8,"
    "<svg xmlns='http://www.w3.org/2000/svg' width='220' height='220'>"
    "<filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.82' numOctaves='3' stitchTiles='stitch'/></filter>"
    "<rect width='220' height='220' filter='url(%23n)' opacity='0.14'/></svg>"
)

_RED_SWOOSH_SVG = (
    '<svg viewBox="0 0 360 18" width="320" height="16" style="display:block;margin:14px auto 0;overflow:visible;">'
    '<path d="M 10 11 Q 180 2 350 10" stroke="#dc2626" stroke-width="4.5" fill="none" stroke-linecap="round" opacity="0.88"/>'
    '</svg>'
)

_INK_SLASH_SVG = (
    '<svg viewBox="0 0 380 22" width="340" height="20" style="display:block;margin:18px auto 0;overflow:visible;">'
    '<path d="M 8 14 Q 190 3 372 13" stroke="#1c1917" stroke-width="3.6" fill="none" stroke-linecap="round" opacity="0.85"/>'
    '<circle cx="190" cy="8" r="4" fill="#991b1b" opacity="0.9"/>'
    '</svg>'
)

_TWIG_CORNER_SVG = (
    '<svg viewBox="0 0 260 240" width="240" height="220" '
    'style="position:absolute;top:0;left:0;pointer-events:none;opacity:0.78;">'
    '<g stroke="#1c1917" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M -8 18 C 52 55 112 95 196 118"/>'
    '<path d="M 55 56 C 74 28 96 18 118 20 C 100 44 80 56 55 56 Z" fill="rgba(28,25,23,0.08)"/>'
    '<path d="M 105 85 C 122 54 148 42 172 46 C 154 70 132 82 105 85 Z" fill="rgba(28,25,23,0.08)"/>'
    '<path d="M 84 74 C 68 104 42 122 18 124 C 36 98 60 80 84 74 Z" fill="rgba(28,25,23,0.08)"/>'
    '<path d="M 148 103 C 142 136 122 158 98 168 C 110 138 128 116 148 103 Z" fill="rgba(28,25,23,0.08)"/>'
    '<path d="M 186 115 C 204 94 226 88 242 94 C 228 112 208 118 186 115 Z" fill="rgba(28,25,23,0.08)"/>'
    '</g></svg>'
)


def _highlight_html(text: str, accent_phrase: str, highlight_class: str = "accent") -> str:
    """Escape text safely and wrap any matching accent substring in a styled span."""
    clean_text = text.strip()
    clean_accent = accent_phrase.strip()
    if clean_accent and clean_accent.upper() in clean_text.upper():
        idx = clean_text.upper().index(clean_accent.upper())
        before = html.escape(clean_text[:idx])
        mid = html.escape(clean_text[idx : idx + len(clean_accent)])
        after = html.escape(clean_text[idx + len(clean_accent) :])
        return f'{before}<span class="{highlight_class}">{mid}</span>{after}'
    return html.escape(clean_text)


def _scale_font(text: str, large: int = 66, medium: int = 54, compact: int = 44) -> int:
    """Choose responsive font size tuned for top-of-Reel readability."""
    n = len(text.strip())
    if n <= 36:
        return large
    if n <= 68:
        return medium
    return compact


def _derive_page_branding(config: AppConfig, page_brand: str | None) -> tuple[str, str, str]:
    """Resolve clean display brand, initials monogram, and handle for each target Page."""
    effective_name = (page_brand or config.brand_name).strip()
    if page_brand and page_brand.strip():
        words = [w for w in "".join(ch if ch.isalnum() or ch.isspace() else " " for ch in effective_name).split() if w]
        derived_mono = "".join(w[0].upper() for w in words)[:4] or config.brand_monogram
        slug = "".join(ch.lower() for ch in effective_name if ch.isalnum())
        derived_handle = f"@{slug}" if slug else config.brand_handle
        mono = derived_mono if config.brand_monogram in ("", "AP") else config.brand_monogram
        handle = derived_handle if config.brand_handle in ("", "@attitude__mindset", "@attitude__test") else config.brand_handle
        return effective_name, mono, handle
    return effective_name, config.brand_monogram, config.brand_handle


def _render_paper_sketch_template(
    *,
    slide: SlideContent,
    art_uri: str,
    handle: str,
    badge: str,
    is_ai_art: bool,
    bg_css: str,
    vignette_css: str,
    font_link: str,
    quote_font: str,
    text_color: str,
    accent_color: str,
    accent_underline_css: str,
    underline_svg: str,
    show_twig: bool = False,
    font_sizes: tuple[int, int, int] = (78, 64, 52),
) -> str:
    """Render shared paper-cardstock layout cleanly across sketchbook, parchment, and yellow themes."""
    quote_txt = slide.quote.strip()
    q_html = _highlight_html(quote_txt, slide.accent, "key-accent")
    font_px = _scale_font(quote_txt, large=font_sizes[0], medium=font_sizes[1], compact=font_sizes[2])
    badge_html = f'<div class="slide-num">{badge}</div>' if badge else ""
    twig_html = _TWIG_CORNER_SVG if show_twig else ""

    if is_ai_art:
        art_css = (
            f'.art-layer {{ position: absolute; left: 0; right: 0; top: 370px; bottom: 85px; '
            f'background: url("{art_uri}") center bottom / cover no-repeat; '
            f'mix-blend-mode: multiply; filter: contrast(1.26) brightness(1.09); '
            f'-webkit-mask-image: linear-gradient(to bottom, transparent 0%, transparent 10%, black 22%, black 100%); '
            f'mask-image: linear-gradient(to bottom, transparent 0%, transparent 10%, black 22%, black 100%); }}'
        )
        art_div = '<div class="art-layer"></div>'
    else:
        art_css = (
            f'.art-layer {{ position: absolute; left: 0; right: 0; top: 380px; bottom: 85px; '
            f'background: url("{art_uri}") center bottom / cover no-repeat; '
            f'mix-blend-mode: multiply; opacity: 0.92; }}'
        )
        art_div = '<div class="art-layer"></div>'

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8" />
<meta name="viewport" content="width=1080, initial-scale=1.0" />
{font_link}
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 1080px; height: 1920px; overflow: hidden; color: {text_color}; }}
  .card {{ position: relative; width: 1080px; height: 1920px; background: {bg_css}; }}
  .grain {{ position: absolute; inset: 0; background-image: url("{_PAPER_NOISE_URI}"); opacity: 0.55; pointer-events: none; }}
  .vignette {{ position: absolute; inset: 0; pointer-events: none; {vignette_css} }}
  {art_css}
  .top-text {{ position: absolute; top: 195px; left: 76px; right: 76px; text-align: center; z-index: 3; }}
  .slide-num {{ display: inline-block; margin-bottom: 14px; font-family: 'Lora', Georgia, serif; font-size: 24px; font-weight: 700; letter-spacing: 3px; color: {accent_color}; opacity: 0.9; }}
  .quote {{ font-family: {quote_font}; font-size: {font_px}px; line-height: 1.22; font-weight: 700; color: {text_color}; letter-spacing: 0.2px; }}
  .key-accent {{ color: {accent_color}; {accent_underline_css} }}
  .sig {{ position: absolute; left: 68px; bottom: 255px; z-index: 4; font-family: 'Caveat', 'Lora', cursive, serif; font-size: 32px; font-weight: 700; color: {text_color}; opacity: 0.72; }}
</style></head><body>
  <div class="card">
    <div class="grain"></div>
    {twig_html}
    {art_div}
    <div class="vignette"></div>
    <div class="top-text">
      {badge_html}
      <div class="quote">{q_html}</div>
      {underline_svg}
    </div>
    <div class="sig">{handle}</div>
  </div>
</body></html>"""


def build_card_html(
    config: AppConfig,
    slide: SlideContent,
    artwork_data_uri: str,
    accent_color: str = "#991B1B",
    layout_style: str = "saffron_editorial",
    svg_motif: str = "sunburst_peak",
    page_brand: str | None = None,
    is_ai_art: bool = False,
) -> str:
    """Render self-contained 1080x1920 HTML tuned cleanly to viral Facebook Reels reference aesthetics."""
    raw_brand, raw_mono, raw_handle = _derive_page_branding(config, page_brand)
    brand_label = html.escape(raw_brand)
    handle = html.escape(raw_handle)
    monogram = html.escape(raw_mono)
    badge = html.escape(slide.badge)

    if layout_style == "paper_sketch":
        return _tpl_paper_sketch(slide, artwork_data_uri, handle, badge, is_ai_art=is_ai_art)
    if layout_style in ("cartoon_metaphor", "vibrant_magazine"):
        return _tpl_electric_yellow_ink(slide, artwork_data_uri, handle, badge, is_ai_art=is_ai_art)
    if layout_style in ("sunrise_metaphor", "gold_spotlight"):
        return _tpl_sepia_story_noir(slide, artwork_data_uri, handle, badge)
    if layout_style in ("pastel_viral", "monochrome_alpha"):
        return _tpl_sky_horizon(slide, artwork_data_uri, brand_label, monogram, handle, badge)
    return _tpl_saffron_editorial(slide, artwork_data_uri, handle, badge, is_ai_art=is_ai_art)


def _tpl_paper_sketch(slide: SlideContent, art_uri: str, handle: str, badge: str, is_ai_art: bool = False) -> str:
    """Crisp off-white watercolor sketchbook + hanging botanical twig + handwritten crimson script."""
    return _render_paper_sketch_template(
        slide=slide,
        art_uri=art_uri,
        handle=handle,
        badge=badge,
        is_ai_art=is_ai_art,
        bg_css="radial-gradient(circle at 50% 44%, #fcfaf6 48%, #ebe5d8 100%)",
        vignette_css="box-shadow: inset 0 0 90px rgba(87, 83, 78, 0.14);",
        font_link='<link href="https://fonts.googleapis.com/css2?family=Caveat:wght@700&family=Lora:wght@600;700&family=Patrick+Hand&display=swap" rel="stylesheet" />',
        quote_font="'Caveat', 'Patrick Hand', cursive",
        text_color="#18181b",
        accent_color="#dc2626",
        accent_underline_css="text-decoration: underline; text-decoration-color: rgba(220,38,38,0.8); text-underline-offset: 8px; text-decoration-thickness: 4px;",
        underline_svg=_RED_SWOOSH_SVG,
        show_twig=True,
        font_sizes=(86, 72, 60),
    )


def _tpl_saffron_editorial(slide: SlideContent, art_uri: str, handle: str, badge: str, is_ai_art: bool = False) -> str:
    """Warm golden/kraft aged parchment ink illustration with burnt vignette & classic editorial serif."""
    use_kraft = (sum(ord(c) for c in slide.quote) % 2) == 1
    bg_css = (
        "radial-gradient(circle at 50% 42%, #e6bc7c 0%, #d29c56 64%, #b57b36 100%)"
        if use_kraft
        else "radial-gradient(circle at 50% 42%, #f9df8a 0%, #efc254 58%, #cf952c 100%)"
    )
    return _render_paper_sketch_template(
        slide=slide,
        art_uri=art_uri,
        handle=handle,
        badge=badge,
        is_ai_art=is_ai_art,
        bg_css=bg_css,
        vignette_css="box-shadow: inset 0 0 130px rgba(68, 38, 12, 0.34);",
        font_link='<link href="https://fonts.googleapis.com/css2?family=Caveat:wght@700&family=Playfair+Display:ital,wght@0,700;0,800;1,700&family=Lora:wght@600;700&display=swap" rel="stylesheet" />',
        quote_font="'Playfair Display', 'Lora', Georgia, serif",
        text_color="#16110d",
        accent_color="#991b1b",
        accent_underline_css="",
        underline_svg=_INK_SLASH_SVG,
        show_twig=False,
    )


def _tpl_electric_yellow_ink(slide: SlideContent, art_uri: str, handle: str, badge: str, is_ai_art: bool = False) -> str:
    """Electric canary yellow cardstock + bold high-contrast black/crimson serif + sharp ink drawing."""
    return _render_paper_sketch_template(
        slide=slide,
        art_uri=art_uri,
        handle=handle,
        badge=badge,
        is_ai_art=is_ai_art,
        bg_css="linear-gradient(170deg, #fef03b 0%, #facc15 68%, #eab308 100%)",
        vignette_css="box-shadow: inset 0 0 85px rgba(120, 80, 0, 0.16);",
        font_link='<link href="https://fonts.googleapis.com/css2?family=Caveat:wght@700&family=Playfair+Display:wght@700;800&family=Lora:wght@700&display=swap" rel="stylesheet" />',
        quote_font="'Playfair Display', 'Lora', Georgia, serif",
        text_color="#111111",
        accent_color="#991b1b",
        accent_underline_css="",
        underline_svg=_RED_SWOOSH_SVG,
        show_twig=False,
    )


def _tpl_sepia_story_noir(slide: SlideContent, art_uri: str, handle: str, badge: str) -> str:
    """Sepia anime-sketch storytelling card with clean warm parchment sky wash at top for dark ink serif."""
    quote_txt = slide.quote.strip()
    q_html = _highlight_html(quote_txt, slide.accent, "crimson")
    font_px = _scale_font(quote_txt, large=68, medium=56, compact=46)
    badge_html = f'<div class="slide-num">{badge}</div>' if badge else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8" />
<meta name="viewport" content="width=1080, initial-scale=1.0" />
<link href="https://fonts.googleapis.com/css2?family=Caveat:wght@700&family=Playfair+Display:ital,wght@0,700;0,800;1,700&family=Lora:wght@700&display=swap" rel="stylesheet" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: #dfd1b8; color: #19120c; }}
  .card {{ position: relative; width: 1080px; height: 1920px; background: #dfd1b8 url("{art_uri}") center bottom/cover no-repeat; }}
  .sky-wash {{ position: absolute; inset: 0; background: linear-gradient(to bottom, rgba(226,208,176,0.95) 0%, rgba(226,208,176,0.88) 25%, rgba(226,208,176,0.35) 39%, transparent 52%); }}
  .top-text {{ position: absolute; top: 145px; left: 82px; right: 82px; text-align: center; }}
  .slide-num {{ margin-bottom: 12px; font-family: 'Lora', serif; font-size: 22px; font-weight: 700; letter-spacing: 3px; color: #991b1b; }}
  .quote {{ font-family: 'Playfair Display', 'Lora', Georgia, serif; font-style: italic; font-size: {font_px}px; line-height: 1.24; font-weight: 800; color: #1a120b; text-shadow: 0 2px 14px rgba(238,224,198,0.85); }}
  .crimson {{ color: #991b1b; }}
  .sig {{ position: absolute; left: 68px; bottom: 235px; font-family: 'Caveat', cursive; font-size: 29px; font-weight: 700; color: rgba(255,255,255,0.78); text-shadow: 0 2px 10px rgba(0,0,0,0.85); }}
</style></head><body>
  <div class="card">
    <div class="sky-wash"></div>
    <div class="top-text">
      {badge_html}
      <div class="quote">{q_html}</div>
      {_INK_SLASH_SVG}
    </div>
    <div class="sig">{handle}</div>
  </div>
</body></html>"""


def _tpl_sky_horizon(
    slide: SlideContent,
    art_uri: str,
    brand: str,
    monogram: str,
    handle: str,
    badge: str,
) -> str:
    """Clean serene twilight horizon with open sky typography and zero heavy overlays."""
    quote_txt = slide.quote.strip()
    q_html = _highlight_html(quote_txt, slide.accent, "sky-accent")
    font_px = _scale_font(quote_txt, large=62, medium=52, compact=44)
    badge_html = f'<div class="slide-num">{badge}</div>' if badge else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8" />
<meta name="viewport" content="width=1080, initial-scale=1.0" />
<link href="https://fonts.googleapis.com/css2?family=Lora:wght@600;700&family=Inter:wght@500;600&display=swap" rel="stylesheet" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: #1e293b; color: #0f172a; }}
  .card {{ position: relative; width: 1080px; height: 1920px; background: #1e293b url("{art_uri}") center bottom/cover no-repeat; }}
  .mist {{ position: absolute; inset: 0; background: linear-gradient(to bottom, rgba(226,232,240,0.52) 0%, rgba(226,232,240,0.34) 36%, transparent 56%); }}
  .top-text {{ position: absolute; top: 230px; left: 86px; right: 86px; text-align: center; }}
  .slide-num {{ margin-bottom: 12px; font-family: 'Inter', sans-serif; font-size: 20px; font-weight: 600; letter-spacing: 3px; color: #0f172a; opacity: 0.85; }}
  .quote {{ font-family: 'Lora', 'Inter', Georgia, sans-serif; font-size: {font_px}px; line-height: 1.32; font-weight: 600; color: #0f172a; text-shadow: 0 2px 18px rgba(255,255,255,0.68); }}
  .sky-accent {{ color: #991b1b; }}
  .sig {{ position: absolute; left: 68px; bottom: 235px; font-family: 'Inter', sans-serif; font-size: 21px; font-weight: 600; letter-spacing: 1px; color: rgba(255,255,255,0.82); text-shadow: 0 2px 10px rgba(0,0,0,0.85); }}
</style></head><body>
  <div class="card">
    <div class="mist"></div>
    <div class="top-text">
      {badge_html}
      <div class="quote">{q_html}</div>
    </div>
    <div class="sig"><span>{monogram}</span> &middot; <span>{handle}</span></div>
  </div>
</body></html>"""


def _render_html_with_playwright(html_path: Path, image_path: Path, width: int, height: int) -> bool:
    """Render an HTML file to a JPEG image using headless Chromium via Playwright."""
    try:
        from playwright.sync_api import sync_playwright  # type: ignore
    except ImportError:
        return False

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
            page.goto(html_path.resolve().as_uri(), wait_until="load", timeout=25000)
            page.evaluate(
                "() => Promise.race([document.fonts ? document.fonts.ready : Promise.resolve(), new Promise(r => setTimeout(r, 4000))])"
            )
            page.screenshot(path=str(image_path), type="jpeg", quality=93)
        finally:
            browser.close()
    return image_path.exists() and image_path.stat().st_size > 10_000


def _render_fallback_with_pillow(
    config: AppConfig,
    slide: SlideContent,
    image_path: Path,
    accent_color: str,
) -> bool:
    """Render a clean parchment fallback card directly with Pillow when Playwright is unavailable."""
    try:
        from PIL import Image, ImageDraw, ImageFont  # type: ignore
    except ImportError:
        return False

    w, h = config.image_width, config.image_height
    img = Image.new("RGB", (w, h), (242, 203, 108))
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default()

    words = slide.quote.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) > 26 and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)

    y_pos = h // 4 - (len(lines) * 20)
    for line in lines:
        color = accent_color if slide.accent and slide.accent.lower() in line.lower() else "#16110d"
        draw.text((w // 2, y_pos), line, fill=color, anchor="mm", font=font)
        y_pos += 44

    img.save(image_path, format="JPEG", quality=92)
    return True


def render_slide_assets(
    config: AppConfig,
    slide: SlideContent,
    theme_meta: dict[str, Any],
    output_dir: Path,
    stem: str,
    seed: int,
    allow_remote_art: bool = True,
    page_brand: str | None = None,
    fast_tier: bool = False,
    fallback_ai_uri: str = "",
) -> dict[str, Any]:
    """Generate artwork + HTML + rendered JPEG image (when Chromium/Pillow is available)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    accent_color = str(theme_meta.get("accent", "#991B1B"))
    layout_style = str(theme_meta.get("layout_style", "saffron_editorial"))
    svg_motif = str(theme_meta.get("svg_motif", "sunburst_peak"))
    art_cache_path = output_dir / f"{stem}_art.jpg"
    art_uri, art_source = resolve_artwork_data_uri(
        config=config,
        theme_meta=theme_meta,
        seed=seed,
        allow_remote_art=allow_remote_art,
        cache_path=art_cache_path,
        prompt_override=slide.image_prompt,
        fast_tier=fast_tier,
        fallback_ai_uri=fallback_ai_uri,
    )

    html_content = build_card_html(
        config=config,
        slide=slide,
        artwork_data_uri=art_uri,
        accent_color=accent_color,
        layout_style=layout_style,
        svg_motif=svg_motif,
        page_brand=page_brand,
        is_ai_art=(art_source == "ai_image"),
    )
    html_path = output_dir / f"{stem}.html"
    html_path.write_text(html_content, encoding="utf-8")

    image_path = output_dir / f"{stem}.jpg"
    rendered_via = "html_only"
    if _render_html_with_playwright(html_path, image_path, config.image_width, config.image_height):
        rendered_via = "playwright_chromium"
    elif _render_fallback_with_pillow(config, slide, image_path, accent_color):
        rendered_via = "pillow_fallback"

    return {
        "html_path": html_path,
        "image_path": image_path if image_path.exists() else None,
        "art_uri": art_uri,
        "art_source": art_source,
        "layout_style": layout_style,
        "rendered_via": rendered_via,
    }
