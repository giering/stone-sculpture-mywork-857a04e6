"""Download media for new saved posts using URLs captured during enumeration.
Writes into /mnt/data/instagram_saved (canonical store). No Instagram API calls.
"""
import json, os, sys, time, urllib.request
from pathlib import Path

STORE = Path("/mnt/data/instagram_saved")
UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0 Safari/537.36")
posts = json.load(open("saved_new.json"))
have = {p.split('.')[0] for p in os.listdir(STORE)}

# normalise: stored files use the 11-char shortcode form
todo = [p for p in posts if p["shortcode"][:11] not in have]
print(f"{len(posts)} enumerated new, {len(posts)-len(todo)} already stored, {len(todo)} to download")

def grab(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as r:
        dest.write_bytes(r.read())
    return dest.stat().st_size

ok, fail = [], []
for i, p in enumerate(todo):
    sc = p["shortcode"][:11]
    try:
        n = grab(p["url"], STORE / f"{sc}.jpg")
        if p["is_video"] and p.get("video_url"):
            n += grab(p["video_url"], STORE / f"{sc}.mp4")
        (STORE / f"{sc}.txt").write_text(p.get("caption") or "")
        ok.append(sc)
        print(f"[{i+1}/{len(todo)}] {sc} {n//1024}KB", flush=True)
    except Exception as e:
        fail.append((sc, str(e)[:100]))
        print(f"[{i+1}/{len(todo)}] {sc} FAIL {e}", flush=True)
    time.sleep(1)

print(f"\ndownloaded {len(ok)}, failed {len(fail)}")
for sc, e in fail: print("  FAIL", sc, e)
json.dump([p for p in todo if p["shortcode"][:11] in ok], open("saved_downloaded.json", "w"), indent=1)
