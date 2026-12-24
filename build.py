#!/usr/bin/env python3
"""Murder Mystery Vault static site builder. Python 3 standard library only.

    python3 build.py            build into ./public
    python3 build.py --strict   also exit non-zero on any lint warning

Reads site.config.json and src/pages/*.html. Each page file starts with a
<!--META { json } META--> block, then the body HTML. Writes public/ (what Cloudflare Pages serves).
"""
import datetime, hashlib, html, json, pathlib, re, shlex, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parent
SRC = ROOT / "src"
OUT = ROOT / "public"
CFG = json.loads((ROOT / "site.config.json").read_text(encoding="utf-8"))
SITE = CFG["site"]
URL = SITE["url"].rstrip("/")
TODAY = datetime.date.today().isoformat()
STRICT = "--strict" in sys.argv
WARN = []
FAIL = []

P = CFG["prices"]
SINGLE = f"${P['single']}"
BUNDLE = f"${P['bundle']}"
SAVE = f"${2 * P['single'] - P['bundle']}"
FROST_BUY = CFG["frostbrook_status"] == "buy"
CHK = CFG["checkout"]


def esc(s):
    return html.escape(s, quote=True)


def warn(msg):
    WARN.append(msg)


# ---------------------------------------------------------------- components
def img(name, alt, w, h, eager=False, sizes="100vw", cls=""):
    variants = sorted(SRC.glob(f"img/{name}-*.webp"))
    srcset = []
    for v in variants:
        m = re.search(rf"{re.escape(name)}-(\d+)\.webp$", v.name)
        if m:
            srcset.append((int(m.group(1)), v.name))
    srcset.append((w, f"{name}.webp"))
    srcset = ", ".join(f"/assets/img/{n} {wd}w" for wd, n in sorted(srcset))
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    c = f' class="{cls}"' if cls else ""
    return (f'<img src="/assets/img/{name}.webp" srcset="{srcset}" sizes="{sizes}" width="{w}" height="{h}" '
            f'alt="{esc(alt)}" {load}{c}>')


def form_hidden(list_name):
    return (f'<input class="hp" type="text" name="company" tabindex="-1" autocomplete="off" aria-hidden="true">'
            f'<input type="hidden" name="list" value="{list_name}">'
            f'<input type="hidden" name="redirect" value="{URL}{CFG["forms"]["thanks_url"]}">')


def notify_form(idp="nf"):
    return f"""<form class="form" id="notify" action="{esc(CFG['forms']['notify_action'])}" method="post">
  <label for="{idp}-email">Email me when it goes on sale</label>
  <input type="email" id="{idp}-email" name="email" required autocomplete="email" placeholder="you@example.com">
  {form_hidden('frostbrook-notify')}
  <button class="btn btn--block" type="submit" data-cta="notify-frostbrook">Notify me</button>
  <p class="fine">One email when it's ready. Nothing else. Unsubscribe any time.</p>
</form>"""


def sample_form(idp="sf", dark=False):
    return f"""<form class="form" id="sample" action="{esc(CFG['forms']['sample_action'])}" method="post">
  <label for="{idp}-email">Where should we send it?</label>
  <input type="email" id="{idp}-email" name="email" required autocomplete="email" placeholder="you@example.com">
  {form_hidden('free-sample')}
  <button class="btn btn--block" type="submit" data-cta="free-sample">Send me the free sample</button>
  <p class="fine">You get the sample page and the checklist, then a few short emails about hosting. Unsubscribe any time. See the <a href="/privacy/">privacy policy</a>.</p>
</form>"""


def buy_btn(key, label=None, cta=None, block=True):
    price = SINGLE
    href = CHK["crimson_gala"] if key == "gala" else CHK["frostbrook"]
    name = "crimson-gala" if key == "gala" else "frostbrook"
    cls = "btn btn--block" if block else "btn"
    return (f'<a class="{cls}" data-cta="buy-{name}" href="{esc(href)}" rel="nofollow noopener">'
            f'{label or "Get my kit, " + price}</a>')


def frost_action():
    return buy_btn("frost") if FROST_BUY else notify_form()


def sticky(key):
    if key == "gala":
        title, sub, btn = "Blood at the Crimson Gala", f"{SINGLE} · Instant PDF download", buy_btn("gala", "Get my kit", block=False)
        cls = ""
    elif FROST_BUY:
        title, sub, btn = "Silent Night at Frostbrook", f"{SINGLE} · Instant PDF download", buy_btn("frost", "Get my kit", block=False)
    else:
        title, sub = "Silent Night at Frostbrook", "Coming soon"
        btn = '<a class="btn" href="#notify" data-cta="notify-sticky">Notify me</a>'
    return (f'<div class="sticky-bar" role="region" aria-label="Buy"><div class="t">{title}<small>{sub}</small></div>{btn}</div>')


PRODUCTS = {
    "frost": dict(path="/christmas-murder-mystery-game/", name="Silent Night at Frostbrook Lodge",
                  tag="A Christmas Eve murder mystery at a snowed-in ski lodge.", img="cover-frostbrook", theme="theme-frost",
                  meta=["9 to 12 players", "About 2.5 hours"]),
    "gala": dict(path="/halloween-murder-mystery-party/", name="Blood at the Crimson Gala",
                 tag="A vampire murder mystery for Halloween, or any dark night.", img="cover-crimson", theme="theme-gala",
                 meta=["9 to 12 players", "2.5 to 3 hours"]),
}


def product_card(key, headline_tag="h3"):
    d = PRODUCTS[key]
    soon = key == "frost" and not FROST_BUY
    price_html = ('<span class="badge badge--soon">Coming soon</span>' if soon else f'<span class="price">{SINGLE}</span>')
    cta_html = (f'<a class="btn" href="{d["path"]}">See the guide</a>' if soon
                else buy_btn(key, "Get my kit", block=False))
    alt = f"Placeholder cover art for {d['name']}"
    metas = "".join(f"<li>{m}</li>" for m in d["meta"])
    return f"""<article class="card product-card {d['theme']}">
  <a class="media" href="{d['path']}" tabindex="-1" aria-hidden="true">{img(d['img'], alt, 900, 1200, sizes="(min-width:900px) 300px, 60vw")}</a>
  <div class="body">
    <{headline_tag}><a href="{d['path']}">{d['name']}</a></{headline_tag}>
    <p>{d['tag']}</p>
    <ul class="meta">{metas}<li>Digital PDF kit</li></ul>
    <div class="price-row">{price_html}{cta_html}</div>
  </div>
</article>"""


def bundle_card():
    alt = "Placeholder cover art for both guides together"
    if FROST_BUY:
        action = f'<a class="btn" data-cta="buy-bundle" href="{esc(CHK["bundle"])}" rel="nofollow noopener">Buy both, {BUNDLE}</a>'
        note = ""
    else:
        action = '<a class="btn" href="/christmas-murder-mystery-game/#notify">Get notified</a>'
        note = '<p class="small muted">The bundle opens when Silent Night at Frostbrook Lodge goes on sale.</p>'
    badge = f'<span class="badge badge--save">Save {SAVE}</span>' if FROST_BUY else '<span class="badge badge--soon">Opens with Frostbrook</span>'
    return f"""<article class="card product-card">
  <div class="media">{img('bundle', alt, 1000, 800, sizes="(min-width:900px) 300px, 80vw")}</div>
  <div class="body">
    <h3>Both guides, one bundle</h3>
    <p>Silent Night at Frostbrook Lodge and Blood at the Crimson Gala. Host one at Halloween and one at Christmas.</p>
    {badge}
    <div class="price-row"><span class="price"><s>${2 * P['single']}</s>{BUNDLE}</span>{action}</div>
    {note}
  </div>
</article>"""


def tokens(extra=None):
    t = {
        "price_single": SINGLE, "price_bundle": BUNDLE, "bundle_save": SAVE, "bundle_sum": f"${2 * P['single']}",
        "email": SITE["email"], "site_name": SITE["name"], "url": URL, "provider": CFG["checkout"]["provider"],
        "frost_action": frost_action(), "frost_sticky": sticky("frost"), "gala_sticky": sticky("gala"),
        "gala_buy": buy_btn("gala"), "gala_buy_inline": buy_btn("gala", block=False),
        "frost_buy_inline": buy_btn("frost", block=False) if FROST_BUY else '<a class="btn" href="/christmas-murder-mystery-game/#notify">Notify me</a>',
        "frost_card": product_card("frost"), "gala_card": product_card("gala"), "bundle_card": bundle_card(),
        "sample_form": sample_form(), "notify_form": notify_form("nf2"),
        "frost_tested": "Tested with" if FROST_BUY else "Built for",
        "frost_price_or_soon": SINGLE if FROST_BUY else "Coming soon",
        "frost_price_block": f'<span class="price">{SINGLE}</span>' if FROST_BUY else "",
        "frost_badge": "" if FROST_BUY else '<span class="badge badge--soon">Coming soon</span>',
        "frost_notice": "" if FROST_BUY else ('<p class="notice">The kit is written. We are finishing a hosted playtest before it goes on sale. '
                                              'Leave your email and we will tell you the day it opens.</p>'),
        "frost_sheet_note": "",
        "year": str(datetime.date.today().year),
    }
    if extra:
        t.update(extra)
    return t


IMG_RE = re.compile(r"\{\{img ([^}]+)\}\}")


def render_imgs(s):
    def repl(m):
        parts = shlex.split(m.group(1))
        name, kw = parts[0], {}
        for p in parts[1:]:
            if "=" in p:
                k, v = p.split("=", 1)
                kw[k] = v
            else:
                kw[p] = True
        return img(name, kw.get("alt", ""), int(kw["w"]), int(kw["h"]), eager=bool(kw.get("eager")),
                   sizes=kw.get("sizes", "100vw"), cls=kw.get("class", ""))
    return IMG_RE.sub(repl, s)


def fill(s, t):
    s = render_imgs(s)
    return re.sub(r"\{\{(\w+)\}\}", lambda m: t.get(m.group(1), m.group(0)), s)


# ---------------------------------------------------------------- layout
NAV = [("/shop/", "Shop", True), ("/whats-in-a-kit/", "What's in a kit", False), ("/free-sample/", "Free sample", False),
       ("/blog/", "Hosting guides", False), ("/faq/", "FAQ", False)]

BRAND_SVG = ('<svg viewBox="0 0 48 48" aria-hidden="true" focusable="false"><circle cx="24" cy="24" r="20" fill="none" '
             'stroke="#b3261e" stroke-width="4"/><circle cx="24" cy="20" r="5" fill="#b3261e"/><path d="M21 24h6l3 12h-12z" fill="#b3261e"/></svg>')

INLINE_JS = "document.documentElement.className+=' js';"
INLINE_JS_HASH = "sha256-" + __import__("base64").b64encode(hashlib.sha256(INLINE_JS.encode()).digest()).decode()


def asset_hash(rel):
    return hashlib.md5((SRC / rel).read_bytes()).hexdigest()[:8]


CSS_V = asset_hash("css/main.css")
JS_V = asset_hash("js/main.js")


def header(path):
    items = []
    product_paths = (PRODUCTS["frost"]["path"], PRODUCTS["gala"]["path"])
    for href, label, cta in NAV:
        cur_ok = path == href or (href != "/" and path.startswith(href)) or (href == "/shop/" and path in product_paths)
        cur = ' aria-current="page"' if cur_ok else ""
        cls = ' class="nav-cta"' if cta else ""
        items.append(f'<li{cls}><a href="{href}"{cur}>{label}</a></li>')
    burger = ('<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M3 6h18M3 12h18M3 18h18" fill="none" '
              'stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>')
    return (f'<header class="site-header"><div class="wrap"><a class="brand" href="/">{BRAND_SVG}<span>Murder Mystery Vault</span></a>'
            f'<a class="nav-shop" href="/shop/">Shop</a>'
            f'<button class="menu-btn" type="button" aria-expanded="false" aria-controls="site-nav" aria-label="Menu">{burger}</button>'
            f'<nav id="site-nav" aria-label="Main"><ul class="nav">{"".join(items)}</ul></nav></div></header>')


def footer():
    return f"""<footer class="site-footer"><div class="wrap">
<div class="cols">
 <div><h2>Murder Mystery Vault</h2><p>Original murder mystery party kits, sold as PDFs you print at home. Every story, character and name is our own. No licensed worlds.</p>
 <p><a href="mailto:{SITE['email']}">{SITE['email']}</a></p></div>
 <div><h2>Kits</h2><ul>
  <li><a href="/shop/">Shop all kits</a></li>
  <li><a href="/christmas-murder-mystery-game/">Silent Night at Frostbrook Lodge</a></li>
  <li><a href="/halloween-murder-mystery-party/">Blood at the Crimson Gala</a></li>
  <li><a href="/whats-in-a-kit/">What's in a kit</a></li>
  <li><a href="/free-sample/">Free sample</a></li></ul></div>
 <div><h2>Help</h2><ul>
  <li><a href="/blog/">Hosting guides</a></li><li><a href="/faq/">FAQ</a></li><li><a href="/about/">About</a></li><li><a href="/contact/">Contact</a></li>
  <li><a href="/terms/">Terms of sale</a></li><li><a href="/refund-policy/">Refund policy</a></li><li><a href="/privacy/">Privacy</a></li><li><a href="/license/">License</a></li></ul></div>
</div>
<p class="fine">&copy; {datetime.date.today().year} Murder Mystery Vault. Murder Mystery Vault is an independent publisher and is not affiliated with any film, game or brand.</p>
</div></footer>"""


def crumbs_html(items):
    if not items:
        return ""
    parts = []
    for i, (name, href) in enumerate(items):
        if i == len(items) - 1:
            parts.append(f'<span aria-current="page">{esc(name)}</span>')
        else:
            parts.append(f'<a href="{href}">{esc(name)}</a>')
    return f'<nav class="crumbs wrap" aria-label="Breadcrumb">{" / ".join(parts)}</nav>'


def faq_pairs(body):
    pairs = []
    for m in re.finditer(r'<details class="faq">\s*<summary>(.*?)</summary>\s*<div class="a">(.*?)</div>\s*</details>', body, re.S):
        q = re.sub(r"<[^>]+>", "", m.group(1)).strip()
        a = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(2))).strip()
        pairs.append((html.unescape(q), html.unescape(a)))
    return pairs


def abs_url(path):
    return URL + path


def schema_blocks(meta, body):
    out = []
    path = meta["path"]
    kinds = meta.get("schema", [])
    org = {"@type": "Organization", "name": SITE["name"], "url": URL + "/", "email": SITE["email"],
           "logo": URL + "/favicon.svg"}
    if "home" in kinds:
        out.append({"@context": "https://schema.org", "@graph": [
            {**org, "@id": URL + "/#org"},
            {"@type": "WebSite", "@id": URL + "/#site", "url": URL + "/", "name": SITE["name"], "publisher": {"@id": URL + "/#org"}}]})
    crumbs = meta.get("breadcrumb")
    if crumbs:
        items = [{"@type": "ListItem", "position": i + 1, "name": n, "item": abs_url(h)} for i, (n, h) in enumerate(crumbs)]
        out.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items})
    if "product" in kinds:
        pr = meta["product"]
        d = {"@context": "https://schema.org", "@type": "Product", "name": pr["name"], "description": meta["description"],
             "image": [abs_url(f"/assets/img/{pr['image']}.webp")], "sku": pr["sku"], "category": "Murder mystery party game (digital PDF)",
             "brand": {"@type": "Brand", "name": SITE["name"]}, "url": abs_url(path)}
        sellable = pr.get("always_on") or FROST_BUY
        if sellable:
            d["offers"] = {"@type": "Offer", "price": f"{P['single']:.2f}", "priceCurrency": P["currency"],
                           "availability": "https://schema.org/InStock", "url": abs_url(path),
                           "seller": {"@type": "Organization", "name": SITE["name"]}}
        out.append(d)
    if "itemlist" in kinds:
        out.append({"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "url": abs_url("/halloween-murder-mystery-party/"), "name": "Blood at the Crimson Gala"},
            {"@type": "ListItem", "position": 2, "url": abs_url("/christmas-murder-mystery-game/"), "name": "Silent Night at Frostbrook Lodge"}]})
    if "article" in kinds:
        out.append({"@context": "https://schema.org", "@type": "BlogPosting", "headline": meta["h1"] if len(meta["h1"]) <= 110 else meta["title"],
                    "description": meta["description"], "datePublished": meta["published"], "dateModified": meta.get("modified", meta["published"]),
                    "image": [abs_url(f"/assets/og/{meta['og']}.jpg")], "author": org, "publisher": org,
                    "mainEntityOfPage": abs_url(path)})
    if meta.get("faq_schema"):
        pairs = faq_pairs(body)
        if pairs:
            out.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in pairs]})
    return "".join(f'<script type="application/ld+json">{json.dumps(b, ensure_ascii=False, separators=(",", ":"))}</script>' for b in out)


def page_html(meta, body):
    path = meta["path"]
    canon = abs_url(path)
    robots = meta.get("robots", "index")
    if not SITE["allow_indexing"]:
        robots_meta = "noindex, nofollow"
    else:
        robots_meta = "noindex, follow" if robots == "noindex" else "index, follow, max-image-preview:large"
    og_img = abs_url(f"/assets/og/{meta['og']}.jpg") if meta.get("og") else ""
    og_type = "article" if "article" in meta.get("schema", []) else "website"
    analytics = ""
    tok = CFG["analytics"].get("cloudflare_web_analytics_token", "")
    if tok:
        analytics = f'<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon=\'{{"token": "{esc(tok)}"}}\'></script>'
    body_cls = (meta.get("body_class", "") + (" has-sticky" if meta.get("sticky") else "")).strip()
    sticky_html = ""
    if meta.get("sticky") == "frost":
        sticky_html = sticky("frost")
    elif meta.get("sticky") == "gala":
        sticky_html = sticky("gala")
    draft = '<div class="draft-banner" role="note">Draft, pending attorney review. Not final legal text.</div>' if meta.get("draft") else ""
    og_tags = ""
    if og_img:
        og_tags = (f'<meta property="og:image" content="{og_img}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
                   f'<meta property="og:image:alt" content="{esc(meta.get("og_alt", meta["title"]))}"><meta name="twitter:image" content="{og_img}">')
    published = ""
    if og_type == "article":
        published = f'<meta property="article:published_time" content="{meta["published"]}">'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(meta['title'])}</title>
<meta name="description" content="{esc(meta['description'])}">
<link rel="canonical" href="{canon}">
<meta name="robots" content="{robots_meta}">
<meta name="theme-color" content="#f3ecdd">
<meta property="og:site_name" content="{SITE['name']}">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(meta.get('og_title_full', meta['title']))}">
<meta property="og:description" content="{esc(meta['description'])}">
<meta property="og:url" content="{canon}">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary_large_image">
{og_tags}{published}
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="preload" href="/assets/fonts/source-serif-4-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/special-elite-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/css/main.css?v={CSS_V}">
<script>{INLINE_JS}</script>
{schema_blocks(meta, body)}
</head>
<body class="{body_cls}">
<a class="skip" href="#main">Skip to content</a>
{draft}
{header(path)}
{crumbs_html(meta.get('breadcrumb') if len(meta.get('breadcrumb', [])) > 1 else None)}
<main id="main">
{body}
</main>
{footer()}
{sticky_html}
<script src="/assets/js/main.js?v={JS_V}" defer></script>
{analytics}
</body>
</html>
"""


# ---------------------------------------------------------------- lint
BANNED = ["delve", "dive into", "navigate", "underscore", "bolster", "foster", "harness", "leverage", "unpack", "shed light",
          "pave the way", "pivotal", "groundbreaking", "cutting-edge", "transformative", "game-changing", "innovative", "robust",
          "comprehensive", "seamless", "intricate", "nuanced", "vibrant", "multifaceted", "holistic", "testament", "landscape", "realm"]
BANNED_PHRASES = [r"in today'?s", r"it'?s (important|worth) (to )?not", r"one of the most (important|significant|crucial)",
                  r"when it comes to", r"at its core", r"at the end of the day", r"this is where \w+ comes in", r"let'?s break it down",
                  r"plays a crucial role", r"it cannot be overstated", r"not only .{1,60}, but", r"it'?s not just .{1,60}[,.;:] it'?s",
                  r"this isn'?t about .{1,50}\. it'?s about"]


def visible_text(doc):
    doc = re.sub(r"<script.*?</script>|<style.*?</style>", " ", doc, flags=re.S)
    doc = re.sub(r"<[^>]+>", " ", doc)
    return html.unescape(re.sub(r"\s+", " ", doc))


def lint_page(meta, final):
    path = meta["path"]
    txt = visible_text(final)
    low = txt.lower()
    for w in BANNED:
        if re.search(rf"\b{re.escape(w)}", low):
            warn(f"{path}: banned word '{w}'")
    for pat in BANNED_PHRASES:
        if re.search(pat, low):
            warn(f"{path}: banned phrase /{pat}/")
    if "\u2014" in txt or "\u2013" in txt:
        warn(f"{path}: em/en dash in copy")
    if "\u2014" in final or "\u2013" in final:
        FAIL.append(f"{path}: em/en dash in markup")
    h1s = len(re.findall(r"<h1[ >]", final))
    if h1s != 1:
        FAIL.append(f"{path}: {h1s} h1 tags")
    if len(meta["title"]) > 60:
        FAIL.append(f"{path}: title {len(meta['title'])} chars: {meta['title']}")
    if len(meta["description"]) > 160:
        FAIL.append(f"{path}: description {len(meta['description'])} chars")
    kw = meta.get("keyword")
    if kw and kw.lower() not in meta["title"].lower():
        FAIL.append(f"{path}: title lacks keyword '{kw}'")
    for m in re.finditer(r'<img [^>]*>', final):
        if " alt=" not in m.group(0):
            FAIL.append(f"{path}: img without alt")
    if re.search(r"\{\{\w+\}\}", final):
        FAIL.append(f"{path}: unreplaced token {re.search(r'{{(\w+)}}', final).group(0)}")
    # spoiler guard: words that must never appear on public pages
    for bad in SPOILER_TERMS:
        if re.search(bad, low):
            FAIL.append(f"{path}: spoiler term /{bad}/")


# Solution and clue-answer terms. Any hit on a public page fails the build.
_ST = pathlib.Path(__file__).parent / "spoiler_terms.txt"
SPOILER_TERMS = [l.strip() for l in _ST.read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")] if _ST.exists() else []
if not SPOILER_TERMS:
    print("NOTE  spoiler_terms.txt not found: the spoiler guard is OFF for this build (the private file is gitignored).")
SPOILER_ALLOW_PATHS = {}


# ---------------------------------------------------------------- build
def parse_page(path):
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"\s*<!--META\s*(\{.*?\})\s*META-->\s*(.*)", raw, re.S)
    if not m:
        raise SystemExit(f"{path}: missing META block")
    return json.loads(m.group(1)), m.group(2)


def minify_css(s):
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s*([{}:;,>])\s*", r"\1", s)
    s = s.replace(";}", "}")
    return s.strip()


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    pages = []
    t = tokens()
    for f in sorted((SRC / "pages").glob("*.html")):
        meta, body = parse_page(f)
        meta["_file"] = f.name
        if meta.get("hold"):
            print(f"HOLD  {meta['path']} not built (remove \"hold\" and set today's date in \"published\" to release)")
            continue
        pages.append((meta, body))

    # blog list token
    posts = sorted([m for m, _ in pages if "article" in m.get("schema", [])], key=lambda m: m["published"], reverse=True)
    post_list = '<ul class="post-list">' + "".join(
        f'<li><h2><a href="{m["path"]}">{esc(m["h1"])}</a></h2><p>{esc(m["description"])}</p></li>' for m in posts) + "</ul>"
    t["post_list"] = post_list

    og_pages = []
    sitemap = []
    for meta, body in pages:
        body_f = fill(body, t)
        if meta.get("sticky") == "frost":
            body_f = body_f
        final = page_html(meta, body_f)
        final = fill(final, t)
        lint_page(meta, final)
        p = meta["path"]
        dest = OUT / p.strip("/") / "index.html" if p != "/404.html" else OUT / "404.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(final, encoding="utf-8")
        if meta.get("og"):
            og_pages.append({"slug": meta["og"], "title": meta.get("og_title", meta["title"]), "kicker": meta.get("og_kicker", ""),
                             "art": meta.get("og_art"), "stamp": meta.get("og_stamp", "")})
            if not (SRC / "og" / f"{meta['og']}.jpg").exists():
                warn(f"{p}: Open Graph image src/og/{meta['og']}.jpg missing (run tools/make_images.py)")
        if meta.get("robots", "index") == "index" and not meta.get("draft") and p != "/404.html":
            sitemap.append(p)

    # assets
    (OUT / "assets" / "css").mkdir(parents=True)
    (OUT / "assets" / "css" / "main.css").write_text(minify_css((SRC / "css" / "main.css").read_text()), encoding="utf-8")
    shutil.copytree(SRC / "js", OUT / "assets" / "js")
    shutil.copytree(SRC / "fonts", OUT / "assets" / "fonts")
    img_dir = OUT / "assets" / "img"
    img_dir.mkdir()
    for f in (SRC / "img").glob("*.webp"):
        shutil.copy(f, img_dir / f.name)
    if (SRC / "og").exists():
        shutil.copytree(SRC / "og", OUT / "assets" / "og")
    shutil.copy(SRC / "favicon.svg", OUT / "favicon.svg")

    # sitemap, robots, headers
    urls = "".join(f"<url><loc>{abs_url(p)}</loc><lastmod>{TODAY}</lastmod></url>" for p in sorted(sitemap, key=lambda x: (x != "/", x)))
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + urls + "</urlset>\n", encoding="utf-8")
    if SITE["allow_indexing"]:
        robots = f"User-agent: *\nAllow: /\n\nSitemap: {URL}/sitemap.xml\n"
    else:
        robots = "# Preview mode: indexing is off. Set site.allow_indexing to true in site.config.json on launch day.\nUser-agent: *\nDisallow: /\n"
    (OUT / "robots.txt").write_text(robots, encoding="utf-8")
    csp = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; font-src 'self'; "
           f"script-src 'self' '{INLINE_JS_HASH}' https://static.cloudflareinsights.com; connect-src 'self' https://cloudflareinsights.com; "
           "form-action 'self' https:; base-uri 'self'; frame-ancestors 'none'; object-src 'none'")
    headers = f"""/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=(), interest-cohort=()
  Content-Security-Policy: {csp}

/assets/fonts/*
  Cache-Control: public, max-age=31536000, immutable

/assets/css/*
  Cache-Control: public, max-age=31536000, immutable

/assets/js/*
  Cache-Control: public, max-age=31536000, immutable

/assets/img/*
  Cache-Control: public, max-age=604800

/assets/og/*
  Cache-Control: public, max-age=604800

https://:project.pages.dev/*
  X-Robots-Tag: noindex
"""
    (OUT / "_headers").write_text(headers, encoding="utf-8")
    (OUT / "_redirects").write_text("# Add redirects here. Example: /old-path/ /new-path/ 301\n", encoding="utf-8")
    (ROOT / "tools" / "og_pages.json").write_text(json.dumps(og_pages, indent=1), encoding="utf-8")

    # placeholder report
    for k, v in list(CHK.items()) + list(CFG["forms"].items()):
        if isinstance(v, str) and "REPLACE" in v:
            warn(f"placeholder still set: {k} = {v}")
    if not SITE["allow_indexing"]:
        warn("allow_indexing is false (preview mode). Set it to true on launch day.")

    print(f"built {len(pages)} pages into {OUT.relative_to(ROOT)}/ ; sitemap lists {len(sitemap)}")
    for w in WARN:
        print("WARN ", w)
    for f in FAIL:
        print("FAIL ", f)
    if FAIL or (STRICT and [w for w in WARN if "placeholder" not in w and "allow_indexing" not in w]):
        sys.exit(1)


if __name__ == "__main__":
    main()
