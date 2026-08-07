"""Insert new saved-post cards into the sculpture-gallery index.html (surgical, in place)."""
import json, re, os, sys, hashlib, html
from pathlib import Path
from PIL import Image

REPO = Path(sys.argv[1])          # path to sg1 clone
STORE = Path("/mnt/data/instagram_saved")
NEW = json.load(open(sys.argv[2]))  # saved_enum_new.json
THUMB_DIR = REPO / "insta_gallery_thumbs"
MEDIA_DIR = REPO / "instagram_saved"
MAX = 320

h = (REPO / "index.html").read_text()
existing_thumbs = {p.stem for p in THUMB_DIR.iterdir()}
existing_origs = set(re.findall(r'data-orig="([^"]+)"', h))

def thumb_name(key):
    n = hashlib.md5(key.encode()).hexdigest()[:16]
    while n in existing_thumbs:
        n = hashlib.md5((n + "x").encode()).hexdigest()[:16]
    existing_thumbs.add(n)
    return n

def make_thumb(src, dest):
    im = Image.open(src)
    im = im.convert("RGB")
    im.thumbnail((MAX, MAX), Image.LANCZOS)
    im.save(dest, "JPEG", quality=85)

added = []
for meta in NEW:
    sc = meta["shortcode"][:11]
    jpg = STORE / f"{sc}.jpg"
    mp4 = STORE / f"{sc}.mp4"
    if not jpg.exists():
        print("skip (no poster):", sc); continue
    is_vid = mp4.exists()
    orig_rel = f"instagram_saved/{sc}.{'mp4' if is_vid else 'jpg'}"
    if orig_rel in existing_origs:
        print("skip (already carded):", sc); continue
    # copy media into repo
    (MEDIA_DIR / jpg.name).write_bytes(jpg.read_bytes())
    if is_vid:
        (MEDIA_DIR / mp4.name).write_bytes(mp4.read_bytes())
    tn = thumb_name(orig_rel)
    make_thumb(jpg, THUMB_DIR / f"{tn}.jpg")
    cap = (STORE / f"{sc}.txt").read_text().strip() if (STORE / f"{sc}.txt").exists() else ""
    cap = cap or sc
    added.append(dict(sc=sc, year=meta["date"][:4], kind="video" if is_vid else "image",
                      thumb=tn, orig=orig_rel, cap=cap))

print(f"prepared {len(added)} cards")

def card_html(a):
    badge = '<span class="vbadge">&#9658;</span>' if a["kind"] == "video" else ""
    return (f'<div class="card" data-kind="{a["kind"]}" data-orig="{a["orig"]}" onclick="openLB(this)">'
            f'<div class="thumb-wrap"><img src="insta_gallery_thumbs/{a["thumb"]}.jpg" loading="lazy" alt="">'
            f'{badge}</div><div class="cap">{html.escape(a["cap"])}</div></div>')

# group by year, insert at top of that year's grid (newest first)
by_year = {}
for a in added:
    by_year.setdefault(a["year"], []).append(a)

for year, items in sorted(by_year.items(), reverse=True):
    cards = "".join(card_html(a) for a in items)
    sec_open = f'<section class="yr-sec" id="yr-{year}"'
    if sec_open in h:
        i = h.index(sec_open)
        g = h.index('<div class="grid">', i) + len('<div class="grid">')
        h = h[:g] + cards + h[g:]
    else:  # new year section — insert before the first existing section
        first = h.index('<section class="yr-sec"')
        n_img = sum(1 for a in items if a["kind"] == "image")
        n_vid = len(items) - n_img
        sec = (f'<section class="yr-sec" id="yr-{year}" data-img="{n_img}" data-vid="{n_vid}">'
               f'<h2 class="yr-head">{year} <span class="yc">{len(items)}</span></h2>'
               f'<div class="grid">{cards}</div></section>\n')
        h = h[:first] + sec + h[first:]
        # sidebar link
        sb = '<div class="sb-hd">By Year</div>'
        j = h.index(sb) + len(sb)
        lnk = (f'\n    <div class="sb-lnk" id="lnk-{year}" data-img="{n_img}" data-vid="{n_vid}" '
               f'onclick="goYear(\'{year}\')">{year}<span class="sc">{len(items)}</span></div>')
        h = h[:j] + lnk + h[j:]

# recompute all counts from the DOM text
def recount(h):
    secs = re.findall(r'<section class="yr-sec" id="yr-([^"]+)"[^>]*>(.*?)</section>', h, re.S)
    tot_i = tot_v = 0
    for year, body in secs:
        ni = body.count('data-kind="image"'); nv = body.count('data-kind="video"')
        tot_i += ni; tot_v += nv
        h = re.sub(r'(<section class="yr-sec" id="yr-%s") data-img="\d+" data-vid="\d+"' % re.escape(year),
                   r'\1 data-img="%d" data-vid="%d"' % (ni, nv), h)
        label = year if year != "undated" else "Undated"
        h = re.sub(r'(<h2 class="yr-head">%s <span class="yc">)\d+' % re.escape(label),
                   r'\g<1>%d' % (ni + nv), h)
        h = re.sub(r'(<div class="sb-lnk" id="lnk-%s") data-img="\d+" data-vid="\d+"' % re.escape(year),
                   r'\1 data-img="%d" data-vid="%d"' % (ni, nv), h)
        h = re.sub(r'(<div class="sb-lnk" id="lnk-%s"[^>]*>%s<span class="sc">)\d+' % (re.escape(year), re.escape(label)),
                   r'\g<1>%d' % (ni + nv), h)
    h = re.sub(r'(data-kind="all"\s+onclick="setTab\(\'all\',this\)">All <span>)\d+',
               r'\g<1>%d' % (tot_i + tot_v), h)
    h = re.sub(r'(data-kind="image" onclick="setTab\(\'image\',this\)">Images <span>)\d+',
               r'\g<1>%d' % tot_i, h)
    h = re.sub(r'(data-kind="video" onclick="setTab\(\'video\',this\)">Videos <span>)\d+',
               r'\g<1>%d' % tot_v, h)
    print(f"totals now: {tot_i} images, {tot_v} videos, {tot_i+tot_v} cards")
    return h

h = recount(h)
(REPO / "index.html").write_text(h)
print("index.html updated")
