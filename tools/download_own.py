import json, os, time, urllib.request
from pathlib import Path
OUT = Path("own_media"); OUT.mkdir(exist_ok=True)
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Safari/537.36")
posts = json.load(open("own_new.json"))

def grab(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as r:
        dest.write_bytes(r.read())
    return dest.stat().st_size

cards = []
for p in posts:
    sc = p["shortcode"]
    kids = p["children"] or [dict(url=p["url"], is_video=False, video_url=None)]
    for i, k in enumerate(kids):
        if not k["url"]:
            print("skip (no url)", sc, i); continue
        name = sc if len(kids) == 1 else f"{sc}_{i+1}"
        try:
            n = grab(k["url"], OUT / f"{name}.jpg")
            cards.append(dict(shortcode=name, date=p["date"], caption=p["caption"]))
            print(f"{name} {n//1024}KB", flush=True)
        except Exception as e:
            print(f"{name} FAIL {e}", flush=True)
        time.sleep(1)
json.dump(cards, open("own_downloaded.json", "w"), indent=1)
print(f"\n{len(cards)} images downloaded")
