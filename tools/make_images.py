#!/usr/bin/env python3
"""Dev-only. Renders the site's placeholder art (covers, kit flat-lays, host-sheet preview,
Open Graph cards) from HTML/SVG with headless Chrome, then writes WebP (on-page) and JPEG (OG).
Replace the output files with real party photos later. Not needed for deployment.

Usage: python3 tools/make_images.py
"""
import json, os, sys, pathlib
from playwright.sync_api import sync_playwright
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = ROOT / "src" / "fonts"
RAW = ROOT / "src" / "img" / "_raw"
IMG = ROOT / "src" / "img"
OG = ROOT / "src" / "og"
for d in (RAW, IMG, OG):
    d.mkdir(parents=True, exist_ok=True)

FONT_CSS = f"""
@font-face {{ font-family:'SE'; src:url('file://{FONTS}/special-elite-latin-400-normal.woff2'); }}
@font-face {{ font-family:'SS'; font-weight:400; src:url('file://{FONTS}/source-serif-4-latin-400-normal.woff2'); }}
@font-face {{ font-family:'SS'; font-weight:700; src:url('file://{FONTS}/source-serif-4-latin-700-normal.woff2'); }}
@font-face {{ font-family:'SS'; font-style:italic; font-weight:400; src:url('file://{FONTS}/source-serif-4-latin-400-italic.woff2'); }}
@font-face {{ font-family:'MC'; font-weight:700; src:url('file://{FONTS}/mountains-of-christmas-latin-700-normal.woff2'); }}
"""

PAPER_BG = ("background:#e9dfc8;background-image:url(\"data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' "
            "width='200' height='200'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='2'/>"
            "<feColorMatrix values='0 0 0 0 .35  0 0 0 0 .28  0 0 0 0 .16  0 0 0 .12 0'/></filter>"
            "<rect width='100%' height='100%' filter='url(%23n)'/></svg>\");")


def snow(n, w, h, seed=3, rmin=2, rmax=7, color="#fff", opacity=.8):
    import random
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        x, y, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(rmin, rmax)
        out.append(f"<circle cx='{x:.0f}' cy='{y:.0f}' r='{r:.1f}' fill='{color}' opacity='{rnd.uniform(.3, opacity):.2f}'/>")
    return "".join(out)


def flake(cx, cy, r, color="#fff", sw=3):
    parts = []
    for a in range(0, 180, 60):
        parts.append(f"<g transform='rotate({a} {cx} {cy})'><line x1='{cx}' y1='{cy-r}' x2='{cx}' y2='{cy+r}'/>"
                     f"<line x1='{cx-r*.25}' y1='{cy-r*.7}' x2='{cx}' y2='{cy-r*.45}'/><line x1='{cx+r*.25}' y1='{cy-r*.7}' x2='{cx}' y2='{cy-r*.45}'/>"
                     f"<line x1='{cx-r*.25}' y1='{cy+r*.7}' x2='{cx}' y2='{cy+r*.45}'/><line x1='{cx+r*.25}' y1='{cy+r*.7}' x2='{cx}' y2='{cy+r*.45}'/></g>")
    return f"<g stroke='{color}' stroke-width='{sw}' stroke-linecap='round' fill='none'>{''.join(parts)}</g>"


def pine(x, y, s, fill="#0c2a44"):
    return (f"<g transform='translate({x} {y}) scale({s})' fill='{fill}'>"
            "<polygon points='0,-120 40,-60 20,-60 55,0 25,0 70,70 -70,70 -25,0 -55,0 -20,-60 -40,-60'/>"
            "<rect x='-8' y='70' width='16' height='24'/></g>")


COVER_FROST = f"""<!doctype html><meta charset=utf-8><style>{FONT_CSS}
html,body{{margin:0}} body{{width:900px;height:1200px;overflow:hidden;position:relative;background:#0e2748}}
svg.bg{{position:absolute;inset:0}}
.t{{position:absolute;left:0;right:0;text-align:center;color:#fff}}
.t1{{top:110px;font:700 140px/0.92 'MC';text-shadow:0 4px 0 #0b1f3a}}
.t2{{top:392px;font:700 62px/1 'MC';color:#cfe0f3}}
.band{{position:absolute;left:34px;right:34px;bottom:34px;height:160px;background:rgba(10,29,56,.9)}}
.t3{{top:1040px;font:700 30px/1.3 'SS';letter-spacing:.2em;text-transform:uppercase;color:#e9f1fb}}
.t4{{top:1088px;font:400 26px/1.3 'SS';font-style:italic;color:#bcd2ea}}
.frame{{position:absolute;inset:34px;border:5px double #cfe0f3;opacity:.85}}
</style>
<svg class=bg viewBox='0 0 900 1200' width=900 height=1200>
 <defs><linearGradient id=sky x1=0 y1=0 x2=0 y2=1><stop offset=0 stop-color='#0a1d38'/><stop offset=.55 stop-color='#1f4e8c'/><stop offset=1 stop-color='#8fb3dc'/></linearGradient>
 <radialGradient id=glow cx=.5 cy=.5 r=.5><stop offset=0 stop-color='#ffd98a' stop-opacity='.9'/><stop offset=1 stop-color='#ffd98a' stop-opacity='0'/></radialGradient></defs>
 <rect width=900 height=1200 fill='url(#sky)'/>
 {snow(120, 900, 1000, 5)}
 {flake(130,520,34,'#e9f1fb')}{flake(770,470,44,'#e9f1fb')}{flake(690,640,26,'#e9f1fb')}{flake(210,700,22,'#e9f1fb')}
 <path d='M0 900 Q 200 820 420 880 T 900 850 L900 1200 L0 1200Z' fill='#e9f1fb'/>
 <path d='M0 960 Q 260 900 520 950 T 900 930 L900 1200 L0 1200Z' fill='#cfe0f3'/>
 {pine(120,860,1.1)}{pine(215,890,.8)}{pine(790,850,1.2)}{pine(700,885,.75)}
 <circle cx=450 cy=800 r=190 fill='url(#glow)'/>
 <g>
  <polygon points='260,860 450,640 640,860' fill='#16263d'/>
  <polygon points='250,868 450,632 650,868 632,868 450,656 268,868' fill='#e9f1fb'/>
  <rect x=290 y=855 width=320 height=150 fill='#2b1a14'/>
  <rect x=320 y=885 width=56 height=64 fill='#ffcf6b'/><rect x=412 y=885 width=56 height=64 fill='#ffcf6b'/><rect x=504 y=885 width=56 height=64 fill='#ffcf6b'/>
  <rect x=420 y=948 width=40 height=57 fill='#6b3b22'/>
  <rect x=430 y=744 width=40 height=50 fill='#ffcf6b'/>
  <rect x=545 y=650 width=34 height=70 fill='#2b1a14'/>
 </g>
 <path d='M0 1010 Q 300 960 600 1010 T 900 990 L900 1200 L0 1200Z' fill='#f4f8fc'/>
</svg>
<div class=band></div><div class=frame></div>
<div class='t t1'>Silent<br>Night</div>
<div class='t t2'>at Frostbrook Lodge</div>
<div class='t t3'>A Christmas Eve Murder Mystery</div>
<div class='t t4'>for 9 to 12 players</div>
"""

def candle(x, y):
    return (f"<g transform='translate({x} {y})'><rect x='-9' y='0' width='18' height='70' fill='#f5ecd2'/>"
            "<path d='M0 -34 C 14 -14 12 -2 0 -2 C -12 -2 -14 -14 0 -34Z' fill='#ffb347'/>"
            "<path d='M0 -22 C 6 -12 5 -6 0 -6 C -5 -6 -6 -12 0 -22Z' fill='#fff1b8'/></g>")

def bat(x, y, s, rot=0):
    return (f"<g transform='translate({x} {y}) rotate({rot}) scale({s})' fill='#12030a'>"
            "<path d='M0 0 C -10 -14 -34 -22 -62 -10 C -50 -6 -44 2 -40 12 C -30 2 -18 4 -8 14 C -4 8 4 8 8 14 "
            "C 18 4 30 2 40 12 C 44 2 50 -6 62 -10 C 34 -22 10 -14 0 0Z'/></g>")

COVER_GALA = f"""<!doctype html><meta charset=utf-8><style>{FONT_CSS}
html,body{{margin:0}} body{{width:900px;height:1200px;overflow:hidden;position:relative;background:#2a0409}}
svg.bg{{position:absolute;inset:0}}
.t{{position:absolute;left:0;right:0;text-align:center;color:#f5ecd2}}
.t1{{top:130px;font:700 58px/1 'SS';letter-spacing:.32em;text-transform:uppercase;color:#d9b45a}}
.t2{{top:215px;font:700 112px/1.02 'SS';letter-spacing:.02em;text-transform:uppercase}}
.t3{{top:1032px;font:700 28px/1.3 'SS';letter-spacing:.24em;text-transform:uppercase;color:#d9b45a}}
.t4{{top:1080px;font:400 26px/1.3 'SS';font-style:italic;color:#e5d3b0}}
.frame{{position:absolute;inset:34px;border:4px solid #c9a24b}}
.frame2{{position:absolute;inset:50px;border:1.5px solid #c9a24b;opacity:.7}}
</style>
<svg class=bg viewBox='0 0 900 1200' width=900 height=1200>
 <defs><radialGradient id=g cx=.5 cy=.38 r=.8><stop offset=0 stop-color='#7d1424'/><stop offset=.6 stop-color='#4a0a14'/><stop offset=1 stop-color='#1a0206'/></radialGradient>
 <radialGradient id=halo cx=.5 cy=.5 r=.5><stop offset=0 stop-color='#ffe9b0' stop-opacity='.35'/><stop offset=1 stop-color='#ffe9b0' stop-opacity='0'/></radialGradient></defs>
 <rect width=900 height=1200 fill='url(#g)'/>
 <circle cx=450 cy=640 r=250 fill='url(#halo)'/>
 <mask id=m><rect width=900 height=1200 fill='#fff'/><circle cx=500 cy=615 r=120 fill='#000'/></mask>
 <circle cx=450 cy=640 r=125 fill='#f4e7c4' mask='url(#m)'/>
 {bat(180,560,1.1,-8)}{bat(740,520,.9,10)}{bat(670,700,.55,-4)}{bat(250,700,.5,6)}
 <g fill='#c9a24b'>
  <rect x=432 y=900 width=36 height=110 rx='4'/><rect x=300 y=870 width=300 height=12 rx='6'/>
  <rect x=300 y=882 width=12 height='30'/><rect x=588 y=882 width=12 height='30'/>
  <rect x=388 y=1004 width=124 height=14 rx='6'/><rect x=360 y=1016 width=180 height=12 rx='6'/>
  <rect x=442 y=882 width=16 height='24'/>
 </g>
 {candle(306,810)}{candle(450,810)}{candle(594,810)}
</svg>
<div class=frame></div><div class=frame2></div>
<div class='t t1'>Blood at the</div>
<div class='t t2'>Crimson<br>Gala</div>
<div class='t t3'>A Vampire Murder Mystery</div>
<div class='t t4'>for 9 to 12 players</div>
"""


def booklet_card(title, sub, accent, rot, left, top, w=330, h=440, z=1):
    bars = "".join(f"<i style='display:block;height:11px;background:#1d1a16;margin:8px 0;width:{p}%'></i>" for p in (96, 88, 74))
    lines = "".join(f"<i style='display:block;height:7px;background:#cfc4aa;margin:9px 0;width:{p}%'></i>" for p in (100, 94, 98, 70, 100, 90, 60))
    return (f"<div style='position:absolute;left:{left}px;top:{top}px;width:{w}px;height:{h}px;background:#fffdf6;border:1px solid #cdbf9f;"
            f"box-shadow:0 14px 30px -12px rgba(0,0,0,.5);transform:rotate({rot}deg);z-index:{z};padding:26px;box-sizing:border-box;outline:3px double {accent};outline-offset:-12px'>"
            f"<div style=\"font:12px 'SE';letter-spacing:.16em;color:{accent};text-align:center\">CHARACTER BOOKLET</div>"
            f"<div style=\"font:26px/1.1 'SE';color:{accent};text-align:center;margin:8px 0 2px\">{title}</div>"
            f"<div style=\"font:italic 14px 'SS';color:#4a433a;text-align:center;margin-bottom:12px\">{sub}</div>"
            f"<div style=\"font:12px 'SE';letter-spacing:.14em;color:{accent};border-bottom:1px solid {accent};padding-bottom:2px\">YOUR STORY</div>{lines}"
            f"<div style=\"font:12px 'SE';letter-spacing:.14em;color:{accent};border-bottom:1px solid {accent};padding-bottom:2px;margin-top:10px\">YOUR SECRET</div>{bars}</div>")


def tag(left, top, rot, text="EXHIBIT"):
    return (f"<div style='position:absolute;left:{left}px;top:{top}px;transform:rotate({rot}deg);z-index:9'>"
            f"<div style=\"width:150px;height:84px;background:#f3e3b4;border:2px solid #7a5f1e;clip-path:polygon(18% 0,100% 0,100% 100%,18% 100%,0 50%);"
            f"display:grid;place-items:center;font:20px 'SE';color:#8f1d17;letter-spacing:.12em;padding-left:22px;box-sizing:border-box\">{text}</div></div>")


def sheet_card(left, top, rot, accent, w=300, h=400, z=1, label="HOST SHEET"):
    rows = "".join(f"<div style='display:flex;gap:8px;margin:9px 0'><i style='width:38px;height:9px;background:{accent};opacity:.8'></i><i style='flex:1;height:9px;background:#cfc4aa'></i></div>" for _ in range(11))
    return (f"<div style='position:absolute;left:{left}px;top:{top}px;width:{w}px;height:{h}px;background:#fffdf6;border:1px solid #cdbf9f;"
            f"box-shadow:0 12px 26px -12px rgba(0,0,0,.5);transform:rotate({rot}deg);z-index:{z};padding:22px;box-sizing:border-box'>"
            f"<div style=\"font:22px 'SE';color:{accent}\">{label}</div><div style=\"font:italic 13px 'SS';color:#4a433a;margin-bottom:10px\">For your player count</div>{rows}</div>")


HERO_KIT = f"""<!doctype html><meta charset=utf-8><style>{FONT_CSS} html,body{{margin:0}} body{{width:1200px;height:900px;position:relative;overflow:hidden;{PAPER_BG}}}</style>
{sheet_card(80, 90, -7, '#6b0f1a', 330, 440, 1)}
{booklet_card('Countess', 'A character, one page', '#6b0f1a', -4, 230, 170, 340, 450, 2)}
{booklet_card('Dr. Kessler', 'A character, one page', '#1f4e8c', 5, 520, 130, 340, 450, 3)}
{booklet_card('Felix', 'A character, one page', '#6b0f1a', -2, 790, 190, 340, 450, 4)}
{tag(160, 620, -9, 'CLUE')}
<div style="position:absolute;left:420px;top:640px;width:420px;height:150px;background:#d7c79d;border:1px solid #a99868;box-shadow:0 10px 20px -10px rgba(0,0,0,.5);transform:rotate(2deg);z-index:6">
 <div style="position:absolute;inset:0;background:linear-gradient(160deg,transparent 49.5%,#a99868 50%,transparent 50.5%),linear-gradient(20deg,transparent 49.5%,#a99868 50%,transparent 50.5%)"></div>
 <div style="position:absolute;left:50%;top:44px;transform:translateX(-50%);font:22px 'SE';color:#8f1d17;border:3px double #8f1d17;padding:2px 12px;letter-spacing:.14em">HOST GUIDE</div></div>
{tag(900, 650, 7, 'SECRET')}
"""

def kit_flat(accent, accent2, name):
    return f"""<!doctype html><meta charset=utf-8><style>{FONT_CSS} html,body{{margin:0}} body{{width:1000px;height:1000px;position:relative;overflow:hidden;{PAPER_BG}}}</style>
{sheet_card(60, 120, -6, accent, 300, 400, 1, 'HOST SHEET')}
{sheet_card(140, 170, -2, accent, 300, 400, 2, 'HOST SHEET')}
{booklet_card('Character', 'one page each', accent, 4, 430, 90, 340, 450, 3)}
{booklet_card('Character', 'one page each', accent2, -3, 560, 250, 340, 450, 4)}
<div style="position:absolute;left:80px;top:640px;width:380px;height:250px;background:{accent};color:#fff;z-index:5;transform:rotate(-3deg);box-shadow:0 14px 28px -12px rgba(0,0,0,.55);padding:30px;box-sizing:border-box">
 <div style="font:15px 'SE';letter-spacing:.2em;opacity:.85">HOST GUIDE</div>
 <div style="font:34px/1.1 'SE';margin-top:14px">{name}</div>
 <div style="font:italic 18px 'SS';margin-top:14px;opacity:.9">Read aloud. Run the night.</div></div>
{tag(760, 760, 6, 'READ ME')}
"""


HOSTSHEET = f"""<!doctype html><meta charset=utf-8><style>{FONT_CSS} html,body{{margin:0}} body{{width:850px;height:1100px;position:relative;overflow:hidden;background:#fffdf6}}
.b{{position:absolute;left:60px;right:60px;border-bottom:3px solid #1d1a16}}
.row{{display:flex;gap:16px;margin:0 0 20px}} .row i{{display:block;height:15px;background:#1d1a16;opacity:.18;border-radius:2px}}
.k{{width:120px;flex:none;background:#6b0f1a!important;opacity:.55!important}}
</style>
<div style="padding:70px 60px">
 <div style="font:50px 'SE';color:#6b0f1a">HOST SHEET</div>
 <div style="font:italic 24px 'SS';color:#4a433a;margin:6px 0 30px">One page for your exact player count. Text blurred in this preview.</div>
 <div style="border-top:3px solid #1d1a16;padding-top:26px">
  {''.join("<div class=row><i class=k></i><i style='flex:1'></i></div>" for _ in range(6))}
 </div>
 <div style="font:26px 'SE';color:#6b0f1a;margin:26px 0 16px;border-bottom:1px solid #6b0f1a;padding-bottom:6px">WHO PLAYS, WHO YOU VOICE</div>
 {''.join("<div class=row><i style='width:180px'></i><i style='flex:1'></i></div>" for _ in range(5))}
 <div style="font:26px 'SE';color:#6b0f1a;margin:26px 0 16px;border-bottom:1px solid #6b0f1a;padding-bottom:6px">WHAT YOU READ, AND WHEN</div>
 {''.join("<div class=row><i style='width:90px'></i><i style='flex:1'></i><i style='width:120px'></i></div>" for _ in range(7))}
</div>
<div style="position:absolute;inset:0;backdrop-filter:blur(1.5px)"></div>
"""

OG_TPL = f"""<!doctype html><meta charset=utf-8><style>{FONT_CSS}
html,body{{margin:0}} body{{width:1200px;height:630px;position:relative;overflow:hidden;{PAPER_BG}}}
.bar{{position:absolute;left:0;top:0;bottom:0;width:26px;background:__ACCENT__}}
.k{{position:absolute;left:84px;top:70px;font:26px 'SE';letter-spacing:.16em;text-transform:uppercase;color:__ACCENT__}}
.h{{position:absolute;left:84px;top:130px;width:__TW__px;font:__FS__px/1.08 'SE';color:#1d1a16}}
.brand{{position:absolute;left:84px;bottom:54px;font:28px 'SE';letter-spacing:.1em;text-transform:uppercase;color:#1d1a16;display:flex;align-items:center;gap:14px}}
.brand svg{{width:44px;height:44px}}
.url{{position:absolute;right:70px;bottom:58px;font:italic 24px 'SS';color:#4a433a}}
.art{{position:absolute;right:70px;top:60px;height:510px;box-shadow:0 18px 36px -14px rgba(0,0,0,.6);border:1px solid #cdbf9f;__ARTDISPLAY__}}
.stamp{{position:absolute;right:90px;top:200px;font:34px 'SE';letter-spacing:.14em;color:#b3261e;border:5px double #b3261e;padding:12px 22px;transform:rotate(-6deg);text-transform:uppercase;__STAMPDISPLAY__}}
</style>
<div class=bar></div>
<div class=k>__KICKER__</div>
<div class=h>__TITLE__</div>
<img class=art src='file://__ART__'>
<div class=stamp>__STAMP__</div>
<div class=brand><svg viewBox='0 0 48 48'><circle cx='24' cy='24' r='20' fill='none' stroke='#b3261e' stroke-width='4'/><circle cx='24' cy='20' r='5' fill='#b3261e'/><path d='M21 24h6l3 12h-12z' fill='#b3261e'/></svg>Murder Mystery Vault</div>
<div class=url>murdermysteryvault.com</div>
"""


def render(page, html, out_png, w, h, scale=1):
    page.set_viewport_size({"width": w, "height": h})
    tmp = RAW / "_tmp.html"
    tmp.write_text(html, encoding="utf-8")
    page.goto(f"file://{tmp}")
    page.wait_for_timeout(250)
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(150)
    page.screenshot(path=str(out_png), clip={"x": 0, "y": 0, "width": w, "height": h})


def to_webp(png, name, widths):
    im = Image.open(png).convert("RGB")
    for wd in widths:
        h = round(im.height * wd / im.width)
        r = im.resize((wd, h), Image.LANCZOS)
        suffix = "" if wd == widths[0] else f"-{wd}"
        r.save(IMG / f"{name}{suffix}.webp", "WEBP", quality=82, method=6)
        print("wrote", f"{name}{suffix}.webp", r.size, (IMG / f"{name}{suffix}.webp").stat().st_size // 1024, "KB")


def main():
    pages = json.loads((ROOT / "tools" / "og_pages.json").read_text()) if (ROOT / "tools" / "og_pages.json").exists() else []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--allow-file-access-from-files"])
        pg = b.new_page()
        jobs = [
            ("cover-frostbrook", COVER_FROST, 900, 1200, [900, 450]),
            ("cover-crimson", COVER_GALA, 900, 1200, [900, 450]),
            ("hero-kit", HERO_KIT, 1200, 900, [1200, 600]),
            ("kit-frostbrook", kit_flat('#1f4e8c', '#163a6a', 'Silent Night at Frostbrook Lodge'), 1000, 1000, [1000, 500]),
            ("kit-crimson", kit_flat('#6b0f1a', '#4d0a13', 'Blood at the Crimson Gala'), 1000, 1000, [1000, 500]),
            ("host-sheet-preview", HOSTSHEET, 850, 1100, [850, 425]),
        ]
        for name, html, w, h, widths in jobs:
            png = RAW / f"{name}.png"
            render(pg, html, png, w, h)
            to_webp(png, name, widths)

        # bundle image: both covers overlapped
        a = Image.open(RAW / "cover-frostbrook.png").convert("RGB").resize((540, 720), Image.LANCZOS)
        c = Image.open(RAW / "cover-crimson.png").convert("RGB").resize((540, 720), Image.LANCZOS)
        canvas = Image.new("RGB", (1000, 800), (234, 223, 200))
        from PIL import ImageFilter
        for im, x, y in ((a, 40, 60), (c, 420, 20)):
            sh = Image.new("RGBA", (im.width + 60, im.height + 60), (0, 0, 0, 0))
            sh.paste((0, 0, 0, 110), (30, 36, im.width + 30, im.height + 36))
            sh = sh.filter(ImageFilter.GaussianBlur(14))
            canvas.paste(sh, (x - 30, y - 24), sh)
            canvas.paste(im, (x, y))
        canvas.save(RAW / "bundle.png")
        to_webp(RAW / "bundle.png", "bundle", [1000, 500])

        # Open Graph cards (JPEG: some platforms still mishandle WebP in og:image)
        art_for = {"frost": RAW / "cover-frostbrook.png", "gala": RAW / "cover-crimson.png", "bundle": RAW / "bundle.png", "kit": RAW / "hero-kit.png"}
        for pgdef in pages:
            art = art_for.get(pgdef.get("art"))
            accent = {"frost": "#1f4e8c", "gala": "#6b0f1a"}.get(pgdef.get("art"), "#b3261e")
            title = pgdef["title"]
            fs = 78 if len(title) <= 28 else 64 if len(title) <= 46 else 54
            tw = 640 if art else 1030
            html = (OG_TPL.replace("__ACCENT__", accent).replace("__KICKER__", pgdef.get("kicker", "")).replace("__TITLE__", title)
                    .replace("__FS__", str(fs)).replace("__TW__", str(tw))
                    .replace("__ART__", str(art) if art else "").replace("__ARTDISPLAY__", "" if art else "display:none;")
                    .replace("__STAMP__", pgdef.get("stamp", "")).replace("__STAMPDISPLAY__", "" if (pgdef.get("stamp") and not art) else "display:none;"))
            png = RAW / "_og.png"
            render(pg, html, png, 1200, 630)
            Image.open(png).convert("RGB").save(OG / f"{pgdef['slug']}.jpg", "JPEG", quality=84, optimize=True)
            print("og", pgdef["slug"])
        b.close()


if __name__ == "__main__":
    main()
