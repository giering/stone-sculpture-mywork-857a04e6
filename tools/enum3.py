"""Single sequential early-exit enumerator. Captures media URLs inline.
Usage: enum3.py saved|own
"""
import instaloader, json, os, sys, datetime
from pathlib import Path

MODE = sys.argv[1]
STORE = Path("/mnt/data/instagram_saved")
OWN_CUTOFF = datetime.datetime(2024, 8, 1)   # sg2 already covers through 2024-08
STOP_AFTER_KNOWN = 30

L = instaloader.Instaloader(quiet=True, max_connection_attempts=2)
L.load_session_from_file("giering_stone_sculpture",
                         "/home/gierinmj/.config/instaloader/session-giering_stone_sculpture")
prof = instaloader.Profile.own_profile(L.context)
print("profile ok", flush=True)

have = {p.split('.')[0] for p in os.listdir(STORE)}
out, known_run = [], 0

it = prof.get_saved_posts() if MODE == "saved" else prof.get_posts()
for i, p in enumerate(it):
    if MODE == "own":
        if p.date_utc < OWN_CUTOFF:
            print(f"reached cutoff at {p.date_utc.date()} — stopping", flush=True)
            break
    else:
        if p.shortcode in have:
            known_run += 1
            print(f"[{i}] {p.shortcode} known ({known_run}/{STOP_AFTER_KNOWN})", flush=True)
            if known_run >= STOP_AFTER_KNOWN:
                print("hit known-run threshold — stopping", flush=True)
                break
            continue
        known_run = 0

    rec = dict(shortcode=p.shortcode, date=p.date_utc.isoformat(), is_video=p.is_video,
               typename=p.typename, caption=(p.caption or "")[:1000],
               url=p.url, video_url=p.video_url if p.is_video else None, children=[])
    if p.typename == "GraphSidecar":
        try:
            for n in p.get_sidecar_nodes():
                rec["children"].append(dict(url=n.display_url, is_video=n.is_video,
                                            video_url=n.video_url if n.is_video else None))
        except Exception as e:
            print("  sidecar failed:", e, flush=True)
    out.append(rec)
    print(f"[{i}] NEW {p.shortcode} {p.date_utc.date()} "
          f"{'video' if p.is_video else p.typename} children={len(rec['children'])}", flush=True)
    json.dump(out, open(f"{MODE}_new.json", "w"), indent=1)

json.dump(out, open(f"{MODE}_new.json", "w"), indent=1)
print(f"WROTE {MODE}_new.json — {len(out)} new posts", flush=True)
