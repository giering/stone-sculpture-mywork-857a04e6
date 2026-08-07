"""Own-profile posts via the mobile feed endpoint (graphql timeline hash is dead in 4.10.3)."""
import instaloader, json, datetime, time
from instaloader.structures import Profile

CUTOFF = datetime.date(2024, 9, 1)   # sg2 covers through 2024-08 inclusive

L = instaloader.Instaloader(quiet=True, max_connection_attempts=2)
L.load_session_from_file("giering_stone_sculpture",
                         "/home/gierinmj/.config/instaloader/session-giering_stone_sculpture")
prof = Profile.own_profile(L.context)
uid = prof._node["id"]
print("profile", prof._node.get("username"), uid, flush=True)

def best_img(m):
    c = m.get("image_versions2", {}).get("candidates") or []
    return c[0]["url"] if c else None

def best_vid(m):
    v = m.get("video_versions") or []
    return v[0]["url"] if v else None

out, cursor, page = [], None, 0
while True:
    params = {"count": 30}
    if cursor:
        params["max_id"] = cursor
    d = L.context.get_iphone_json(f"api/v1/feed/user/{uid}/", params=params)
    items = d.get("items", [])
    page += 1
    print(f"page {page}: {len(items)} items", flush=True)
    stop = False
    for it in items:
        dt = datetime.datetime.fromtimestamp(it["taken_at"], datetime.timezone.utc)
        if dt.date() < CUTOFF:
            print(f"reached cutoff at {dt.date()} — stopping", flush=True)
            stop = True
            break
        mt = it.get("media_type")
        rec = dict(shortcode=it.get("code"), date=dt.isoformat(), media_type=mt,
                   caption=((it.get("caption") or {}).get("text") or "")[:1000],
                   url=best_img(it), video_url=best_vid(it), children=[])
        if mt == 8:
            for ch in it.get("carousel_media", []):
                rec["children"].append(dict(url=best_img(ch), is_video=ch.get("media_type") == 2,
                                            video_url=best_vid(ch)))
            rec["url"] = rec["url"] or (rec["children"][0]["url"] if rec["children"] else None)
        out.append(rec)
        print(f"  {rec['shortcode']} {dt.date()} type={mt} children={len(rec['children'])}", flush=True)
    json.dump(out, open("own_new.json", "w"), indent=1)
    if stop or not d.get("more_available"):
        break
    cursor = d.get("next_max_id")
    if not cursor:
        break
    time.sleep(3)

print(f"WROTE own_new.json — {len(out)} posts since {CUTOFF}", flush=True)
