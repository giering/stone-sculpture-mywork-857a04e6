"""Insert new own-Instagram-post cards into the stone-sculpture-mywork index.html."""
import json, re, os, sys, hashlib, html
from pathlib import Path
from PIL import Image

REPO = Path(sys.argv[1])
STORE = Path(sys.argv[2])            # dir holding downloaded own-post media
NEW = json.load(open(sys.argv[3]))   # list of post metas to add
MAX = 320

h = (REPO / "index.html").read_text()
existing = {p.stem for p in (REPO / "orig").iterdir()}

def uniq(key):
    n = hashlib.md5(key.encode()).hexdigest()[:16]
    while n in existing:
        n = hashlib.md5((n + "x").encode()).hexdigest()[:16]
    existing.add(n)
    return n

cards = []
for meta in NEW:
    sc = meta["shortcode"]
    src = STORE / f"{sc}.jpg"
    if not src.exists():
        print("skip (missing):", sc); continue
    name = uniq(sc)
    (REPO / "orig" / f"{name}.jpg").write_bytes(src.read_bytes())
    im = Image.open(src).convert("RGB")
    im.thumbnail((MAX, MAX), Image.LANCZOS)
    im.save(REPO / "thumbs" / f"{name}.jpg", "JPEG", quality=85)
    cap = (meta.get("caption") or "").strip().split("\n")[0][:90]
    cards.append(f'<div class="card" onclick="open_lb(this)">'
                 f'<img src="thumbs/{name}.jpg" data-orig="orig/{name}.jpg" loading="lazy" alt="">'
                 f'<div class="card-info"><div class="card-name">{html.escape(sc)}.jpg</div>'
                 f'<div class="card-meta">{html.escape(meta["date"][:10])}'
                 f'{" · " + html.escape(cap) if cap else ""}</div></div></div>')

print(f"prepared {len(cards)} cards")
if not cards:
    sys.exit()

# insert at the top of the "Active posts" grid
anchor = '<h3 id="sec-2">Active posts'
i = h.index(anchor)
g = h.index('<div class="grid">', i) + len('<div class="grid">')
h = h[:g] + "\n" + "\n".join(cards) + h[g:]

n_add = len(cards)
def bump(pat, h):
    m = re.search(pat, h)
    old = int(m.group(2))
    return re.sub(pat, lambda mm: mm.group(1) + str(int(mm.group(2)) + n_add) + mm.group(3), h, count=1), old

h, a = bump(r'(<h3 id="sec-2">Active posts <span class="cnt">\()(\d+)(\))', h)
h, b = bump(r"(goTo\('sec-2','mine'\)\">Active posts <span class=\"sc\">)(\d+)(</span>)", h)
h, c = bump(r'(<p class="subtitle">giering_stone_sculpture · )(\d+)( images)', h)
h, d = bump(r'(sbTab\(\'mine\'\)">\s*<span class="ta">&#9660;</span>My Work \()(\d+)(\))', h)
h, e = bump(r'(<div class="tab-stats">)(\d+)( images)', h)
print("counts:", a, b, c, d, e, "->", [x + n_add for x in (a, b, c, d, e)])
(REPO / "index.html").write_text(h)
print("index.html updated")
